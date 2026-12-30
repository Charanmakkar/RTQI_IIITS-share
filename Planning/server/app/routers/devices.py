"""Device registration, heartbeat telemetry, and device listing routes."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Tuple

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..models import Device, DeviceHealthLog, User, new_uuid, utcnow
from ..schemas import (
    DeviceHealthSnapshot,
    DeviceHeartbeatRequest,
    DeviceHeartbeatResponse,
    DeviceListResponse,
    DeviceOut,
    DeviceRegisterRequest,
    DeviceRegisterResponse,
)
from ..security import (
    authenticate_admin_or_bootstrap,
    authenticate_device,
    generate_device_api_key,
    get_client_ip,
    get_current_user,
    hash_api_key,
    rate_limit_api,
    rate_limit_device,
)
from ..services.analytics import is_device_offline
from ..services.association import ensure_utc
from ..services.audit import write_audit_log

router = APIRouter(prefix="/devices", tags=["devices"])


@router.post(
    "/register",
    response_model=DeviceRegisterResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_api)],
)
def register_device(
    payload: DeviceRegisterRequest,
    request: Request,
    actor: Tuple[str, str] = Depends(authenticate_admin_or_bootstrap),
    db: Session = Depends(get_db),
) -> DeviceRegisterResponse:
    actor_type, actor_id = actor
    raw_api_key = generate_device_api_key()
    key_hash = hash_api_key(raw_api_key)
    now = utcnow()

    device = db.query(Device).filter(Device.device_id == payload.device_id).first()
    if device is None:
        device = Device(
            id=new_uuid(),
            device_id=payload.device_id,
            name=payload.name,
            hardware_model=payload.hardware_model,
            vehicle_id=payload.vehicle_id,
            api_key_hash=key_hash,
            status="offline",
            software_version=payload.software_version,
            active_model_version=payload.active_model_version,
            camera_id=payload.camera_id,
            config_json=payload.config_json,
            created_at=now,
            updated_at=now,
        )
        db.add(device)
        action = "device.register"
    else:
        device.name = payload.name
        device.hardware_model = payload.hardware_model
        device.vehicle_id = payload.vehicle_id
        device.api_key_hash = key_hash
        device.software_version = payload.software_version or device.software_version
        device.active_model_version = (
            payload.active_model_version or device.active_model_version
        )
        device.camera_id = payload.camera_id or device.camera_id
        if payload.config_json is not None:
            device.config_json = payload.config_json
        device.updated_at = now
        action = "device.rotate_key"

    write_audit_log(
        db,
        actor_type=actor_type,
        actor_id=actor_id,
        action=action,
        resource_type="device",
        resource_id=device.device_id,
        details={"name": device.name, "hardware_model": device.hardware_model},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(device)

    return DeviceRegisterResponse(
        id=device.id,
        device_id=device.device_id,
        name=device.name,
        status=device.status,
        api_key=raw_api_key,
        created_at=device.created_at,
    )


@router.post(
    "/heartbeat",
    response_model=DeviceHeartbeatResponse,
    dependencies=[Depends(rate_limit_device)],
)
def device_heartbeat(
    payload: DeviceHeartbeatRequest,
    device: Device = Depends(authenticate_device),
    db: Session = Depends(get_db),
) -> DeviceHeartbeatResponse:
    if payload.device_id != device.device_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Heartbeat device_id does not match X-Device-ID",
        )

    now = utcnow()
    recorded_at = ensure_utc(payload.recorded_at_utc)
    last_sync_at = ensure_utc(payload.last_sync_at_utc) if payload.last_sync_at_utc else None

    health_row = DeviceHealthLog(
        id=new_uuid(),
        device_id=device.device_id,
        recorded_at=recorded_at,
        cpu_usage_pct=payload.cpu_usage_pct,
        gpu_usage_pct=payload.gpu_usage_pct,
        ram_usage_pct=payload.ram_usage_pct,
        temperature_c=payload.temperature_c,
        storage_free_mb=payload.storage_free_mb,
        storage_total_mb=payload.storage_total_mb,
        camera_status=payload.camera_status,
        gps_status=payload.gps_status,
        gps_fix_status=payload.gps_fix_status,
        gps_satellites=payload.gps_satellites,
        gps_hdop=payload.gps_hdop,
        inference_fps=payload.inference_fps,
        inference_latency_ms=payload.inference_latency_ms,
        detection_count_total=payload.detection_count_total,
        upload_queue_size=payload.upload_queue_size,
        software_version=payload.software_version,
        model_version=payload.model_version,
        last_sync_at=last_sync_at,
    )
    db.add(health_row)

    degraded = payload.camera_status in (
        "error",
        "disconnected",
        "offline",
        "degraded",
    ) or (payload.gps_status in ("error", "disconnected", "degraded"))
    if device.status != "maintenance":
        device.status = "degraded" if degraded else "online"
    device.last_heartbeat_at = now
    if last_sync_at is not None:
        device.last_sync_at = last_sync_at
    if payload.software_version:
        device.software_version = payload.software_version
    if payload.model_version:
        device.active_model_version = payload.model_version
    device.updated_at = now

    db.commit()

    return DeviceHeartbeatResponse(
        status="ok",
        device_id=device.device_id,
        server_time_utc=now,
        device_status=device.status,
    )


@router.get(
    "",
    response_model=DeviceListResponse,
    dependencies=[Depends(rate_limit_api)],
)
def list_devices(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DeviceListResponse:
    cfg = get_settings()
    now = datetime.now(timezone.utc)
    threshold_sec = cfg.HEARTBEAT_OFFLINE_THRESHOLD_SEC

    devices = db.query(Device).order_by(Device.device_id.asc()).all()
    items = []
    for dev in devices:
        latest_health = (
            db.query(DeviceHealthLog)
            .filter(DeviceHealthLog.device_id == dev.device_id)
            .order_by(DeviceHealthLog.recorded_at.desc())
            .first()
        )
        offline = is_device_offline(dev.last_heartbeat_at, now, threshold_sec)
        computed_status = dev.status
        if offline and dev.status == "online":
            computed_status = "offline"

        health_snap = (
            DeviceHealthSnapshot(
                recorded_at=latest_health.recorded_at,
                cpu_usage_pct=latest_health.cpu_usage_pct,
                gpu_usage_pct=latest_health.gpu_usage_pct,
                ram_usage_pct=latest_health.ram_usage_pct,
                temperature_c=latest_health.temperature_c,
                storage_free_mb=latest_health.storage_free_mb,
                storage_total_mb=latest_health.storage_total_mb,
                camera_status=latest_health.camera_status,
                gps_status=latest_health.gps_status,
                gps_fix_status=latest_health.gps_fix_status,
                gps_satellites=latest_health.gps_satellites,
                gps_hdop=latest_health.gps_hdop,
                inference_fps=latest_health.inference_fps,
                inference_latency_ms=latest_health.inference_latency_ms,
                detection_count_total=latest_health.detection_count_total,
                upload_queue_size=latest_health.upload_queue_size,
            )
            if latest_health is not None
            else None
        )

        items.append(
            DeviceOut(
                id=dev.id,
                device_id=dev.device_id,
                name=dev.name,
                hardware_model=dev.hardware_model,
                vehicle_id=dev.vehicle_id,
                status=computed_status,
                is_offline=offline,
                software_version=dev.software_version,
                active_model_version=dev.active_model_version,
                camera_id=dev.camera_id,
                last_heartbeat_at=dev.last_heartbeat_at,
                last_sync_at=dev.last_sync_at,
                latest_health=health_snap,
                created_at=dev.created_at,
                updated_at=dev.updated_at,
            )
        )

    return DeviceListResponse(
        items=items,
        total=len(items),
        offline_threshold_sec=threshold_sec,
    )
