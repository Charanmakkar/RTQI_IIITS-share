"""Detection event, evidence image, and GPS observation ingestion/query routes."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..models import (
    DetectionEvent,
    Device,
    GPSObservation,
    UploadSynchronizationLog,
    User,
    new_uuid,
    utcnow,
)
from ..schemas import (
    DetectionEventBatchItemResult,
    DetectionEventBatchRequest,
    DetectionEventBatchResponse,
    DetectionEventIn,
    DetectionEventIngestResponse,
    DetectionEventListResponse,
    DetectionEventOut,
    EvidenceUploadResponse,
    GPSObservationBatchItemResult,
    GPSObservationBatchRequest,
    GPSObservationBatchResponse,
)
from ..security import (
    authenticate_device,
    get_current_user,
    rate_limit_api,
    rate_limit_device,
)
from ..services.association import associate_and_ingest_event, ensure_utc
from ..services.evidence_store import store_evidence_file

router = APIRouter(tags=["detections", "evidence", "gps"])


@router.post(
    "/detection-events",
    response_model=DetectionEventIngestResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_device)],
)
def ingest_detection_event(
    payload: DetectionEventIn,
    response: Response,
    device: Device = Depends(authenticate_device),
    db: Session = Depends(get_db),
) -> DetectionEventIngestResponse:
    if payload.device_id != device.device_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Event device_id does not match X-Device-ID",
        )

    event, pothole, idemp_status = associate_and_ingest_event(
        db, device, payload, operation="event_upload"
    )
    db.commit()

    response.status_code = (
        status.HTTP_201_CREATED if idemp_status == "created" else status.HTTP_200_OK
    )
    return DetectionEventIngestResponse(
        event_id=event.id,
        pothole_id=pothole.id,
        pothole_code=pothole.pothole_code,
        idempotency_status=idemp_status,  # type: ignore[arg-type]
    )


@router.post(
    "/detection-events/batch",
    response_model=DetectionEventBatchResponse,
    dependencies=[Depends(rate_limit_device)],
)
def ingest_detection_events_batch(
    payload: DetectionEventBatchRequest,
    device: Device = Depends(authenticate_device),
    db: Session = Depends(get_db),
) -> DetectionEventBatchResponse:
    results = []
    for item in payload.items:
        if item.device_id != device.device_id:
            results.append(
                DetectionEventBatchItemResult(
                    event_id=item.event_id,
                    idempotency_status="error",
                    error="Event device_id does not match X-Device-ID",
                )
            )
            continue
        try:
            with db.begin_nested():
                event, pothole, idemp_status = associate_and_ingest_event(
                    db, device, item, operation="batch_upload"
                )
            results.append(
                DetectionEventBatchItemResult(
                    event_id=event.id,
                    pothole_id=pothole.id,
                    pothole_code=pothole.pothole_code,
                    idempotency_status=idemp_status,  # type: ignore[arg-type]
                )
            )
        except Exception as exc:
            results.append(
                DetectionEventBatchItemResult(
                    event_id=item.event_id,
                    idempotency_status="error",
                    error=str(exc),
                )
            )
    db.commit()
    return DetectionEventBatchResponse(results=results)


@router.post(
    "/detection-events/{event_id}/evidence",
    response_model=EvidenceUploadResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_device)],
)
async def upload_event_evidence(
    event_id: str,
    response: Response,
    file: UploadFile = File(...),
    evidence_id: str = Form(...),
    variant: str = Form(...),
    sha256_checksum: str = Form(...),
    metadata_json: str = Form("{}"),
    device: Device = Depends(authenticate_device),
    db: Session = Depends(get_db),
) -> EvidenceUploadResponse:
    cfg = get_settings()
    max_bytes = cfg.MAX_EVIDENCE_UPLOAD_BYTES
    # Read bounded chunk (+1 byte to detect oversize cleanly without unbounded RAM)
    file_bytes = await file.read(max_bytes + 1)
    if len(file_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Evidence size exceeds MAX_EVIDENCE_UPLOAD_BYTES ({max_bytes})",
        )

    image_row, http_code, idemp_status = store_evidence_file(
        db,
        device,
        event_id,
        evidence_id=evidence_id,
        variant=variant,
        sha256_checksum=sha256_checksum,
        metadata_json=metadata_json,
        file_bytes=file_bytes,
        settings=cfg,
    )
    response.status_code = http_code
    return EvidenceUploadResponse(
        evidence_id=image_row.id,
        event_id=image_row.event_id,
        pothole_id=image_row.pothole_id,
        variant=image_row.variant,  # type: ignore[arg-type]
        sha256_checksum=image_row.sha256_checksum,
        file_size_bytes=image_row.file_size_bytes,
        width_px=image_row.width_px,
        height_px=image_row.height_px,
        idempotency_status=idemp_status,  # type: ignore[arg-type]
    )


@router.get(
    "/detection-events",
    response_model=DetectionEventListResponse,
    dependencies=[Depends(rate_limit_api)],
)
def list_detection_events(
    pothole_id: Optional[str] = Query(default=None),
    device_id: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    min_confidence: Optional[float] = Query(default=None, ge=0.0, le=1.0),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DetectionEventListResponse:
    q = db.query(DetectionEvent)
    if pothole_id:
        q = q.filter(DetectionEvent.pothole_id == pothole_id)
    if device_id:
        q = q.filter(DetectionEvent.device_id == device_id)
    if date_from is not None:
        q = q.filter(DetectionEvent.captured_at >= ensure_utc(date_from))
    if date_to is not None:
        q = q.filter(DetectionEvent.captured_at <= ensure_utc(date_to))
    if min_confidence is not None:
        q = q.filter(DetectionEvent.confidence >= min_confidence)

    total = q.count()
    rows = (
        q.order_by(DetectionEvent.captured_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return DetectionEventListResponse(
        items=[DetectionEventOut.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/gps-observations",
    response_model=GPSObservationBatchResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_device)],
)
def ingest_gps_observations(
    payload: GPSObservationBatchRequest,
    response: Response,
    device: Device = Depends(authenticate_device),
    db: Session = Depends(get_db),
) -> GPSObservationBatchResponse:
    if not payload.items:
        response.status_code = status.HTTP_200_OK
        return GPSObservationBatchResponse(accepted=0, duplicate_ignored=0, results=[])

    keys = [item.idempotency_key for item in payload.items]
    existing_keys = {
        row[0]
        for row in db.query(GPSObservation.idempotency_key)
        .filter(GPSObservation.idempotency_key.in_(keys))
        .all()
    }

    accepted = 0
    duplicate_ignored = 0
    results = []
    seen_in_batch = set()
    now = utcnow()

    for item in payload.items:
        if item.device_id != device.device_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="GPS observation device_id does not match X-Device-ID",
            )
        if item.idempotency_key in existing_keys or item.idempotency_key in seen_in_batch:
            duplicate_ignored += 1
            results.append(
                GPSObservationBatchItemResult(
                    idempotency_key=item.idempotency_key,
                    status="duplicate_ignored",
                )
            )
            continue

        seen_in_batch.add(item.idempotency_key)
        has_coords = item.fix_status not in ("no_fix", "unavailable") and (
            item.latitude is not None and item.longitude is not None
        )
        obs = GPSObservation(
            id=new_uuid(),
            idempotency_key=item.idempotency_key,
            device_id=device.device_id,
            observed_at=ensure_utc(item.observed_at_utc),
            latitude=item.latitude if has_coords else None,
            longitude=item.longitude if has_coords else None,
            altitude_m=item.altitude_m if has_coords else None,
            fix_status=item.fix_status,
            satellites_used=item.satellites_used,
            hdop=item.hdop,
            speed_mps=item.speed_mps,
            heading_deg=item.heading_deg,
            source=item.source,
            received_at=now,
        )
        db.add(obs)
        accepted += 1
        results.append(
            GPSObservationBatchItemResult(
                idempotency_key=item.idempotency_key,
                status="created",
            )
        )

    device.last_sync_at = now
    device.updated_at = now
    db.add(
        UploadSynchronizationLog(
            id=new_uuid(),
            device_id=device.device_id,
            idempotency_key=payload.items[0].idempotency_key,
            operation="gps_batch",
            sync_status="completed" if accepted > 0 else "duplicate_ignored",
            http_status=status.HTTP_201_CREATED if accepted > 0 else status.HTTP_200_OK,
            created_at=now,
        )
    )
    db.commit()

    response.status_code = (
        status.HTTP_201_CREATED if accepted > 0 else status.HTTP_200_OK
    )
    return GPSObservationBatchResponse(
        accepted=accepted,
        duplicate_ignored=duplicate_ignored,
        results=results,
    )
