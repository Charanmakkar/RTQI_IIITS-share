"""Pothole query, detail, workflow status, merge/split, and evidence file streaming routes."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import FileResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..models import (
    DetectionEvent,
    DetectionImage,
    Device,
    ModelVersion,
    PotholeEntity,
    PotholeStatusHistory,
    SystemAuditLog,
    User,
    new_uuid,
    utcnow,
)
from ..schemas import (
    AuditLogOut,
    DetectionEventOut,
    DetectionImageOut,
    DeviceSummary,
    ModelVersionSummary,
    PotholeDetailResponse,
    PotholeListResponse,
    PotholeMergeRequest,
    PotholeMergeResponse,
    PotholeOut,
    PotholeSplitRequest,
    PotholeSplitResponse,
    PotholeStatusHistoryOut,
    PotholeStatusUpdateRequest,
    PotholeStatusUpdateResponse,
)
from ..security import (
    get_client_ip,
    get_current_user,
    rate_limit_api,
    require_min_role,
    require_roles,
)
from ..services.association import (
    create_pothole_entity_with_retry,
    ensure_utc,
    recalculate_pothole_aggregates,
)
from ..services.audit import write_audit_log
from ..services.evidence_store import resolve_safe_storage_path

router = APIRouter(tags=["potholes", "evidence"])

OPERATOR_ALLOWED_STATUSES = {"open", "in_progress", "resolved", "reopened"}


def _image_to_out(img: DetectionImage) -> DetectionImageOut:
    return DetectionImageOut(
        id=img.id,
        event_id=img.event_id,
        pothole_id=img.pothole_id,
        variant=img.variant,
        file_name=img.file_name,
        mime_type=img.mime_type,
        file_size_bytes=img.file_size_bytes,
        sha256_checksum=img.sha256_checksum,
        width_px=img.width_px,
        height_px=img.height_px,
        uploaded_at=img.uploaded_at,
        file_url=f"/api/v1/evidence/{img.id}/file",
    )


@router.get(
    "/potholes",
    response_model=PotholeListResponse,
    dependencies=[Depends(rate_limit_api)],
)
def list_potholes(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    verification_status: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    device_id: Optional[str] = Query(default=None),
    area_zone: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    min_confidence: Optional[float] = Query(default=None, ge=0.0, le=1.0),
    bbox: Optional[str] = Query(
        default=None, description="min_lon,min_lat,max_lon,max_lat"
    ),
    q: Optional[str] = Query(default=None),
    include_unlocated: bool = Query(default=True),
    include_merged: bool = Query(default=False),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PotholeListResponse:
    query = db.query(PotholeEntity)
    if not include_merged:
        query = query.filter(PotholeEntity.merged_into_id.is_(None))
    if not include_unlocated:
        query = query.filter(
            PotholeEntity.latitude.is_not(None),
            PotholeEntity.longitude.is_not(None),
        )
    if status_filter:
        query = query.filter(PotholeEntity.status == status_filter)
    if verification_status:
        query = query.filter(PotholeEntity.verification_status == verification_status)
    if severity:
        query = query.filter(
            or_(
                PotholeEntity.verified_physical_severity == severity,
                (
                    (PotholeEntity.verified_physical_severity == "unknown")
                    & (PotholeEntity.estimated_visual_severity == severity)
                ),
            )
        )
    if device_id:
        query = query.filter(PotholeEntity.primary_device_id == device_id)
    if area_zone:
        query = query.filter(PotholeEntity.area_zone == area_zone)
    if date_from is not None:
        query = query.filter(PotholeEntity.last_observed_at >= ensure_utc(date_from))
    if date_to is not None:
        query = query.filter(PotholeEntity.first_observed_at <= ensure_utc(date_to))
    if min_confidence is not None:
        query = query.filter(PotholeEntity.max_confidence >= min_confidence)

    if bbox:
        try:
            parts = [float(x.strip()) for x in bbox.split(",")]
            if len(parts) != 4:
                raise ValueError("bbox must have 4 comma-separated floats")
            min_lon, min_lat, max_lon, max_lat = parts
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid bbox parameter: {exc}",
            ) from exc
        query = query.filter(
            PotholeEntity.latitude.is_not(None),
            PotholeEntity.longitude.is_not(None),
            PotholeEntity.longitude >= min_lon,
            PotholeEntity.longitude <= max_lon,
            PotholeEntity.latitude >= min_lat,
            PotholeEntity.latitude <= max_lat,
        )

    if q:
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                PotholeEntity.pothole_code.ilike(term),
                PotholeEntity.id.ilike(term),
                PotholeEntity.road_segment.ilike(term),
                PotholeEntity.area_zone.ilike(term),
                PotholeEntity.remarks.ilike(term),
            )
        )

    total = query.count()
    rows = (
        query.order_by(PotholeEntity.last_observed_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return PotholeListResponse(
        items=[PotholeOut.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/potholes/{pothole_id}",
    response_model=PotholeDetailResponse,
    dependencies=[Depends(rate_limit_api)],
)
def get_pothole_detail(
    pothole_id: str,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PotholeDetailResponse:
    pothole = (
        db.query(PotholeEntity)
        .filter(
            (PotholeEntity.id == pothole_id)
            | (PotholeEntity.pothole_code == pothole_id)
        )
        .first()
    )
    if pothole is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pothole '{pothole_id}' not found",
        )

    events = (
        db.query(DetectionEvent)
        .filter(DetectionEvent.pothole_id == pothole.id)
        .order_by(DetectionEvent.captured_at.desc())
        .all()
    )
    event_ids = [ev.id for ev in events]

    images = (
        db.query(DetectionImage)
        .filter(
            or_(
                DetectionImage.pothole_id == pothole.id,
                DetectionImage.event_id.in_(event_ids) if event_ids else False,
            )
        )
        .order_by(DetectionImage.uploaded_at.asc())
        .all()
    )

    history = (
        db.query(PotholeStatusHistory)
        .filter(PotholeStatusHistory.pothole_id == pothole.id)
        .order_by(PotholeStatusHistory.changed_at.desc())
        .all()
    )

    audit_logs = (
        db.query(SystemAuditLog)
        .filter(
            SystemAuditLog.resource_type == "pothole",
            SystemAuditLog.resource_id == pothole.id,
        )
        .order_by(SystemAuditLog.created_at.desc())
        .limit(100)
        .all()
    )

    device = (
        db.query(Device)
        .filter(Device.device_id == pothole.primary_device_id)
        .first()
    )

    mv_ids = {ev.model_version_id for ev in events if ev.model_version_id}
    model_versions = (
        db.query(ModelVersion).filter(ModelVersion.id.in_(mv_ids)).all()
        if mv_ids
        else []
    )

    return PotholeDetailResponse(
        pothole=PotholeOut.model_validate(pothole),
        events=[DetectionEventOut.model_validate(ev) for ev in events],
        evidence=[_image_to_out(img) for img in images],
        status_history=[PotholeStatusHistoryOut.model_validate(h) for h in history],
        audit_logs=[AuditLogOut.model_validate(a) for a in audit_logs],
        device=DeviceSummary.model_validate(device) if device is not None else None,
        model_versions=[ModelVersionSummary.model_validate(m) for m in model_versions],
    )


@router.patch(
    "/potholes/{pothole_id}/status",
    response_model=PotholeStatusUpdateResponse,
    dependencies=[Depends(rate_limit_api)],
)
def update_pothole_status(
    pothole_id: str,
    payload: PotholeStatusUpdateRequest,
    request: Request,
    current_user: User = Depends(require_min_role("operator")),
    db: Session = Depends(get_db),
) -> PotholeStatusUpdateResponse:
    pothole = db.get(PotholeEntity, pothole_id)
    if pothole is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pothole '{pothole_id}' not found",
        )

    # Strict RBAC enforcement: operator can ONLY update maintenance workflow fields
    if current_user.role == "operator":
        if payload.verification_status is not None or payload.verified_physical_severity is not None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Operator role cannot modify verification_status or verified_physical_severity",
            )
        if payload.status is not None and payload.status not in OPERATOR_ALLOWED_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Operator role may only set status in {sorted(OPERATOR_ALLOWED_STATUSES)}",
            )

    prev_status = pothole.status
    prev_verification = pothole.verification_status
    prev_severity = pothole.verified_physical_severity

    if payload.status is not None:
        pothole.status = payload.status
    if payload.verification_status is not None:
        pothole.verification_status = payload.verification_status
        if payload.verification_status == "rejected" and payload.status is None:
            pothole.status = "rejected"
    if payload.verified_physical_severity is not None:
        pothole.verified_physical_severity = payload.verified_physical_severity
        if payload.verified_physical_severity != "unknown":
            pothole.severity_basis = "human_verified"
    if payload.remarks is not None:
        pothole.remarks = payload.remarks
    if payload.maintenance_notes is not None:
        pothole.maintenance_notes = payload.maintenance_notes

    now = utcnow()
    pothole.updated_at = now

    history_entry = PotholeStatusHistory(
        id=new_uuid(),
        pothole_id=pothole.id,
        changed_by_user_id=current_user.id,
        previous_status=prev_status,
        new_status=pothole.status,
        previous_verification=prev_verification,
        new_verification=pothole.verification_status,
        previous_severity=prev_severity,
        new_severity=pothole.verified_physical_severity,
        remarks=payload.remarks,
        maintenance_notes=payload.maintenance_notes,
        changed_at=now,
    )
    db.add(history_entry)

    action = (
        "pothole.verify"
        if payload.verification_status is not None
        or payload.verified_physical_severity is not None
        else "pothole.status_update"
    )
    write_audit_log(
        db,
        actor_type="user",
        actor_id=current_user.id,
        action=action,
        resource_type="pothole",
        resource_id=pothole.id,
        details={
            "previous_status": prev_status,
            "new_status": pothole.status,
            "previous_verification": prev_verification,
            "new_verification": pothole.verification_status,
            "previous_severity": prev_severity,
            "new_severity": pothole.verified_physical_severity,
            "remarks": payload.remarks,
        },
        ip_address=get_client_ip(request),
    )

    db.commit()
    db.refresh(pothole)
    db.refresh(history_entry)

    return PotholeStatusUpdateResponse(
        pothole=PotholeOut.model_validate(pothole),
        history_entry=PotholeStatusHistoryOut.model_validate(history_entry),
    )


@router.post(
    "/potholes/merge",
    response_model=PotholeMergeResponse,
    dependencies=[Depends(rate_limit_api)],
)
def merge_potholes(
    payload: PotholeMergeRequest,
    request: Request,
    current_user: User = Depends(require_roles("reviewer", "admin")),
    db: Session = Depends(get_db),
) -> PotholeMergeResponse:
    target = db.get(PotholeEntity, payload.target_pothole_id)
    if target is None or target.merged_into_id is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target pothole not found or already merged",
        )

    unique_sources = [
        sid for sid in dict.fromkeys(payload.source_pothole_ids) if sid != target.id
    ]
    if not unique_sources:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="source_pothole_ids must include at least one pothole other than target",
        )

    sources = (
        db.query(PotholeEntity)
        .filter(PotholeEntity.id.in_(unique_sources))
        .all()
    )
    if len(sources) != len(unique_sources):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or more source_pothole_ids not found",
        )
    for src in sources:
        if src.merged_into_id is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Source pothole '{src.id}' is already merged",
            )

    reassigned_events = 0
    now = utcnow()
    for src in sources:
        events = (
            db.query(DetectionEvent)
            .filter(DetectionEvent.pothole_id == src.id)
            .all()
        )
        for ev in events:
            ev.pothole_id = target.id
            reassigned_events += 1

        images = (
            db.query(DetectionImage)
            .filter(DetectionImage.pothole_id == src.id)
            .all()
        )
        for img in images:
            img.pothole_id = target.id

        if not target.primary_evidence_id and src.primary_evidence_id:
            target.primary_evidence_id = src.primary_evidence_id

        src.merged_into_id = target.id
        src.observation_count = 0
        src.updated_at = now

    if payload.remarks:
        target.remarks = (
            f"{target.remarks}\n{payload.remarks}".strip()
            if target.remarks
            else payload.remarks
        )

    db.flush()
    recalculate_pothole_aggregates(db, target)

    write_audit_log(
        db,
        actor_type="user",
        actor_id=current_user.id,
        action="pothole.merge",
        resource_type="pothole",
        resource_id=target.id,
        details={
            "target_pothole_id": target.id,
            "source_pothole_ids": unique_sources,
            "reassigned_events": reassigned_events,
            "remarks": payload.remarks,
        },
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(target)

    return PotholeMergeResponse(
        target_pothole=PotholeOut.model_validate(target),
        merged_source_ids=unique_sources,
        reassigned_events=reassigned_events,
    )


@router.post(
    "/potholes/{pothole_id}/split",
    response_model=PotholeSplitResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_api)],
)
def split_pothole(
    pothole_id: str,
    payload: PotholeSplitRequest,
    request: Request,
    current_user: User = Depends(require_roles("reviewer", "admin")),
    db: Session = Depends(get_db),
) -> PotholeSplitResponse:
    original = db.get(PotholeEntity, pothole_id)
    if original is None or original.merged_into_id is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pothole not found or already merged",
        )

    all_events = (
        db.query(DetectionEvent)
        .filter(DetectionEvent.pothole_id == original.id)
        .all()
    )
    event_map = {ev.id: ev for ev in all_events}
    requested_ids = list(dict.fromkeys(payload.event_ids))

    missing_ids = [eid for eid in requested_ids if eid not in event_map]
    if missing_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Events do not belong to pothole '{pothole_id}': {missing_ids}",
        )

    if len(requested_ids) >= len(all_events):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot split all events; at least one event must remain on the original pothole",
        )

    moved_events = [event_map[eid] for eid in requested_ids]
    first_moved = moved_events[0]

    new_pothole = create_pothole_entity_with_retry(
        db,
        primary_device_id=first_moved.device_id,
        observed_at=first_moved.captured_at,
        latitude=first_moved.latitude,
        longitude=first_moved.longitude,
        location_accuracy_m=first_moved.location_accuracy_m,
        severity=first_moved.estimated_visual_severity,
        severity_basis=first_moved.severity_basis,
        confidence=first_moved.confidence,
        observation_count=len(moved_events),
        remarks=payload.remarks,
    )

    for ev in moved_events:
        ev.pothole_id = new_pothole.id
        imgs = (
            db.query(DetectionImage)
            .filter(DetectionImage.event_id == ev.id)
            .all()
        )
        for img in imgs:
            img.pothole_id = new_pothole.id

    db.flush()
    recalculate_pothole_aggregates(db, original)
    recalculate_pothole_aggregates(db, new_pothole)

    # Ensure primary_evidence_id points to an image still belonging to each entity
    orig_first_img = (
        db.query(DetectionImage)
        .filter(DetectionImage.pothole_id == original.id)
        .order_by(DetectionImage.uploaded_at.asc())
        .first()
    )
    original.primary_evidence_id = orig_first_img.id if orig_first_img else None

    new_first_img = (
        db.query(DetectionImage)
        .filter(DetectionImage.pothole_id == new_pothole.id)
        .order_by(DetectionImage.uploaded_at.asc())
        .first()
    )
    new_pothole.primary_evidence_id = new_first_img.id if new_first_img else None

    write_audit_log(
        db,
        actor_type="user",
        actor_id=current_user.id,
        action="pothole.split",
        resource_type="pothole",
        resource_id=original.id,
        details={
            "original_pothole_id": original.id,
            "new_pothole_id": new_pothole.id,
            "new_pothole_code": new_pothole.pothole_code,
            "moved_event_ids": requested_ids,
            "remarks": payload.remarks,
        },
        ip_address=get_client_ip(request),
    )

    db.commit()
    db.refresh(original)
    db.refresh(new_pothole)

    return PotholeSplitResponse(
        original_pothole=PotholeOut.model_validate(original),
        new_pothole=PotholeOut.model_validate(new_pothole),
        moved_events=len(moved_events),
    )


@router.get(
    "/evidence/{evidence_id}/file",
    dependencies=[Depends(rate_limit_api)],
)
def stream_evidence_file(
    evidence_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    cfg = get_settings()
    img = db.get(DetectionImage, evidence_id)
    if img is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Evidence '{evidence_id}' not found",
        )

    if (
        img.variant == "original"
        and current_user.role not in ("reviewer", "admin")
        and not cfg.ALLOW_VIEWER_ORIGINAL_EVIDENCE
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Original evidence download is restricted to reviewer/admin roles",
        )

    disk_path = resolve_safe_storage_path(img.storage_path, cfg)
    if not disk_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence file missing from storage root",
        )

    return FileResponse(
        path=str(disk_path),
        media_type=img.mime_type,
        filename=img.file_name,
    )
