"""Server ingestion, association, code-gen, upload security, analytics & export tests."""

import csv
from datetime import datetime, timedelta, timezone
import hashlib
from io import BytesIO
import threading
import uuid
import zipfile

from fastapi import HTTPException
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from PIL import Image
import pytest


def _make_jpeg(color=(80, 80, 80)) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (120, 90), color=color).save(buf, format="JPEG")
    return buf.getvalue()


def _login_admin(client) -> str:
    r = client.post("/api/v1/auth/login", json={"username": "admin", "password": "Admin@12345!"})
    assert r.status_code == 200
    return r.json()["access_token"]


def _register_device(client, device_id: str, name: str = "Test Jetson") -> dict:
    r = client.post(
        "/api/v1/devices/register",
        headers={"X-Bootstrap-Token": "test-bootstrap-token"},
        json={"device_id": device_id, "name": name},
    )
    assert r.status_code == 201, r.text
    api_key = r.json()["api_key"]
    return {"X-Device-ID": device_id, "X-Device-Key": api_key}


def _event_payload(
    device_id: str,
    *,
    event_id: str = None,
    idem_key: str = None,
    track_id: int = 1,
    frame_id: int = 1,
    captured_at: str = "2026-12-19T10:00:00Z",
    lat: float = 13.5558,
    lon: float = 80.0267,
    fix_status: str = "3d_fix",
    model_version: str = "yolov8n-pothole-v1.0.0",
    confidence: float = 0.88,
    severity: str = "medium",
) -> dict:
    return {
        "event_id": event_id or str(uuid.uuid4()),
        "idempotency_key": idem_key or str(uuid.uuid4()),
        "device_id": device_id,
        "camera_id": "cam-front-01",
        "frame_id": frame_id,
        "track_id": track_id,
        "detection_class": "pothole",
        "confidence": confidence,
        "bbox_x1": 0.3,
        "bbox_y1": 0.5,
        "bbox_x2": 0.5,
        "bbox_y2": 0.7,
        "frame_width": 640,
        "frame_height": 480,
        "captured_at_utc": captured_at,
        "capture_monotonic_ns": 123456789,
        "model_version": model_version,
        "detection_status": "confirmed",
        "estimated_visual_severity": severity,
        "severity_score": 0.5,
        "severity_basis": "uncalibrated_visual",
        "latitude": lat,
        "longitude": lon,
        "altitude_m": 15.0 if lat is not None else None,
        "gps_fix_status": fix_status,
        "hdop": 0.9 if lat is not None else None,
        "satellites_used": 10 if lat is not None else 0,
        "speed_mps": 8.0 if lat is not None else None,
        "heading_deg": 90.0 if lat is not None else None,
        "gps_timestamp_utc": captured_at if lat is not None else None,
        "location_accuracy_m": 3.6 if lat is not None else None,
        "location_assignment_method": "exact_sync" if lat is not None else "unavailable",
        "imu_accel_z_peak_g": 1.2,
    }


def test_heartbeat_pending_uploads_kpi_and_gps_batch_idempotency(server_env):
    client = server_env["client"]
    admin_tok = _login_admin(client)
    admin_hdr = {"Authorization": f"Bearer {admin_tok}"}

    dev1 = _register_device(client, "jetson-hb-01", "Vehicle 1")
    dev2 = _register_device(client, "jetson-hb-02", "Vehicle 2")

    now = datetime.now(timezone.utc)
    # Older heartbeat for dev1 (queue=10), newer heartbeat for dev1 (queue=3) -> latest is 3
    r1 = client.post(
        "/api/v1/devices/heartbeat",
        headers=dev1,
        json={
            "device_id": "jetson-hb-01",
            "recorded_at_utc": (now - timedelta(minutes=2)).isoformat(),
            "camera_status": "online",
            "gps_status": "online",
            "upload_queue_size": 10,
            "detection_count_total": 5,
        },
    )
    assert r1.status_code == 200
    r2 = client.post(
        "/api/v1/devices/heartbeat",
        headers=dev1,
        json={
            "device_id": "jetson-hb-01",
            "recorded_at_utc": now.isoformat(),
            "camera_status": "online",
            "gps_status": "online",
            "upload_queue_size": 3,
            "detection_count_total": 8,
        },
    )
    assert r2.status_code == 200

    # Dev2 latest queue=4
    r3 = client.post(
        "/api/v1/devices/heartbeat",
        headers=dev2,
        json={
            "device_id": "jetson-hb-02",
            "recorded_at_utc": now.isoformat(),
            "camera_status": "online",
            "gps_status": "online",
            "upload_queue_size": 4,
            "detection_count_total": 2,
        },
    )
    assert r3.status_code == 200

    summary = client.get("/api/v1/analytics/summary", headers=admin_hdr).json()
    assert summary["pending_uploads"] == 7  # 3 + 4 (uses latest per device, NOT historical sum 17)
    assert summary["active_devices"] == 2
    assert summary["offline_devices"] == 0

    # GPS observations idempotency
    gps_item = {
        "idempotency_key": str(uuid.uuid4()),
        "device_id": "jetson-hb-01",
        "observed_at_utc": now.isoformat(),
        "latitude": 13.5558,
        "longitude": 80.0267,
        "fix_status": "3d_fix",
        "source": "gnss_uart",
    }
    g1 = client.post("/api/v1/gps-observations", headers=dev1, json={"items": [gps_item]})
    assert g1.status_code == 201
    assert g1.json()["accepted"] == 1
    g2 = client.post("/api/v1/gps-observations", headers=dev1, json={"items": [gps_item]})
    assert g2.status_code == 200
    assert g2.json()["duplicate_ignored"] == 1


def test_event_idempotency_model_autoreg_and_two_tier_association(server_env):
    client = server_env["client"]
    admin_tok = _login_admin(client)
    admin_hdr = {"Authorization": f"Bearer {admin_tok}"}
    dev_hdr = _register_device(client, "jetson-assoc-01")

    # 1. Single event ingestion + unknown model_version auto-registration
    ev_a = _event_payload(
        "jetson-assoc-01",
        track_id=101,
        captured_at="2026-12-19T10:00:00Z",
        lat=13.555800,
        lon=80.026700,
        model_version="custom-yolo11n-field-v9.9",
    )
    res1 = client.post("/api/v1/detection-events", headers=dev_hdr, json=ev_a)
    assert res1.status_code == 201
    body1 = res1.json()
    assert body1["idempotency_status"] == "created"
    assert body1["pothole_code"].startswith("PTH-20261219-")

    # Replay exact same event -> 200 duplicate_ignored, same pothole_id
    res1_dup = client.post("/api/v1/detection-events", headers=dev_hdr, json=ev_a)
    assert res1_dup.status_code == 200
    assert res1_dup.json()["idempotency_status"] == "duplicate_ignored"
    assert res1_dup.json()["pothole_id"] == body1["pothole_id"]

    # 2. Same-pass distinct track_id within 8 meters (~2m away, +1s) -> MUST remain SEPARATE pothole entity!
    ev_b = _event_payload(
        "jetson-assoc-01",
        track_id=102,
        frame_id=2,
        captured_at="2026-12-19T10:00:01Z",
        lat=13.555815,
        lon=80.026710,
    )
    res2 = client.post("/api/v1/detection-events", headers=dev_hdr, json=ev_b)
    assert res2.status_code == 201
    assert res2.json()["pothole_id"] != body1["pothole_id"]

    # 3. Repeat pass 10 minutes later near ev_a (~1.5m away) -> MUST merge into ev_a's entity
    ev_c = _event_payload(
        "jetson-assoc-01",
        track_id=505,
        frame_id=500,
        captured_at="2026-12-19T10:10:00Z",
        lat=13.555805,
        lon=80.026702,
        confidence=0.95,
    )
    res3 = client.post("/api/v1/detection-events", headers=dev_hdr, json=ev_c)
    assert res3.status_code == 201
    assert res3.json()["pothole_id"] == body1["pothole_id"]

    # 4. GPS unavailable event -> unlocated entity (latitude=None, longitude=None)
    ev_unloc = _event_payload(
        "jetson-assoc-01",
        track_id=200,
        captured_at="2026-12-19T10:12:00Z",
        lat=None,
        lon=None,
        fix_status="unavailable",
    )
    batch_res = client.post(
        "/api/v1/detection-events/batch",
        headers=dev_hdr,
        json={"items": [ev_unloc, ev_a]},
    )
    assert batch_res.status_code == 200
    results = batch_res.json()["results"]
    assert results[0]["idempotency_status"] == "created"
    assert results[1]["idempotency_status"] == "duplicate_ignored"

    unloc_detail = client.get(f"/api/v1/potholes/{results[0]['pothole_id']}", headers=admin_hdr).json()
    assert unloc_detail["pothole"]["latitude"] is None
    assert unloc_detail["pothole"]["longitude"] is None

    # Verify auto-registered model version appears in detail
    p1_detail = client.get(f"/api/v1/potholes/{body1['pothole_id']}", headers=admin_hdr).json()
    assert p1_detail["pothole"]["observation_count"] == 2
    assert any(m["version_tag"] == "custom-yolo11n-field-v9.9" for m in p1_detail["model_versions"])


def test_concurrency_safe_pothole_code_generation(server_env):
    from app.database import get_session_factory
    from app.models import Device, PotholeEntity
    from app.services.association import create_pothole_entity_with_retry

    session_factory = get_session_factory()
    db = session_factory()
    try:
        now = datetime(2026, 12, 19, 12, 0, 0, tzinfo=timezone.utc)
        db.add(
            Device(
                id=str(uuid.uuid4()),
                device_id="jetson-code-01",
                name="Code Gen",
                api_key_hash="pbkdf2_sha256$1$00$00",
                status="online",
                created_at=now,
                updated_at=now,
            )
        )
        # Pre-seed PTH-20261219-0001
        db.add(
            PotholeEntity(
                id=str(uuid.uuid4()),
                pothole_code="PTH-20261219-0001",
                primary_device_id="jetson-code-01",
                first_observed_at=now,
                last_observed_at=now,
                created_at=now,
                updated_at=now,
            )
        )
        db.commit()

        ent = create_pothole_entity_with_retry(
            db,
            primary_device_id="jetson-code-01",
            observed_at=now,
            latitude=13.5,
            longitude=80.0,
            location_accuracy_m=2.0,
            severity="low",
            severity_basis="uncalibrated_visual",
            confidence=0.8,
        )
        db.commit()
        assert ent.pothole_code == "PTH-20261219-0002"
    finally:
        db.close()


def test_evidence_upload_security_idempotency_conflict_and_exports(server_env, monkeypatch):
    from app.services.evidence_store import resolve_safe_storage_path

    client = server_env["client"]
    admin_tok = _login_admin(client)
    admin_hdr = {"Authorization": f"Bearer {admin_tok}"}
    dev_hdr = _register_device(client, "jetson-ev-01")

    # Path traversal guard check
    with pytest.raises(HTTPException) as exc_info:
        resolve_safe_storage_path("../../etc/passwd")
    assert exc_info.value.status_code == 400

    # Create located pothole in Ward-12
    ev = _event_payload("jetson-ev-01", captured_at=datetime.now(timezone.utc).isoformat(), severity="high")
    r_ev = client.post("/api/v1/detection-events", headers=dev_hdr, json=ev)
    assert r_ev.status_code == 201
    event_id = r_ev.json()["event_id"]
    pothole_id = r_ev.json()["pothole_id"]

    # Set area_zone in DB so export filters can exercise area_zone
    from app.database import get_session_factory
    from app.models import PotholeEntity

    sf = get_session_factory()
    db = sf()
    try:
        p_row = db.get(PotholeEntity, pothole_id)
        p_row.area_zone = "Ward-12"
        db.commit()
    finally:
        db.close()

    # 1. Magic-byte rejection (422)
    fake_bytes = b"not-an-image-exe-payload"
    bad_magic = client.post(
        f"/api/v1/detection-events/{event_id}/evidence",
        headers=dev_hdr,
        data={
            "evidence_id": str(uuid.uuid4()),
            "variant": "annotated",
            "sha256_checksum": hashlib.sha256(fake_bytes).hexdigest(),
            "metadata_json": "{}",
        },
        files={"file": ("bad.jpg", fake_bytes, "image/jpeg")},
    )
    assert bad_magic.status_code == 422

    # 2. Invalid slug traversal guard (422)
    jpg = _make_jpeg()
    sha = hashlib.sha256(jpg).hexdigest()
    bad_slug = client.post(
        f"/api/v1/detection-events/{event_id}/evidence",
        headers=dev_hdr,
        data={
            "evidence_id": "../escape",
            "variant": "annotated",
            "sha256_checksum": sha,
            "metadata_json": "{}",
        },
        files={"file": ("ok.jpg", jpg, "image/jpeg")},
    )
    assert bad_slug.status_code == 422

    # 3. SHA-256 checksum mismatch (422)
    bad_sha = client.post(
        f"/api/v1/detection-events/{event_id}/evidence",
        headers=dev_hdr,
        data={
            "evidence_id": str(uuid.uuid4()),
            "variant": "annotated",
            "sha256_checksum": "f" * 64,
            "metadata_json": "{}",
        },
        files={"file": ("ok.jpg", jpg, "image/jpeg")},
    )
    assert bad_sha.status_code == 422

    # 4. Size limit (413)
    from app.config import clear_settings_cache

    monkeypatch.setenv("MAX_EVIDENCE_UPLOAD_BYTES", "100")
    clear_settings_cache()
    too_big = client.post(
        f"/api/v1/detection-events/{event_id}/evidence",
        headers=dev_hdr,
        data={
            "evidence_id": str(uuid.uuid4()),
            "variant": "annotated",
            "sha256_checksum": sha,
            "metadata_json": "{}",
        },
        files={"file": ("big.jpg", jpg, "image/jpeg")},
    )
    assert too_big.status_code == 413
    monkeypatch.setenv("MAX_EVIDENCE_UPLOAD_BYTES", "10485760")
    clear_settings_cache()

    # 5. Valid upload -> 201; exact retry -> 200 duplicate_ignored; conflicting evidence_id/checksum -> 409
    ev_img_id = str(uuid.uuid4())
    ok1 = client.post(
        f"/api/v1/detection-events/{event_id}/evidence",
        headers=dev_hdr,
        data={
            "evidence_id": ev_img_id,
            "variant": "annotated",
            "sha256_checksum": sha,
            "metadata_json": '{"note": "test"}',
        },
        files={"file": ("ann.jpg", jpg, "image/jpeg")},
    )
    assert ok1.status_code == 201

    ok_retry = client.post(
        f"/api/v1/detection-events/{event_id}/evidence",
        headers=dev_hdr,
        data={
            "evidence_id": ev_img_id,
            "variant": "annotated",
            "sha256_checksum": sha,
            "metadata_json": '{"note": "test"}',
        },
        files={"file": ("ann.jpg", jpg, "image/jpeg")},
    )
    assert ok_retry.status_code == 200
    assert ok_retry.json()["idempotency_status"] == "duplicate_ignored"

    other_jpg = _make_jpeg(color=(10, 20, 30))
    conflict = client.post(
        f"/api/v1/detection-events/{event_id}/evidence",
        headers=dev_hdr,
        data={
            "evidence_id": str(uuid.uuid4()),
            "variant": "annotated",
            "sha256_checksum": hashlib.sha256(other_jpg).hexdigest(),
            "metadata_json": "{}",
        },
        files={"file": ("ann2.jpg", other_jpg, "image/jpeg")},
    )
    assert conflict.status_code == 409

    # 6. Analytics summary (all 10 KPIs) & geo-distribution
    summary = client.get("/api/v1/analytics/summary", headers=admin_hdr).json()
    for key in (
        "total_unique_potholes",
        "total_detection_events",
        "verified_potholes",
        "unverified_potholes",
        "resolved_potholes",
        "new_detections",
        "active_devices",
        "offline_devices",
        "pending_uploads",
        "evidence_count",
    ):
        assert key in summary
    assert summary["total_unique_potholes"] == 1
    assert summary["evidence_count"] == 1

    geo = client.get("/api/v1/analytics/geo-distribution", headers=admin_hdr).json()
    assert len(geo["points"]) == 1
    assert geo["areas"][0]["area_zone"] == "Ward-12"

    # 7. Exports: CSV, XLSX, PDF, ZIP with filters
    csv_r = client.get("/api/v1/exports/csv?area_zone=Ward-12", headers=admin_hdr)
    assert csv_r.status_code == 200
    rows = list(csv.DictReader(csv_r.text.splitlines()))
    assert len(rows) == 1
    assert rows[0]["pothole_id"] == pothole_id
    assert rows[0]["evidence_ids"] == ev_img_id

    xlsx_r = client.get("/api/v1/exports/xlsx?area_zone=Ward-12", headers=admin_hdr)
    assert xlsx_r.status_code == 200
    wb = load_workbook(BytesIO(xlsx_r.content))
    assert set(["Potholes", "Detection Events", "Summary"]).issubset(set(wb.sheetnames))
    assert wb["Potholes"].max_row == 2

    pdf_r = client.get("/api/v1/exports/pdf?area_zone=Ward-12", headers=admin_hdr)
    assert pdf_r.status_code == 200
    assert pdf_r.content.startswith(b"%PDF")

    zip_r = client.get("/api/v1/exports/images?area_zone=Ward-12", headers=admin_hdr)
    assert zip_r.status_code == 200
    with zipfile.ZipFile(BytesIO(zip_r.content)) as zf:
        names = zf.namelist()
        assert "manifest.csv" in names
        assert any(n.startswith("images/") and n.endswith(".jpg") for n in names)

    # Filter excluding results should return 0 data rows
    csv_empty = client.get("/api/v1/exports/csv?area_zone=NoSuchWard", headers=admin_hdr)
    assert csv_empty.status_code == 200
    assert len(list(csv.DictReader(csv_empty.text.splitlines()))) == 0


def test_concurrent_identical_event_race(server_env):
    from app.database import get_session_factory
    from app.models import DetectionEvent, PotholeEntity

    client = server_env["client"]
    app = server_env["app"]
    dev_hdr = _register_device(client, "jetson-race-01")
    payload = _event_payload(
        "jetson-race-01",
        event_id=str(uuid.uuid4()),
        idem_key=str(uuid.uuid4()),
        captured_at="2026-12-19T11:00:00Z",
    )

    n_threads = 6
    barrier = threading.Barrier(n_threads)
    results = []
    errors = []
    lock = threading.Lock()

    def _worker():
        try:
            tc = TestClient(app)
            barrier.wait(timeout=10.0)
            resp = tc.post("/api/v1/detection-events", headers=dev_hdr, json=payload)
            with lock:
                results.append((resp.status_code, resp.json() if resp.status_code in (200, 201) else resp.text))
        except Exception as exc:
            with lock:
                errors.append(repr(exc))

    threads = [threading.Thread(target=_worker) for _ in range(n_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30.0)

    assert not errors, f"Worker errors: {errors}"
    assert len(results) == n_threads
    codes = sorted(code for code, _ in results)
    assert codes == [200] * (n_threads - 1) + [201]
    pothole_ids = {body["pothole_id"] for _, body in results}
    assert len(pothole_ids) == 1

    sf = get_session_factory()
    db = sf()
    try:
        potholes = db.query(PotholeEntity).all()
        events = db.query(DetectionEvent).all()
        assert len(potholes) == 1
        assert potholes[0].observation_count == 1
        assert len(events) == 1
    finally:
        db.close()


def test_exports_images_privacy_rbac(server_env):
    client = server_env["client"]
    admin_tok = _login_admin(client)
    admin_hdr = {"Authorization": f"Bearer {admin_tok}"}

    role_headers = {}
    for role in ("viewer", "operator", "reviewer"):
        uname = f"zip_{role}"
        cr = client.post(
            "/api/v1/users",
            headers=admin_hdr,
            json={
                "username": uname,
                "email": f"{uname}@example.com",
                "full_name": f"Zip {role}",
                "password": "RoleTest@123!",
                "role": role,
            },
        )
        assert cr.status_code == 201, cr.text
        lr = client.post("/api/v1/auth/login", json={"username": uname, "password": "RoleTest@123!"})
        assert lr.status_code == 200
        role_headers[role] = {"Authorization": f"Bearer {lr.json()['access_token']}"}

    dev_hdr = _register_device(client, "jetson-priv-01")
    ev = _event_payload("jetson-priv-01", captured_at="2026-12-19T12:00:00Z")
    r_ev = client.post("/api/v1/detection-events", headers=dev_hdr, json=ev)
    assert r_ev.status_code == 201
    event_id = r_ev.json()["event_id"]

    for variant, color in (("original", (10, 20, 30)), ("annotated", (40, 50, 60))):
        jpg = _make_jpeg(color=color)
        up = client.post(
            f"/api/v1/detection-events/{event_id}/evidence",
            headers=dev_hdr,
            data={
                "evidence_id": str(uuid.uuid4()),
                "variant": variant,
                "sha256_checksum": hashlib.sha256(jpg).hexdigest(),
                "metadata_json": "{}",
            },
            files={"file": (f"{variant}.jpg", jpg, "image/jpeg")},
        )
        assert up.status_code == 201

    for restricted_role in ("viewer", "operator"):
        zresp = client.get("/api/v1/exports/images", headers=role_headers[restricted_role])
        assert zresp.status_code == 200
        with zipfile.ZipFile(BytesIO(zresp.content)) as zf:
            names = zf.namelist()
            manifest_rows = list(csv.DictReader(zf.read("manifest.csv").decode("utf-8").splitlines()))
            assert {r["variant"] for r in manifest_rows} == {"annotated"}
            assert not any("original" in n for n in names)
            assert any("annotated" in n for n in names)

    rev_resp = client.get("/api/v1/exports/images", headers=role_headers["reviewer"])
    assert rev_resp.status_code == 200
    with zipfile.ZipFile(BytesIO(rev_resp.content)) as zf:
        names = zf.namelist()
        manifest_rows = list(csv.DictReader(zf.read("manifest.csv").decode("utf-8").splitlines()))
        assert {r["variant"] for r in manifest_rows} == {"original", "annotated"}
        assert any("original" in n for n in names)
        assert any("annotated" in n for n in names)


def test_heartbeat_degraded_and_device_id_validation(server_env):
    client = server_env["client"]
    for bad_id in ("d01", "jetson.01"):
        r_bad = client.post(
            "/api/v1/devices/register",
            headers={"X-Bootstrap-Token": "test-bootstrap-token"},
            json={"device_id": bad_id, "name": "Bad Device"},
        )
        assert r_bad.status_code == 422

    dev_hdr = _register_device(client, "jetson-hb-deg")
    now = datetime.now(timezone.utc)

    hb1 = client.post(
        "/api/v1/devices/heartbeat",
        headers=dev_hdr,
        json={
            "device_id": "jetson-hb-deg",
            "recorded_at_utc": now.isoformat(),
            "camera_status": "degraded",
            "gps_status": "online",
        },
    )
    assert hb1.status_code == 200
    assert hb1.json()["device_status"] == "degraded"

    hb2 = client.post(
        "/api/v1/devices/heartbeat",
        headers=dev_hdr,
        json={
            "device_id": "jetson-hb-deg",
            "recorded_at_utc": (now + timedelta(seconds=5)).isoformat(),
            "camera_status": "online",
            "gps_status": "degraded",
        },
    )
    assert hb2.status_code == 200
    assert hb2.json()["device_status"] == "degraded"

    hb3 = client.post(
        "/api/v1/devices/heartbeat",
        headers=dev_hdr,
        json={
            "device_id": "jetson-hb-deg",
            "recorded_at_utc": (now + timedelta(seconds=10)).isoformat(),
            "camera_status": "online",
            "gps_status": "unavailable",
        },
    )
    assert hb3.status_code == 200
    assert hb3.json()["device_status"] == "online"
