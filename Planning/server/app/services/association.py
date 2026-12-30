"""Pothole spatial/temporal association, concurrency-safe code generation, and model auto-registration."""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Optional, Tuple

from sqlalchemy import func, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import Settings, get_settings
from ..models import (
    DetectionEvent,
    Device,
    ModelVersion,
    PotholeEntity,
    UploadSynchronizationLog,
    new_uuid,
    utcnow,
)
from ..schemas import DetectionEventIn

SEVERITY_RANK = {
    "unknown": 0,
    "low": 1,
    "medium": 2,
    "high": 3,
    "critical": 4,
}


def ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def haversine_distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in meters between two WGS84 coordinates."""
    earth_radius_m = 6_371_000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return earth_radius_m * c


def ensure_model_version(db: Session, version_tag: str) -> ModelVersion:
    """Idempotently resolve or auto-register an unknown model_version_tag."""
    existing = (
        db.query(ModelVersion).filter(ModelVersion.version_tag == version_tag).first()
    )
    if existing is not None:
        return existing

    try:
        with db.begin_nested():
            mv = ModelVersion(
                id=new_uuid(),
                version_tag=version_tag,
                architecture="unknown",
                framework="unknown",
                input_width=640,
                input_height=640,
                is_active=True,
                notes="Auto-registered from edge event",
                created_at=utcnow(),
            )
            db.add(mv)
            db.flush()
            return mv
    except IntegrityError:
        existing = (
            db.query(ModelVersion)
            .filter(ModelVersion.version_tag == version_tag)
            .first()
        )
        if existing is not None:
            return existing
        raise


def _next_pothole_code(db: Session, observed_at: datetime, offset: int = 0) -> str:
    utc_dt = ensure_utc(observed_at)
    prefix = f"PTH-{utc_dt.strftime('%Y%m%d')}-"
    max_code = (
        db.query(func.max(PotholeEntity.pothole_code))
        .filter(PotholeEntity.pothole_code.like(f"{prefix}%"))
        .scalar()
    )
    next_seq = 1
    if max_code and max_code.startswith(prefix):
        tail = max_code[len(prefix) :]
        if tail.isdigit():
            next_seq = int(tail) + 1
    next_seq += offset
    return f"{prefix}{next_seq:04d}"


def _effective_accuracy_m(
    location_accuracy_m: Optional[float], hdop: Optional[float]
) -> float:
    if location_accuracy_m is not None:
        return float(location_accuracy_m)
    if hdop is not None:
        return float(hdop) * 5.0
    return 5.0


def _find_matching_pothole(
    db: Session,
    payload: DetectionEventIn,
    settings: Settings,
) -> Optional[PotholeEntity]:
    if payload.gps_fix_status in ("no_fix", "unavailable"):
        return None
    if payload.latitude is None or payload.longitude is None:
        return None

    lat = float(payload.latitude)
    lon = float(payload.longitude)
    radius_m = float(settings.ASSOCIATION_RADIUS_M)

    # Bounding-box prefilter in degrees (~111,111 m per degree latitude)
    lat_delta = (radius_m / 111_000.0) * 1.5 + 0.0001
    cos_lat = max(0.1, abs(math.cos(math.radians(lat))))
    lon_delta = (radius_m / (111_000.0 * cos_lat)) * 1.5 + 0.0001

    candidates = (
        db.query(PotholeEntity)
        .filter(
            PotholeEntity.merged_into_id.is_(None),
            PotholeEntity.latitude.is_not(None),
            PotholeEntity.longitude.is_not(None),
            PotholeEntity.latitude >= lat - lat_delta,
            PotholeEntity.latitude <= lat + lat_delta,
            PotholeEntity.longitude >= lon - lon_delta,
            PotholeEntity.longitude <= lon + lon_delta,
        )
        .all()
    )
    if not candidates:
        return None

    incoming_ts = ensure_utc(payload.captured_at_utc)
    incoming_acc = _effective_accuracy_m(payload.location_accuracy_m, payload.hdop)

    best_candidate: Optional[PotholeEntity] = None
    best_dist_m = float("inf")

    for candidate in candidates:
        assert candidate.latitude is not None and candidate.longitude is not None
        dist_m = haversine_distance_m(lat, lon, candidate.latitude, candidate.longitude)
        if dist_m > radius_m:
            continue

        cand_events = (
            db.query(DetectionEvent)
            .filter(DetectionEvent.pothole_id == candidate.id)
            .all()
        )

        # 1. Compatible detection_class check
        if cand_events:
            classes = {ev.detection_class for ev in cand_events}
            if payload.detection_class not in classes:
                continue

        # 2. Same-pass track_id separation: two distinct track_ids from the same device
        # within the same pass window are distinct side-by-side potholes, NOT duplicates.
        same_pass_conflict = False
        same_pass_same_track = False
        for ev in cand_events:
            if ev.device_id == payload.device_id:
                ev_ts = ensure_utc(ev.captured_at)
                dt_sec = abs((incoming_ts - ev_ts).total_seconds())
                if dt_sec <= settings.SAME_PASS_TRACK_WINDOW_SEC:
                    if ev.track_id != payload.track_id:
                        same_pass_conflict = True
                        break
                    else:
                        same_pass_same_track = True

        if same_pass_conflict:
            continue

        # 3. GPS quality check: reject low-accuracy matches unless same device + track
        cand_acc = (
            float(candidate.location_accuracy_m)
            if candidate.location_accuracy_m is not None
            else 5.0
        )
        if not same_pass_same_track and (
            incoming_acc > settings.MAX_ASSOCIATION_ACCURACY_M
            or cand_acc > settings.MAX_ASSOCIATION_ACCURACY_M
        ):
            continue

        if dist_m < best_dist_m:
            best_dist_m = dist_m
            best_candidate = candidate

    return best_candidate


def create_pothole_entity_with_retry(
    db: Session,
    *,
    primary_device_id: str,
    observed_at: datetime,
    latitude: Optional[float],
    longitude: Optional[float],
    location_accuracy_m: Optional[float],
    severity: str,
    severity_basis: str,
    confidence: float,
    observation_count: int = 1,
    first_observed_at: Optional[datetime] = None,
    last_observed_at: Optional[datetime] = None,
    remarks: Optional[str] = None,
    max_attempts: int = 10,
) -> PotholeEntity:
    """Create a PotholeEntity with concurrency-safe PTH-YYYYMMDD-NNNN code generation."""
    utc_obs = ensure_utc(observed_at)
    first_ts = ensure_utc(first_observed_at or utc_obs)
    last_ts = ensure_utc(last_observed_at or utc_obs)

    for attempt in range(max_attempts):
        code = _next_pothole_code(db, utc_obs, offset=attempt)
        try:
            with db.begin_nested():
                entity = PotholeEntity(
                    id=new_uuid(),
                    pothole_code=code,
                    latitude=latitude,
                    longitude=longitude,
                    location_accuracy_m=location_accuracy_m,
                    status="new",
                    verification_status="unverified",
                    estimated_visual_severity=severity,
                    verified_physical_severity="unknown",
                    severity_basis=severity_basis,
                    max_confidence=confidence,
                    observation_count=observation_count,
                    primary_device_id=primary_device_id,
                    primary_evidence_id=None,
                    first_observed_at=first_ts,
                    last_observed_at=last_ts,
                    remarks=remarks,
                    created_at=utcnow(),
                    updated_at=utcnow(),
                )
                db.add(entity)
                db.flush()
                return entity
        except IntegrityError:
            if attempt == max_attempts - 1:
                raise
    raise RuntimeError("Failed to allocate unique pothole_code after retries")


def recalculate_pothole_aggregates(db: Session, pothole: PotholeEntity) -> None:
    """Recompute counts, confidence, timestamps, coordinates, and primary evidence from events."""
    events = (
        db.query(DetectionEvent)
        .filter(DetectionEvent.pothole_id == pothole.id)
        .order_by(DetectionEvent.captured_at.asc())
        .all()
    )
    if not events:
        pothole.observation_count = 0
        pothole.updated_at = utcnow()
        return

    pothole.observation_count = len(events)
    pothole.max_confidence = max(ev.confidence for ev in events)
    pothole.first_observed_at = ensure_utc(min(ev.captured_at for ev in events))
    pothole.last_observed_at = ensure_utc(max(ev.captured_at for ev in events))

    best_sev = "unknown"
    best_basis = pothole.severity_basis
    for ev in events:
        if SEVERITY_RANK.get(ev.estimated_visual_severity, 0) > SEVERITY_RANK.get(
            best_sev, 0
        ):
            best_sev = ev.estimated_visual_severity
            best_basis = ev.severity_basis
    pothole.estimated_visual_severity = best_sev
    if pothole.verification_status != "verified":
        pothole.severity_basis = best_basis

    located = [
        ev
        for ev in events
        if ev.latitude is not None
        and ev.longitude is not None
        and ev.gps_fix_status not in ("no_fix", "unavailable")
    ]
    if located:
        # Pick best accuracy event (or average of best events)
        best_loc = min(
            located,
            key=lambda e: _effective_accuracy_m(e.location_accuracy_m, e.hdop),
        )
        pothole.latitude = best_loc.latitude
        pothole.longitude = best_loc.longitude
        pothole.location_accuracy_m = _effective_accuracy_m(
            best_loc.location_accuracy_m, best_loc.hdop
        )
    else:
        pothole.latitude = None
        pothole.longitude = None
        pothole.location_accuracy_m = None

    pothole.updated_at = utcnow()


def associate_and_ingest_event(
    db: Session,
    device: Device,
    payload: DetectionEventIn,
    *,
    operation: str = "event_upload",
    settings: Optional[Settings] = None,
) -> Tuple[DetectionEvent, PotholeEntity, str]:
    """Idempotently ingest a DetectionEvent and associate/create a PotholeEntity."""
    cfg = settings or get_settings()

    if payload.device_id != device.device_id:
        raise ValueError("Payload device_id does not match authenticated X-Device-ID")

    # On SQLite WAL, acquire a write lock before opening a read snapshot so concurrent
    # workers wait on busy_timeout instead of failing with SQLITE_BUSY_SNAPSHOT.
    bind = db.get_bind()
    if (
        bind is not None
        and bind.dialect.name == "sqlite"
        and not db.in_nested_transaction()
    ):
        conn = db.connection()
        raw_conn = getattr(conn, "driver_connection", None) or getattr(
            conn.connection, "driver_connection", None
        )
        if raw_conn is not None and not getattr(raw_conn, "in_transaction", True):
            db.execute(text("BEGIN IMMEDIATE"))

    # 1. Idempotency check by idempotency_key or event_id
    existing_event = (
        db.query(DetectionEvent)
        .filter(
            (DetectionEvent.idempotency_key == payload.idempotency_key)
            | (DetectionEvent.id == payload.event_id)
        )
        .first()
    )
    if existing_event is not None:
        pothole = (
            db.get(PotholeEntity, existing_event.pothole_id)
            if existing_event.pothole_id
            else None
        )
        if pothole is None:
            raise RuntimeError("Existing detection event missing linked pothole_entity")
        db.add(
            UploadSynchronizationLog(
                id=new_uuid(),
                device_id=device.device_id,
                event_id=existing_event.id,
                idempotency_key=payload.idempotency_key,
                operation=operation,
                sync_status="duplicate_ignored",
                http_status=200,
                created_at=utcnow(),
            )
        )
        db.flush()
        return existing_event, pothole, "duplicate_ignored"

    # 2. Resolve / auto-register ModelVersion
    model_version = ensure_model_version(db, payload.model_version)

    # 3. Determine GPS validity (never fabricate coordinates)
    has_valid_gps = (
        payload.gps_fix_status not in ("no_fix", "unavailable")
        and payload.latitude is not None
        and payload.longitude is not None
    )
    ev_lat = float(payload.latitude) if has_valid_gps else None
    ev_lon = float(payload.longitude) if has_valid_gps else None
    ev_acc = (
        _effective_accuracy_m(payload.location_accuracy_m, payload.hdop)
        if has_valid_gps
        else None
    )

    captured_dt = ensure_utc(payload.captured_at_utc)
    gps_dt = ensure_utc(payload.gps_timestamp_utc) if payload.gps_timestamp_utc else None
    sev_basis = payload.severity_basis or "uncalibrated_visual"

    # 4. Associate to existing PotholeEntity or create a new one, and insert DetectionEvent
    # inside a savepoint so a concurrent identical event race rolls back cleanly with no orphan PotholeEntity.
    nested = db.begin_nested()
    try:
        matched_pothole = _find_matching_pothole(db, payload, cfg) if has_valid_gps else None

        if matched_pothole is not None:
            matched_pothole.observation_count += 1
            matched_pothole.max_confidence = max(
                matched_pothole.max_confidence, payload.confidence
            )
            if captured_dt < ensure_utc(matched_pothole.first_observed_at):
                matched_pothole.first_observed_at = captured_dt
            if captured_dt > ensure_utc(matched_pothole.last_observed_at):
                matched_pothole.last_observed_at = captured_dt
            if SEVERITY_RANK.get(payload.estimated_visual_severity, 0) > SEVERITY_RANK.get(
                matched_pothole.estimated_visual_severity, 0
            ):
                matched_pothole.estimated_visual_severity = payload.estimated_visual_severity
                if matched_pothole.verification_status != "verified":
                    matched_pothole.severity_basis = sev_basis
            if ev_acc is not None and (
                matched_pothole.location_accuracy_m is None
                or ev_acc < matched_pothole.location_accuracy_m
            ):
                matched_pothole.latitude = ev_lat
                matched_pothole.longitude = ev_lon
                matched_pothole.location_accuracy_m = ev_acc
            matched_pothole.updated_at = utcnow()
            pothole = matched_pothole
        else:
            pothole = create_pothole_entity_with_retry(
                db,
                primary_device_id=device.device_id,
                observed_at=captured_dt,
                latitude=ev_lat,
                longitude=ev_lon,
                location_accuracy_m=ev_acc,
                severity=payload.estimated_visual_severity,
                severity_basis=sev_basis,
                confidence=payload.confidence,
                observation_count=1,
                first_observed_at=captured_dt,
                last_observed_at=captured_dt,
            )

        # 5. Create DetectionEvent
        event = DetectionEvent(
            id=payload.event_id,
            idempotency_key=payload.idempotency_key,
            pothole_id=pothole.id,
            device_id=device.device_id,
            model_version_id=model_version.id,
            model_version_tag=payload.model_version,
            camera_id=payload.camera_id,
            frame_id=payload.frame_id,
            track_id=payload.track_id,
            detection_class=payload.detection_class,
            confidence=payload.confidence,
            bbox_x1=payload.bbox_x1,
            bbox_y1=payload.bbox_y1,
            bbox_x2=payload.bbox_x2,
            bbox_y2=payload.bbox_y2,
            frame_width=payload.frame_width,
            frame_height=payload.frame_height,
            captured_at=captured_dt,
            detection_status=payload.detection_status,
            estimated_visual_severity=payload.estimated_visual_severity,
            severity_score=payload.severity_score,
            severity_basis=sev_basis,
            latitude=ev_lat,
            longitude=ev_lon,
            altitude_m=payload.altitude_m,
            gps_fix_status=payload.gps_fix_status,
            hdop=payload.hdop,
            satellites_used=payload.satellites_used,
            speed_mps=payload.speed_mps,
            heading_deg=payload.heading_deg,
            gps_timestamp=gps_dt,
            location_accuracy_m=ev_acc,
            location_assignment_method=payload.location_assignment_method,
            imu_accel_z_peak_g=payload.imu_accel_z_peak_g,
            received_at=utcnow(),
        )
        db.add(event)

        device.last_sync_at = utcnow()
        device.updated_at = utcnow()

        db.add(
            UploadSynchronizationLog(
                id=new_uuid(),
                device_id=device.device_id,
                event_id=event.id,
                idempotency_key=payload.idempotency_key,
                operation=operation,
                sync_status="completed",
                http_status=201,
                created_at=utcnow(),
            )
        )
        db.flush()
        nested.commit()
    except IntegrityError:
        nested.rollback()
        existing_event = (
            db.query(DetectionEvent)
            .filter(
                (DetectionEvent.idempotency_key == payload.idempotency_key)
                | (DetectionEvent.id == payload.event_id)
            )
            .first()
        )
        if existing_event is None:
            raise
        pothole = (
            db.get(PotholeEntity, existing_event.pothole_id)
            if existing_event.pothole_id
            else None
        )
        if pothole is None:
            raise RuntimeError("Existing detection event missing linked pothole_entity")
        db.refresh(pothole)
        db.add(
            UploadSynchronizationLog(
                id=new_uuid(),
                device_id=device.device_id,
                event_id=existing_event.id,
                idempotency_key=payload.idempotency_key,
                operation=operation,
                sync_status="duplicate_ignored",
                http_status=200,
                created_at=utcnow(),
            )
        )
        db.flush()
        return existing_event, pothole, "duplicate_ignored"

    return event, pothole, "created"
