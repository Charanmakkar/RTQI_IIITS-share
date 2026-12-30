# RTQI Central Server & Database (`server/`)

Central FastAPI backend, SQLAlchemy 2.0 ORM (11 canonical tables), Alembic migrations, RBAC security, spatial/temporal pothole association, evidence storage, analytics, and multi-format export services for the **RTQI Pothole Detection, Geo-Tagging & Monitoring System**.

## Quick Start (Local Development)

```bash
cd server
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env

# Run database migrations & seed initial admin
alembic upgrade head
python -m app.cli seed-admin

# Start FastAPI server (also serves ../dashboard at / if present)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## CLI Commands (`python -m app.cli`)

- `python -m app.cli init-db` — Create all 11 tables directly via SQLAlchemy metadata.
- `python -m app.cli seed-admin` — Idempotently create the initial admin user from `INIT_ADMIN_*` environment variables.
- `python -m app.cli export-openapi` — Export `app.openapi()` to `server/openapi.json`.

## Architecture Highlights

- **11-Table Schema (`app/models.py`, `alembic/versions/0001_initial_schema.py`, `sql/init_postgres.sql`):**
  `devices`, `model_versions`, `users`, `pothole_entities`, `detection_events`, `detection_images`, `gps_observations`, `pothole_status_history`, `device_health_logs`, `system_audit_logs`, `upload_synchronization_logs`.
- **Two-Tier Non-Blind Pothole Association (`app/services/association.py`):**
  Matches incoming events against active `pothole_entities` within `ASSOCIATION_RADIUS_M` (default `8.0` m via Haversine) only when `detection_class`, GPS quality, and same-pass `track_id` separation agree (two distinct `track_id`s from the same device pass within `SAME_PASS_TRACK_WINDOW_SEC` are never merged). Auto-registers unknown `model_version_tag` values and allocates `PTH-YYYYMMDD-NNNN` atomically with `IntegrityError` retry.
- **Evidence Storage Security (`app/services/evidence_store.py`):**
  Enforces `MAX_EVIDENCE_UPLOAD_BYTES`, JPEG/PNG magic-byte + Pillow decode validation, `Path.resolve()` containment inside `EVIDENCE_STORAGE_ROOT`, SHA-256 verification, and idempotent `200 OK` retry vs `409 Conflict` mismatch handling.
- **4-Role RBAC (`app/security.py`):**
  `viewer` < `operator` (maintenance workflow only) < `reviewer` (verify/reject/merge/split + `original` evidence) < `admin` (user & device management). Uses PBKDF2-SHA256 + `hmac.compare_digest` and PyJWT.

## Routers, Services & Deployment Layout
- **Routers (`app/routers/`):** `analytics.py`, `auth.py`, `detections.py`, `devices.py`, `exports.py`, `potholes.py`, `system.py`
- **Services (`app/services/`):** `analytics.py`, `association.py`, `audit.py`, `evidence_store.py`, `exports.py`
- **Deployment & Ops:** `alembic/`, `sql/`, `openapi.json`, `deploy/`, `systemd/`, and `scripts/` (`install_server.sh`, `backup_db.sh`, `restore_db.sh`)
