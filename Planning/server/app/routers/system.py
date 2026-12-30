"""System health and audit log routes."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..models import Device, SystemAuditLog, User
from ..schemas import AuditLogListResponse, AuditLogOut, SystemHealthResponse
from ..security import rate_limit_api, require_roles
from ..services.analytics import is_device_offline
from ..services.association import ensure_utc

router = APIRouter(tags=["system", "audit"])


@router.get("/system/health", response_model=SystemHealthResponse)
def system_health(db: Session = Depends(get_db)) -> SystemHealthResponse:
    cfg = get_settings()
    now = datetime.now(timezone.utc)

    db_status = "ok"
    db_dialect = db.bind.dialect.name if db.bind is not None else "unknown"
    total_devices = 0
    active_devices = 0
    offline_devices = 0
    try:
        db.execute(text("SELECT 1"))
        devices = db.query(Device).all()
        total_devices = len(devices)
        for dev in devices:
            if is_device_offline(
                dev.last_heartbeat_at, now, cfg.HEARTBEAT_OFFLINE_THRESHOLD_SEC
            ):
                offline_devices += 1
            else:
                active_devices += 1
    except Exception:
        db_status = "error"

    storage_root = cfg.evidence_root_path
    storage_writable = False
    storage_status = "ok"
    try:
        storage_root.mkdir(parents=True, exist_ok=True)
        probe = storage_root / ".health_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        storage_writable = True
    except OSError:
        storage_status = "error"

    overall_status = "ok" if db_status == "ok" and storage_status == "ok" else "degraded"

    return SystemHealthResponse(
        status=overall_status,  # type: ignore[arg-type]
        database={"status": db_status, "dialect": db_dialect},
        storage={
            "status": storage_status,
            "root": str(storage_root),
            "writable": storage_writable,
        },
        devices={
            "total": total_devices,
            "active": active_devices,
            "offline": offline_devices,
        },
        heartbeat_offline_threshold_sec=cfg.HEARTBEAT_OFFLINE_THRESHOLD_SEC,
        server_time_utc=now,
    )


@router.get(
    "/audit-logs",
    response_model=AuditLogListResponse,
    dependencies=[Depends(rate_limit_api)],
)
def list_audit_logs(
    actor_id: Optional[str] = Query(default=None),
    action: Optional[str] = Query(default=None),
    resource_type: Optional[str] = Query(default=None),
    resource_id: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    _user: User = Depends(require_roles("reviewer", "admin")),
    db: Session = Depends(get_db),
) -> AuditLogListResponse:
    q = db.query(SystemAuditLog)
    if actor_id:
        q = q.filter(SystemAuditLog.actor_id == actor_id)
    if action:
        q = q.filter(SystemAuditLog.action == action)
    if resource_type:
        q = q.filter(SystemAuditLog.resource_type == resource_type)
    if resource_id:
        q = q.filter(SystemAuditLog.resource_id == resource_id)
    if date_from is not None:
        q = q.filter(SystemAuditLog.created_at >= ensure_utc(date_from))
    if date_to is not None:
        q = q.filter(SystemAuditLog.created_at <= ensure_utc(date_to))

    total = q.count()
    rows = (
        q.order_by(SystemAuditLog.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return AuditLogListResponse(
        items=[AuditLogOut.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )
