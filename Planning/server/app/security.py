"""Authentication, PBKDF2-SHA256 hashing, PyJWT tokens, 4-role RBAC, and rate limiting."""

from __future__ import annotations

import hashlib
import hmac
import math
import secrets
import threading
import time
from collections import deque
from datetime import datetime, timedelta, timezone
from typing import Callable, Deque, Dict, Optional, Tuple

import jwt
from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import Settings, get_settings
from .database import get_db
from .models import Device, User

ROLE_HIERARCHY: Dict[str, int] = {
    "viewer": 1,
    "operator": 2,
    "reviewer": 3,
    "admin": 4,
}

bearer_scheme = HTTPBearer(auto_error=False)


# --- Password & API Key Hashing (PBKDF2-SHA256 + hmac.compare_digest) ---


def hash_secret(secret: str, iterations: int = 200_000) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", secret.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${dk.hex()}"


def verify_secret(secret: str, stored_hash: str) -> bool:
    try:
        scheme, iter_str, salt_hex, dk_hex = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        salt = bytes.fromhex(salt_hex)
        expected_dk = bytes.fromhex(dk_hex)
    except (ValueError, TypeError):
        return False

    actual_dk = hashlib.pbkdf2_hmac("sha256", secret.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(actual_dk, expected_dk)


def hash_password(password: str) -> str:
    return hash_secret(password, iterations=200_000)


def verify_password(password: str, password_hash: str) -> bool:
    return verify_secret(password, password_hash)


def hash_api_key(api_key: str) -> str:
    return hash_secret(api_key, iterations=60_000)


def verify_api_key(api_key: str, api_key_hash: str) -> bool:
    return verify_secret(api_key, api_key_hash)


def generate_device_api_key() -> str:
    return f"rtqi_dev_{secrets.token_urlsafe(32)}"


# --- PyJWT Access Tokens ---


def create_access_token(
    user: User, settings: Optional[Settings] = None
) -> Tuple[str, int]:
    cfg = settings or get_settings()
    now = datetime.now(timezone.utc)
    expires_seconds = cfg.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60
    exp = now + timedelta(seconds=expires_seconds)
    payload = {
        "sub": user.id,
        "username": user.username,
        "role": user.role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    token = jwt.encode(payload, cfg.JWT_SECRET_KEY, algorithm=cfg.JWT_ALGORITHM)
    return token, expires_seconds


def decode_access_token(token: str, settings: Optional[Settings] = None) -> dict:
    cfg = settings or get_settings()
    try:
        payload = jwt.decode(
            token,
            cfg.JWT_SECRET_KEY,
            algorithms=[cfg.JWT_ALGORITHM],
            options={"require": ["sub", "exp", "role"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload


# --- In-Memory Sliding-Window Rate Limiter ---


class InMemoryRateLimiter:
    """Bounded thread-safe sliding-window rate limiter."""

    def __init__(self, max_buckets: int = 10_000) -> None:
        self._lock = threading.Lock()
        self._buckets: Dict[str, Deque[float]] = {}
        self._max_buckets = max_buckets

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()

    def check_and_record(
        self, key: str, max_requests: int, window_seconds: int
    ) -> Tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - float(window_seconds)
        with self._lock:
            if key not in self._buckets and len(self._buckets) >= self._max_buckets:
                # Evict oldest idle buckets to keep memory bounded
                stale_keys = [
                    k
                    for k, q in self._buckets.items()
                    if not q or q[-1] <= cutoff
                ]
                for sk in stale_keys[: max(1, len(stale_keys))]:
                    self._buckets.pop(sk, None)
                if len(self._buckets) >= self._max_buckets:
                    oldest_key = next(iter(self._buckets))
                    self._buckets.pop(oldest_key, None)

            dq = self._buckets.setdefault(key, deque())
            while dq and dq[0] <= cutoff:
                dq.popleft()

            if len(dq) >= max_requests:
                retry_after = max(1, int(math.ceil(dq[0] + window_seconds - now)))
                return False, retry_after

            dq.append(now)
            return True, 0


rate_limiter = InMemoryRateLimiter()


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def _enforce_rate_limit(
    bucket: str, identifier: str, max_requests: int, window_seconds: int
) -> None:
    cfg = get_settings()
    if not cfg.RATE_LIMIT_ENABLED:
        return
    allowed, retry_after = rate_limiter.check_and_record(
        f"{bucket}:{identifier}", max_requests, window_seconds
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please retry later.",
            headers={"Retry-After": str(retry_after)},
        )


def rate_limit_login(request: Request) -> None:
    cfg = get_settings()
    _enforce_rate_limit(
        "login",
        get_client_ip(request),
        cfg.RATE_LIMIT_LOGIN_REQUESTS,
        cfg.RATE_LIMIT_LOGIN_WINDOW_SEC,
    )


def rate_limit_api(request: Request) -> None:
    cfg = get_settings()
    _enforce_rate_limit(
        "api",
        get_client_ip(request),
        cfg.RATE_LIMIT_API_REQUESTS,
        cfg.RATE_LIMIT_API_WINDOW_SEC,
    )


def rate_limit_device(
    request: Request,
    x_device_id: Optional[str] = Header(default=None, alias="X-Device-ID"),
) -> None:
    cfg = get_settings()
    ident = f"{x_device_id or 'anon'}:{get_client_ip(request)}"
    _enforce_rate_limit(
        "device",
        ident,
        cfg.RATE_LIMIT_DEVICE_REQUESTS,
        cfg.RATE_LIMIT_DEVICE_WINDOW_SEC,
    )


# --- FastAPI Auth Dependencies ---


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = decode_access_token(credentials.credentials)
    user_id = payload.get("sub")
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_min_role(min_role: str) -> Callable[[User], User]:
    required_level = ROLE_HIERARCHY[min_role]

    def _dependency(current_user: User = Depends(get_current_user)) -> User:
        user_level = ROLE_HIERARCHY.get(current_user.role, 0)
        if user_level < required_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires role '{min_role}' or higher",
            )
        return current_user

    return _dependency


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    allowed = set(allowed_roles)

    def _dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this operation",
            )
        return current_user

    return _dependency


def authenticate_device(
    x_device_id: Optional[str] = Header(default=None, alias="X-Device-ID"),
    x_device_key: Optional[str] = Header(default=None, alias="X-Device-Key"),
    db: Session = Depends(get_db),
) -> Device:
    if not x_device_id or not x_device_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-Device-ID or X-Device-Key headers",
        )
    device = db.query(Device).filter(Device.device_id == x_device_id).first()
    if device is None or not verify_api_key(x_device_key, device.api_key_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid device credentials",
        )
    return device


def authenticate_admin_or_bootstrap(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    x_bootstrap_token: Optional[str] = Header(default=None, alias="X-Bootstrap-Token"),
    db: Session = Depends(get_db),
) -> Tuple[str, str]:
    """Returns (actor_type, actor_id) when either Admin JWT or valid Bootstrap Token is supplied."""
    cfg = get_settings()
    if x_bootstrap_token and cfg.DEVICE_BOOTSTRAP_TOKEN:
        if hmac.compare_digest(x_bootstrap_token, cfg.DEVICE_BOOTSTRAP_TOKEN):
            return ("system", "bootstrap-token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid X-Bootstrap-Token",
        )

    if credentials and credentials.scheme.lower() == "bearer":
        user = get_current_user(credentials=credentials, db=db)
        if user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Device registration requires admin role or bootstrap token",
            )
        return ("user", user.id)

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Requires Admin Bearer token or X-Bootstrap-Token",
    )
