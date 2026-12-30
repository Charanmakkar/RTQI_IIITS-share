"""Server authentication, initial admin bootstrap, 4-role RBAC, and rate-limiter tests."""

import hashlib
from io import BytesIO
import uuid

from PIL import Image


def _make_jpeg_bytes() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (64, 48), color=(90, 90, 90)).save(buf, format="JPEG")
    return buf.getvalue()


def _login(client, username: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert "password_hash" not in body["user"]
    return body["access_token"]


def _auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_admin_bootstrap_user_management_and_rbac_matrix(server_env):
    client = server_env["client"]

    # 1. Initial admin bootstrap login & /auth/me
    admin_tok = _login(client, "admin", "Admin@12345!")
    me_resp = client.get("/api/v1/auth/me", headers=_auth_headers(admin_tok))
    assert me_resp.status_code == 200
    assert me_resp.json()["role"] == "admin"

    # 2. Admin creates viewer, operator, reviewer users (password_hash never exposed)
    tokens = {"admin": admin_tok}
    for role in ("viewer", "operator", "reviewer"):
        uname = f"user_{role}"
        pw = f"Pass_{role}_123!"
        create_r = client.post(
            "/api/v1/users",
            headers=_auth_headers(admin_tok),
            json={
                "username": uname,
                "email": f"{uname}@rtqi.local",
                "full_name": f"Test {role.title()}",
                "password": pw,
                "role": role,
            },
        )
        assert create_r.status_code == 201, create_r.text
        assert "password_hash" not in create_r.json()
        tokens[role] = _login(client, uname, pw)

    users_list = client.get("/api/v1/users", headers=_auth_headers(admin_tok))
    assert users_list.status_code == 200
    assert users_list.json()["total"] == 4
    for u in users_list.json()["items"]:
        assert "password_hash" not in u

    # 3. Register a device (admin succeeds, others get 403)
    for role in ("viewer", "operator", "reviewer"):
        r_deny = client.post(
            "/api/v1/devices/register",
            headers=_auth_headers(tokens[role]),
            json={"device_id": "dev-deny", "name": "Denied"},
        )
        assert r_deny.status_code == 403

    dev_resp = client.post(
        "/api/v1/devices/register",
        headers=_auth_headers(admin_tok),
        json={"device_id": "jetson-rbac-01", "name": "RBAC Edge"},
    )
    assert dev_resp.status_code == 201
    dev_key = dev_resp.json()["api_key"]
    dev_headers = {"X-Device-ID": "jetson-rbac-01", "X-Device-Key": dev_key}

    # Seed two potholes (one with 2 events so we can test split + merge) and upload original + annotated evidence
    ev1_id = str(uuid.uuid4())
    ev2_id = str(uuid.uuid4())
    ev3_id = str(uuid.uuid4())

    r_ev1 = client.post(
        "/api/v1/detection-events",
        headers=dev_headers,
        json={
            "event_id": ev1_id,
            "idempotency_key": str(uuid.uuid4()),
            "device_id": "jetson-rbac-01",
            "camera_id": "cam-01",
            "frame_id": 1,
            "track_id": 10,
            "confidence": 0.90,
            "bbox_x1": 0.2,
            "bbox_y1": 0.4,
            "bbox_x2": 0.4,
            "bbox_y2": 0.6,
            "frame_width": 640,
            "frame_height": 480,
            "captured_at_utc": "2026-12-19T10:00:00Z",
            "model_version": "yolov8n-pothole-v1.0.0",
            "latitude": 13.5500,
            "longitude": 80.0200,
            "gps_fix_status": "3d_fix",
            "location_accuracy_m": 3.0,
            "location_assignment_method": "exact_sync",
        },
    )
    assert r_ev1.status_code == 201
    p1_id = r_ev1.json()["pothole_id"]

    # Repeat observation on same track -> associates to p1_id (2 events on p1_id for split test)
    r_ev2 = client.post(
        "/api/v1/detection-events",
        headers=dev_headers,
        json={
            "event_id": ev2_id,
            "idempotency_key": str(uuid.uuid4()),
            "device_id": "jetson-rbac-01",
            "camera_id": "cam-01",
            "frame_id": 2,
            "track_id": 10,
            "confidence": 0.92,
            "bbox_x1": 0.2,
            "bbox_y1": 0.4,
            "bbox_x2": 0.4,
            "bbox_y2": 0.6,
            "frame_width": 640,
            "frame_height": 480,
            "captured_at_utc": "2026-12-19T10:00:01Z",
            "model_version": "yolov8n-pothole-v1.0.0",
            "latitude": 13.55001,
            "longitude": 80.02001,
            "gps_fix_status": "3d_fix",
            "location_accuracy_m": 3.0,
            "location_assignment_method": "exact_sync",
        },
    )
    assert r_ev2.status_code == 201
    assert r_ev2.json()["pothole_id"] == p1_id

    # Third distant pothole for merge test
    r_ev3 = client.post(
        "/api/v1/detection-events",
        headers=dev_headers,
        json={
            "event_id": ev3_id,
            "idempotency_key": str(uuid.uuid4()),
            "device_id": "jetson-rbac-01",
            "camera_id": "cam-01",
            "frame_id": 10,
            "track_id": 20,
            "confidence": 0.85,
            "bbox_x1": 0.3,
            "bbox_y1": 0.5,
            "bbox_x2": 0.5,
            "bbox_y2": 0.7,
            "frame_width": 640,
            "frame_height": 480,
            "captured_at_utc": "2026-12-19T10:05:00Z",
            "model_version": "yolov8n-pothole-v1.0.0",
            "latitude": 13.5600,
            "longitude": 80.0300,
            "gps_fix_status": "3d_fix",
            "location_accuracy_m": 3.0,
            "location_assignment_method": "exact_sync",
        },
    )
    assert r_ev3.status_code == 201
    p2_id = r_ev3.json()["pothole_id"]
    assert p2_id != p1_id

    # Upload original + annotated evidence on ev1_id
    jpg = _make_jpeg_bytes()
    sha = hashlib.sha256(jpg).hexdigest()
    orig_id = str(uuid.uuid4())
    ann_id = str(uuid.uuid4())

    for eid, var in ((orig_id, "original"), (ann_id, "annotated")):
        up = client.post(
            f"/api/v1/detection-events/{ev1_id}/evidence",
            headers=dev_headers,
            data={"evidence_id": eid, "variant": var, "sha256_checksum": sha, "metadata_json": "{}"},
            files={"file": (f"{var}.jpg", jpg, "image/jpeg")},
        )
        assert up.status_code == 201, up.text

    # 4. Evidence download privacy RBAC: viewer/operator can fetch annotated (200), NOT original (403); reviewer/admin CAN fetch original (200)
    for role in ("viewer", "operator"):
        assert client.get(f"/api/v1/evidence/{ann_id}/file", headers=_auth_headers(tokens[role])).status_code == 200
        assert client.get(f"/api/v1/evidence/{orig_id}/file", headers=_auth_headers(tokens[role])).status_code == 403
    for role in ("reviewer", "admin"):
        assert client.get(f"/api/v1/evidence/{orig_id}/file", headers=_auth_headers(tokens[role])).status_code == 200

    # 5. Viewer RBAC: blocked from status update, merge, split, audit-logs, users
    assert (
        client.patch(
            f"/api/v1/potholes/{p1_id}/status",
            headers=_auth_headers(tokens["viewer"]),
            json={"status": "open"},
        ).status_code
        == 403
    )
    assert client.get("/api/v1/audit-logs", headers=_auth_headers(tokens["viewer"])).status_code == 403
    assert client.get("/api/v1/users", headers=_auth_headers(tokens["viewer"])).status_code == 403

    # 6. Operator RBAC: allowed maintenance status/notes, 403 on verification/severity/rejected/merge/split
    op_ok = client.patch(
        f"/api/v1/potholes/{p1_id}/status",
        headers=_auth_headers(tokens["operator"]),
        json={"status": "in_progress", "remarks": "Crew assigned", "maintenance_notes": "Cold patch queued"},
    )
    assert op_ok.status_code == 200
    assert op_ok.json()["pothole"]["status"] == "in_progress"

    assert (
        client.patch(
            f"/api/v1/potholes/{p1_id}/status",
            headers=_auth_headers(tokens["operator"]),
            json={"verification_status": "verified"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/potholes/{p1_id}/status",
            headers=_auth_headers(tokens["operator"]),
            json={"verified_physical_severity": "high"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/potholes/{p1_id}/status",
            headers=_auth_headers(tokens["operator"]),
            json={"status": "rejected"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/potholes/merge",
            headers=_auth_headers(tokens["operator"]),
            json={"source_pothole_ids": [p2_id], "target_pothole_id": p1_id},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/potholes/{p1_id}/split",
            headers=_auth_headers(tokens["operator"]),
            json={"event_ids": [ev2_id]},
        ).status_code
        == 403
    )

    # 7. Reviewer RBAC: verification, split, merge, audit-logs allowed; /users forbidden
    rev_ver = client.patch(
        f"/api/v1/potholes/{p1_id}/status",
        headers=_auth_headers(tokens["reviewer"]),
        json={"verification_status": "verified", "verified_physical_severity": "high"},
    )
    assert rev_ver.status_code == 200
    assert rev_ver.json()["pothole"]["verification_status"] == "verified"
    assert rev_ver.json()["pothole"]["severity_basis"] == "human_verified"

    rev_split = client.post(
        f"/api/v1/potholes/{p1_id}/split",
        headers=_auth_headers(tokens["reviewer"]),
        json={"event_ids": [ev2_id], "remarks": "Separate crack"},
    )
    assert rev_split.status_code == 201
    split_new_id = rev_split.json()["new_pothole"]["id"]

    rev_merge = client.post(
        "/api/v1/potholes/merge",
        headers=_auth_headers(tokens["reviewer"]),
        json={"source_pothole_ids": [split_new_id], "target_pothole_id": p1_id, "remarks": "Actually same"},
    )
    assert rev_merge.status_code == 200
    assert client.get("/api/v1/audit-logs", headers=_auth_headers(tokens["reviewer"])).status_code == 200
    assert client.get("/api/v1/users", headers=_auth_headers(tokens["reviewer"])).status_code == 403


def test_login_rate_limiter_returns_429_with_retry_after(server_env, monkeypatch):
    from app.config import clear_settings_cache
    from app.security import rate_limiter

    monkeypatch.setenv("RATE_LIMIT_LOGIN_REQUESTS", "3")
    monkeypatch.setenv("RATE_LIMIT_LOGIN_WINDOW_SEC", "60")
    clear_settings_cache()
    rate_limiter.reset()

    client = server_env["client"]
    for _ in range(3):
        r = client.post("/api/v1/auth/login", json={"username": "admin", "password": "wrong"})
        assert r.status_code == 401

    limited = client.post("/api/v1/auth/login", json={"username": "admin", "password": "wrong"})
    assert limited.status_code == 429
    assert "Retry-After" in limited.headers
    assert int(limited.headers["Retry-After"]) >= 1
