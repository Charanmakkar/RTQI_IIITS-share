"""Shared fixtures and path constants for RTQI Verification & Test Suite."""

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parent.parent
EDGE_DIR = REPO_ROOT / "edge"
SERVER_DIR = REPO_ROOT / "server"
DASHBOARD_DIR = REPO_ROOT / "dashboard"
DIAGRAMS_DIR = REPO_ROOT / "diagrams"
DOCS_DIR = REPO_ROOT / "docs"
DELIVERABLES_DIR = REPO_ROOT / "deliverables"

for _p in (str(EDGE_DIR), str(SERVER_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)


@pytest.fixture()
def server_env(tmp_path, monkeypatch):
    """Isolated FastAPI TestClient backed by a fresh SQLite DB and evidence root."""
    db_path = tmp_path / "server_test.db"
    evidence_root = tmp_path / "evidence_root"
    evidence_root.mkdir(parents=True, exist_ok=True)

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path.as_posix()}")
    monkeypatch.setenv("EVIDENCE_STORAGE_ROOT", str(evidence_root))
    monkeypatch.setenv("AUTO_CREATE_TABLES", "true")
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("RATE_LIMIT_LOGIN_REQUESTS", "20")
    monkeypatch.setenv("RATE_LIMIT_LOGIN_WINDOW_SEC", "60")
    monkeypatch.setenv("RATE_LIMIT_API_REQUESTS", "1000")
    monkeypatch.setenv("RATE_LIMIT_DEVICE_REQUESTS", "1000")
    monkeypatch.setenv("INIT_ADMIN_USERNAME", "admin")
    monkeypatch.setenv("INIT_ADMIN_PASSWORD", "Admin@12345!")
    monkeypatch.setenv("DEVICE_BOOTSTRAP_TOKEN", "test-bootstrap-token")
    monkeypatch.setenv("ALLOW_VIEWER_ORIGINAL_EVIDENCE", "false")
    monkeypatch.setenv("MAX_EVIDENCE_UPLOAD_BYTES", "10485760")

    from app.config import clear_settings_cache
    from app.database import dispose_engine, reset_engine
    from app.main import create_app
    from app.security import rate_limiter

    clear_settings_cache()
    rate_limiter.reset()
    reset_engine(f"sqlite:///{db_path.as_posix()}")

    app = create_app()
    with TestClient(app) as client:
        yield {
            "app": app,
            "client": client,
            "db_path": db_path,
            "evidence_root": evidence_root,
        }

    dispose_engine()
    clear_settings_cache()
    rate_limiter.reset()
