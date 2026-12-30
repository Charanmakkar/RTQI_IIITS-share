"""Central server configuration powered by Pydantic v2 + environment / .env."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Dict, Optional

from pydantic import BaseModel, Field

SERVER_ROOT = Path(__file__).resolve().parent.parent


def _parse_dotenv_file(env_path: Path) -> Dict[str, str]:
    parsed: Dict[str, str] = {}
    if not env_path.is_file():
        return parsed
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        parsed[key] = value
    return parsed


def _get_env_val(key: str, dotenv_map: Dict[str, str], default: Optional[str] = None) -> Optional[str]:
    if key in os.environ:
        return os.environ[key]
    if key in dotenv_map:
        return dotenv_map[key]
    return default


def _parse_bool(val: Optional[str], default: bool) -> bool:
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


class Settings(BaseModel):
    APP_NAME: str = "RTQI Pothole Monitoring Central Server"
    APP_VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = Field(default="sqlite:///./rtqi_server.db")
    EVIDENCE_STORAGE_ROOT: str = Field(default="./data/evidence")

    JWT_SECRET_KEY: str = Field(
        default="dev-insecure-change-in-production-rtqi-secret-key-32bytes"
    )
    JWT_ALGORITHM: str = Field(default="HS256")
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=480)

    DEVICE_BOOTSTRAP_TOKEN: str = Field(default="rtqi-dev-bootstrap-token")

    ASSOCIATION_RADIUS_M: float = Field(default=8.0)
    SAME_PASS_TRACK_WINDOW_SEC: float = Field(default=10.0)
    MAX_ASSOCIATION_ACCURACY_M: float = Field(default=25.0)
    HEARTBEAT_OFFLINE_THRESHOLD_SEC: int = Field(default=120)
    MAX_EVIDENCE_UPLOAD_BYTES: int = Field(default=10_485_760)

    RATE_LIMIT_ENABLED: bool = Field(default=True)
    RATE_LIMIT_LOGIN_REQUESTS: int = Field(default=20)
    RATE_LIMIT_LOGIN_WINDOW_SEC: int = Field(default=60)
    RATE_LIMIT_API_REQUESTS: int = Field(default=300)
    RATE_LIMIT_API_WINDOW_SEC: int = Field(default=60)
    RATE_LIMIT_DEVICE_REQUESTS: int = Field(default=600)
    RATE_LIMIT_DEVICE_WINDOW_SEC: int = Field(default=60)

    INIT_ADMIN_USERNAME: Optional[str] = Field(default="admin")
    INIT_ADMIN_PASSWORD: Optional[str] = Field(default="Admin@12345!")
    INIT_ADMIN_EMAIL: str = Field(default="admin@rtqi.local")
    INIT_ADMIN_FULL_NAME: str = Field(default="RTQI System Administrator")

    ALLOW_VIEWER_ORIGINAL_EVIDENCE: bool = Field(default=False)
    AUTO_CREATE_TABLES: bool = Field(default=True)
    CORS_ORIGINS: str = Field(default="*")

    @property
    def evidence_root_path(self) -> Path:
        path = Path(self.EVIDENCE_STORAGE_ROOT)
        if not path.is_absolute():
            path = (SERVER_ROOT / path).resolve()
        return path

    @classmethod
    def from_env(cls, env_file: Optional[Path] = None) -> "Settings":
        dotenv_path = env_file or (SERVER_ROOT / ".env")
        dotenv_map = _parse_dotenv_file(dotenv_path)

        raw_admin_user = _get_env_val("INIT_ADMIN_USERNAME", dotenv_map, "admin")
        raw_admin_pass = _get_env_val("INIT_ADMIN_PASSWORD", dotenv_map, "Admin@12345!")

        return cls(
            DATABASE_URL=_get_env_val("DATABASE_URL", dotenv_map, "sqlite:///./rtqi_server.db")
            or "sqlite:///./rtqi_server.db",
            EVIDENCE_STORAGE_ROOT=_get_env_val(
                "EVIDENCE_STORAGE_ROOT", dotenv_map, "./data/evidence"
            )
            or "./data/evidence",
            JWT_SECRET_KEY=_get_env_val(
                "JWT_SECRET_KEY",
                dotenv_map,
                "dev-insecure-change-in-production-rtqi-secret-key-32bytes",
            )
            or "dev-insecure-change-in-production-rtqi-secret-key-32bytes",
            JWT_ALGORITHM=_get_env_val("JWT_ALGORITHM", dotenv_map, "HS256") or "HS256",
            JWT_ACCESS_TOKEN_EXPIRE_MINUTES=int(
                _get_env_val("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", dotenv_map, "480") or "480"
            ),
            DEVICE_BOOTSTRAP_TOKEN=_get_env_val(
                "DEVICE_BOOTSTRAP_TOKEN", dotenv_map, "rtqi-dev-bootstrap-token"
            )
            or "rtqi-dev-bootstrap-token",
            ASSOCIATION_RADIUS_M=float(
                _get_env_val("ASSOCIATION_RADIUS_M", dotenv_map, "8.0") or "8.0"
            ),
            SAME_PASS_TRACK_WINDOW_SEC=float(
                _get_env_val("SAME_PASS_TRACK_WINDOW_SEC", dotenv_map, "10.0") or "10.0"
            ),
            MAX_ASSOCIATION_ACCURACY_M=float(
                _get_env_val("MAX_ASSOCIATION_ACCURACY_M", dotenv_map, "25.0") or "25.0"
            ),
            HEARTBEAT_OFFLINE_THRESHOLD_SEC=int(
                _get_env_val("HEARTBEAT_OFFLINE_THRESHOLD_SEC", dotenv_map, "120") or "120"
            ),
            MAX_EVIDENCE_UPLOAD_BYTES=int(
                _get_env_val("MAX_EVIDENCE_UPLOAD_BYTES", dotenv_map, "10485760")
                or "10485760"
            ),
            RATE_LIMIT_ENABLED=_parse_bool(
                _get_env_val("RATE_LIMIT_ENABLED", dotenv_map, "true"), True
            ),
            RATE_LIMIT_LOGIN_REQUESTS=int(
                _get_env_val("RATE_LIMIT_LOGIN_REQUESTS", dotenv_map, "20") or "20"
            ),
            RATE_LIMIT_LOGIN_WINDOW_SEC=int(
                _get_env_val("RATE_LIMIT_LOGIN_WINDOW_SEC", dotenv_map, "60") or "60"
            ),
            RATE_LIMIT_API_REQUESTS=int(
                _get_env_val("RATE_LIMIT_API_REQUESTS", dotenv_map, "300") or "300"
            ),
            RATE_LIMIT_API_WINDOW_SEC=int(
                _get_env_val("RATE_LIMIT_API_WINDOW_SEC", dotenv_map, "60") or "60"
            ),
            RATE_LIMIT_DEVICE_REQUESTS=int(
                _get_env_val("RATE_LIMIT_DEVICE_REQUESTS", dotenv_map, "600") or "600"
            ),
            RATE_LIMIT_DEVICE_WINDOW_SEC=int(
                _get_env_val("RATE_LIMIT_DEVICE_WINDOW_SEC", dotenv_map, "60") or "60"
            ),
            INIT_ADMIN_USERNAME=raw_admin_user if raw_admin_user != "" else None,
            INIT_ADMIN_PASSWORD=raw_admin_pass if raw_admin_pass != "" else None,
            INIT_ADMIN_EMAIL=_get_env_val(
                "INIT_ADMIN_EMAIL", dotenv_map, "admin@rtqi.local"
            )
            or "admin@rtqi.local",
            INIT_ADMIN_FULL_NAME=_get_env_val(
                "INIT_ADMIN_FULL_NAME", dotenv_map, "RTQI System Administrator"
            )
            or "RTQI System Administrator",
            ALLOW_VIEWER_ORIGINAL_EVIDENCE=_parse_bool(
                _get_env_val("ALLOW_VIEWER_ORIGINAL_EVIDENCE", dotenv_map, "false"), False
            ),
            AUTO_CREATE_TABLES=_parse_bool(
                _get_env_val("AUTO_CREATE_TABLES", dotenv_map, "true"), True
            ),
            CORS_ORIGINS=_get_env_val("CORS_ORIGINS", dotenv_map, "*") or "*",
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_env()


def clear_settings_cache() -> None:
    get_settings.cache_clear()


settings = get_settings()
