"""System audit log helper."""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from ..models import SystemAuditLog, new_uuid, utcnow


def write_audit_log(
    db: Session,
    *,
    actor_type: str,
    actor_id: str,
    action: str,
    resource_type: str,
    resource_id: str,
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
) -> SystemAuditLog:
    entry = SystemAuditLog(
        id=new_uuid(),
        actor_type=actor_type,
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details_json=json.dumps(details or {}, default=str),
        ip_address=ip_address,
        created_at=utcnow(),
    )
    db.add(entry)
    return entry
