"""Server schema, Alembic migration, unique constraints, and OpenAPI parity tests."""

from datetime import datetime, timezone
import json
from pathlib import Path

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

SERVER_DIR = Path(__file__).resolve().parent.parent.parent / "server"

EXPECTED_11_TABLES = {
    "devices",
    "model_versions",
    "users",
    "pothole_entities",
    "detection_events",
    "detection_images",
    "gps_observations",
    "pothole_status_history",
    "device_health_logs",
    "system_audit_logs",
    "upload_synchronization_logs",
}


def test_alembic_upgrade_head_creates_all_11_tables_and_gps_unique(tmp_path, monkeypatch):
    db_path = tmp_path / "alembic_fresh.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)

    alembic_cfg = Config(str(SERVER_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(SERVER_DIR / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")

    engine = create_engine(db_url)
    try:
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        assert EXPECTED_11_TABLES.issubset(tables), f"Missing tables: {EXPECTED_11_TABLES - tables}"

        # Verify gps_observations.idempotency_key unique constraint at DB level
        from app.models import Device, GPSObservation

        now = datetime.now(timezone.utc)
        with Session(engine) as session:
            session.add(
                Device(
                    id="dev-uuid-1",
                    device_id="jetson-mig-01",
                    name="Mig Test",
                    api_key_hash="pbkdf2_sha256$1$00$00",
                    status="offline",
                    created_at=now,
                    updated_at=now,
                )
            )
            session.commit()

            session.add(
                GPSObservation(
                    id="gps-1",
                    idempotency_key="obs-dup-key",
                    device_id="jetson-mig-01",
                    observed_at=now,
                    fix_status="3d_fix",
                    source="gnss_uart",
                    received_at=now,
                )
            )
            session.commit()

            session.add(
                GPSObservation(
                    id="gps-2",
                    idempotency_key="obs-dup-key",
                    device_id="jetson-mig-01",
                    observed_at=now,
                    fix_status="3d_fix",
                    source="gnss_uart",
                    received_at=now,
                )
            )
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()
    finally:
        engine.dispose()


def test_openapi_json_exact_parity(server_env):
    openapi_path = SERVER_DIR / "openapi.json"
    assert openapi_path.is_file(), "server/openapi.json must exist"
    saved_spec = json.loads(openapi_path.read_text(encoding="utf-8"))
    live_spec = server_env["app"].openapi()
    assert live_spec == saved_spec, "server/openapi.json is out of sync with app.openapi()"
