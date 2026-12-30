"""Idempotent startup and CLI bootstrap helpers."""

from __future__ import annotations

from typing import Optional

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .config import Settings, get_settings
from .models import User, new_uuid, utcnow
from .security import hash_password
from .services.audit import write_audit_log


def seed_initial_admin(
    db: Session, settings: Optional[Settings] = None
) -> Optional[User]:
    """Create the initial admin user if no admin exists and INIT_ADMIN_* are set."""
    cfg = settings or get_settings()
    if not cfg.INIT_ADMIN_USERNAME or not cfg.INIT_ADMIN_PASSWORD:
        return None

    existing_admin = db.query(User).filter(User.role == "admin").first()
    if existing_admin is not None:
        return existing_admin

    existing_same_name = (
        db.query(User).filter(User.username == cfg.INIT_ADMIN_USERNAME).first()
    )
    if existing_same_name is not None:
        return existing_same_name

    now = utcnow()
    admin_user = User(
        id=new_uuid(),
        username=cfg.INIT_ADMIN_USERNAME,
        email=cfg.INIT_ADMIN_EMAIL,
        full_name=cfg.INIT_ADMIN_FULL_NAME,
        password_hash=hash_password(cfg.INIT_ADMIN_PASSWORD),
        role="admin",
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    try:
        db.add(admin_user)
        write_audit_log(
            db,
            actor_type="system",
            actor_id="bootstrap",
            action="user.bootstrap_admin",
            resource_type="user",
            resource_id=admin_user.id,
            details={"username": admin_user.username, "role": "admin"},
        )
        db.commit()
        db.refresh(admin_user)
        return admin_user
    except IntegrityError:
        db.rollback()
        existing_admin = db.query(User).filter(User.role == "admin").first()
        if existing_admin is not None:
            return existing_admin
        existing_same_name = (
            db.query(User).filter(User.username == cfg.INIT_ADMIN_USERNAME).first()
        )
        if existing_same_name is not None:
            return existing_same_name
        existing_same_email = (
            db.query(User).filter(User.email == cfg.INIT_ADMIN_EMAIL).first()
        )
        if existing_same_email is not None:
            return existing_same_email
        raise
