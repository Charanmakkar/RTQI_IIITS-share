"""Authentication and user management routes (/auth/*, /users/*)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, new_uuid, utcnow
from ..schemas import (
    LoginRequest,
    LoginResponse,
    UserCreateRequest,
    UserListResponse,
    UserOut,
    UserUpdateRequest,
)
from ..security import (
    create_access_token,
    get_client_ip,
    get_current_user,
    hash_password,
    rate_limit_api,
    rate_limit_login,
    require_roles,
    verify_password,
)
from ..services.audit import write_audit_log

router = APIRouter(tags=["auth", "users"])


@router.post(
    "/auth/login",
    response_model=LoginResponse,
    dependencies=[Depends(rate_limit_login)],
)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> LoginResponse:
    user = db.query(User).filter(User.username == payload.username).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    user.last_login_at = utcnow()
    token, expires_in = create_access_token(user)
    write_audit_log(
        db,
        actor_type="user",
        actor_id=user.id,
        action="user.login",
        resource_type="user",
        resource_id=user.id,
        details={"username": user.username, "role": user.role},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(user)

    return LoginResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_in,
        user=UserOut.model_validate(user),
    )


@router.get(
    "/auth/me",
    response_model=UserOut,
    dependencies=[Depends(rate_limit_api)],
)
def auth_me(current_user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(current_user)


@router.get(
    "/users",
    response_model=UserListResponse,
    dependencies=[Depends(rate_limit_api)],
)
def list_users(
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> UserListResponse:
    users = db.query(User).order_by(User.created_at.asc()).all()
    return UserListResponse(
        items=[UserOut.model_validate(u) for u in users],
        total=len(users),
    )


@router.post(
    "/users",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_api)],
)
def create_user(
    payload: UserCreateRequest,
    request: Request,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> UserOut:
    existing = (
        db.query(User)
        .filter((User.username == payload.username) | (User.email == payload.email))
        .first()
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email already exists",
        )

    now = utcnow()
    user = User(
        id=new_uuid(),
        username=payload.username,
        email=payload.email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    db.add(user)
    write_audit_log(
        db,
        actor_type="user",
        actor_id=admin.id,
        action="user.create",
        resource_type="user",
        resource_id=user.id,
        details={"username": user.username, "role": user.role},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.patch(
    "/users/{user_id}",
    response_model=UserOut,
    dependencies=[Depends(rate_limit_api)],
)
def update_user(
    user_id: str,
    payload: UserUpdateRequest,
    request: Request,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> UserOut:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User '{user_id}' not found",
        )

    changes = {}
    if payload.role is not None and payload.role != user.role:
        changes["role"] = {"from": user.role, "to": payload.role}
        user.role = payload.role
    if payload.is_active is not None and payload.is_active != user.is_active:
        changes["is_active"] = {"from": user.is_active, "to": payload.is_active}
        user.is_active = payload.is_active
    if payload.full_name is not None and payload.full_name != user.full_name:
        changes["full_name"] = {"from": user.full_name, "to": payload.full_name}
        user.full_name = payload.full_name
    if payload.password is not None:
        user.password_hash = hash_password(payload.password)
        changes["password_reset"] = True

    user.updated_at = utcnow()
    write_audit_log(
        db,
        actor_type="user",
        actor_id=admin.id,
        action="user.update",
        resource_type="user",
        resource_id=user.id,
        details=changes,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)
