"""Secure evidence storage: magic-byte, Pillow decode, size limit, path-traversal & SHA-256 checks."""

from __future__ import annotations

import hashlib
import hmac
import json
import re
from io import BytesIO
from pathlib import Path
from typing import Tuple

from fastapi import HTTPException, status
from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session

from ..config import Settings, get_settings
from ..models import (
    DetectionEvent,
    DetectionImage,
    Device,
    PotholeEntity,
    UploadSynchronizationLog,
    new_uuid,
    utcnow,
)

SAFE_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{4,64}$")
ALLOWED_VARIANTS = {"original", "annotated", "thumbnail"}

JPEG_MAGIC = b"\xff\xd8\xff"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def validate_safe_slug(value: str, field_name: str) -> str:
    if not SAFE_ID_PATTERN.match(value):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid characters or length in '{field_name}'",
        )
    return value


def detect_magic_and_decode(data: bytes) -> Tuple[str, str, int, int]:
    """Verify JPEG/PNG magic bytes and decode image dimensions with Pillow."""
    if data.startswith(JPEG_MAGIC):
        expected_format = "JPEG"
        mime_type = "image/jpeg"
        ext = "jpg"
    elif data.startswith(PNG_MAGIC):
        expected_format = "PNG"
        mime_type = "image/png"
        ext = "png"
    else:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid image magic bytes; only JPEG and PNG are supported",
        )

    try:
        with Image.open(BytesIO(data)) as img:
            img.verify()
        with Image.open(BytesIO(data)) as img:
            if (img.format or "").upper() != expected_format:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Image header does not match decoded image format",
                )
            width_px, height_px = img.size
            if width_px <= 0 or height_px <= 0:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Image dimensions must be positive",
                )
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Corrupt or unreadable image payload: {exc}",
        ) from exc

    return mime_type, ext, width_px, height_px


def resolve_safe_storage_path(
    relative_path: str, settings: Optional[Settings] = None
) -> Path:
    cfg = settings or get_settings()
    root = cfg.evidence_root_path.resolve()
    candidate = (root / relative_path).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Path traversal detected outside EVIDENCE_STORAGE_ROOT",
        ) from exc
    return candidate


def store_evidence_file(
    db: Session,
    device: Device,
    event_id: str,
    *,
    evidence_id: str,
    variant: str,
    sha256_checksum: str,
    metadata_json: str,
    file_bytes: bytes,
    settings: Optional[Settings] = None,
) -> Tuple[DetectionImage, int, str]:
    """Validate, deduplicate, and store an evidence image atomically."""
    cfg = settings or get_settings()

    validate_safe_slug(event_id, "event_id")
    validate_safe_slug(evidence_id, "evidence_id")
    validate_safe_slug(device.device_id, "device_id")

    if variant not in ALLOWED_VARIANTS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid variant '{variant}'. Must be one of {sorted(ALLOWED_VARIANTS)}",
        )

    if len(file_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded evidence file is empty",
        )

    if len(file_bytes) > cfg.MAX_EVIDENCE_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=(
                f"Evidence size {len(file_bytes)} bytes exceeds "
                f"MAX_EVIDENCE_UPLOAD_BYTES ({cfg.MAX_EVIDENCE_UPLOAD_BYTES})"
            ),
        )

    # Validate metadata_json is valid JSON
    try:
        json.loads(metadata_json or "{}")
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid metadata_json: {exc}",
        ) from exc

    # Verify event exists and belongs to authenticated device
    event = db.get(DetectionEvent, event_id)
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Detection event '{event_id}' not found",
        )
    if event.device_id != device.device_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Device cannot upload evidence for another device's event",
        )

    # Magic bytes + Pillow decode
    mime_type, ext, width_px, height_px = detect_magic_and_decode(file_bytes)

    # SHA-256 verification
    computed_sha256 = hashlib.sha256(file_bytes).hexdigest().lower()
    provided_sha256 = sha256_checksum.strip().lower()
    if not hmac.compare_digest(computed_sha256, provided_sha256):
        db.add(
            UploadSynchronizationLog(
                id=new_uuid(),
                device_id=device.device_id,
                event_id=event.id,
                evidence_id=evidence_id,
                idempotency_key=f"{event.id}:{variant}",
                operation="evidence_upload",
                sync_status="failed",
                http_status=status.HTTP_422_UNPROCESSABLE_ENTITY,
                error_message="SHA-256 checksum mismatch",
                created_at=utcnow(),
            )
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="SHA-256 checksum mismatch between uploaded payload and sha256_checksum",
        )

    # Idempotency vs Conflict check on (event_id, variant)
    existing = (
        db.query(DetectionImage)
        .filter(
            DetectionImage.event_id == event.id,
            DetectionImage.variant == variant,
        )
        .first()
    )
    if existing is not None:
        if existing.id == evidence_id and hmac.compare_digest(
            existing.sha256_checksum.lower(), computed_sha256
        ):
            db.add(
                UploadSynchronizationLog(
                    id=new_uuid(),
                    device_id=device.device_id,
                    event_id=event.id,
                    evidence_id=evidence_id,
                    idempotency_key=f"{event.id}:{variant}",
                    operation="evidence_upload",
                    sync_status="duplicate_ignored",
                    http_status=status.HTTP_200_OK,
                    created_at=utcnow(),
                )
            )
            db.commit()
            return existing, status.HTTP_200_OK, "duplicate_ignored"

        db.add(
            UploadSynchronizationLog(
                id=new_uuid(),
                device_id=device.device_id,
                event_id=event.id,
                evidence_id=evidence_id,
                idempotency_key=f"{event.id}:{variant}",
                operation="evidence_upload",
                sync_status="failed",
                http_status=status.HTTP_409_CONFLICT,
                error_message="Conflicting evidence already exists for (event_id, variant)",
                created_at=utcnow(),
            )
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Evidence for this (event_id, variant) already exists with different evidence_id or checksum",
        )

    # Also guard duplicate evidence_id across different events
    existing_by_id = db.get(DetectionImage, evidence_id)
    if existing_by_id is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"evidence_id '{evidence_id}' already exists for another event",
        )

    now = utcnow()
    date_prefix = f"{now.year:04d}/{now.month:02d}/{now.day:02d}"
    file_name = f"{evidence_id}_{variant}.{ext}"
    rel_path = f"{date_prefix}/{device.device_id}/{event.id}/{file_name}"
    target_path = resolve_safe_storage_path(rel_path, cfg)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    tmp_path = target_path.with_suffix(f".{ext}.tmp")
    tmp_path.write_bytes(file_bytes)
    tmp_path.replace(target_path)

    image_row = DetectionImage(
        id=evidence_id,
        event_id=event.id,
        pothole_id=event.pothole_id,
        variant=variant,
        storage_path=rel_path,
        file_name=file_name,
        mime_type=mime_type,
        file_size_bytes=len(file_bytes),
        sha256_checksum=computed_sha256,
        width_px=width_px,
        height_px=height_px,
        metadata_json=metadata_json or "{}",
        is_immutable=True,
        uploaded_at=now,
    )
    db.add(image_row)

    # Set pothole_entities.primary_evidence_id if unset
    if event.pothole_id:
        pothole = db.get(PotholeEntity, event.pothole_id)
        if pothole is not None and not pothole.primary_evidence_id:
            pothole.primary_evidence_id = image_row.id
            pothole.updated_at = now

    device.last_sync_at = now
    device.updated_at = now

    db.add(
        UploadSynchronizationLog(
            id=new_uuid(),
            device_id=device.device_id,
            event_id=event.id,
            evidence_id=image_row.id,
            idempotency_key=f"{event.id}:{variant}",
            operation="evidence_upload",
            sync_status="completed",
            http_status=status.HTTP_201_CREATED,
            created_at=now,
        )
    )
    db.commit()
    db.refresh(image_row)
    return image_row, status.HTTP_201_CREATED, "created"
