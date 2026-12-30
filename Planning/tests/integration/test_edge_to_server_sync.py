"""End-to-end EdgeApplication -> Server REST API integration test with outage & retry."""

import requests

from rtqi_edge.config_manager import EdgeConfig
from rtqi_edge.server_client import ServerCommunicationManager


class _TestClientRequestsAdapter:
    """Bridges edge's requests.Session interface to FastAPI TestClient with fault injection."""

    def __init__(self, test_client):
        self.client = test_client
        self.headers = {}
        self.online = True
        self.timeout_next_evidence_after_commit = False

    @staticmethod
    def _to_path(url: str) -> str:
        prefix = "http://testserver"
        if url.startswith(prefix):
            return url[len(prefix) :]
        return url

    def request(self, method, url, json=None, timeout=None, verify=None, **kwargs):
        if not self.online:
            raise requests.ConnectionError("Simulated server outage")
        path = self._to_path(url)
        return self.client.request(method, path, json=json, headers=dict(self.headers))

    def post(self, url, data=None, files=None, json=None, timeout=None, verify=None, **kwargs):
        if not self.online:
            raise requests.ConnectionError("Simulated server outage")
        path = self._to_path(url)
        resp = self.client.post(path, data=data, files=files, json=json, headers=dict(self.headers))
        if self.timeout_next_evidence_after_commit and "/evidence" in path:
            self.timeout_next_evidence_after_commit = False
            raise requests.ReadTimeout("Simulated response timeout after server stored evidence")
        return resp

    def close(self):
        return None


def test_edge_to_server_offline_accumulation_retry_and_sync(server_env, tmp_path):
    from main import EdgeApplication

    test_client = server_env["client"]

    # 1. Admin login + register edge device on central server
    login_r = test_client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "Admin@12345!"},
    )
    assert login_r.status_code == 200
    admin_hdr = {"Authorization": f"Bearer {login_r.json()['access_token']}"}

    reg_r = test_client.post(
        "/api/v1/devices/register",
        headers=admin_hdr,
        json={
            "device_id": "jetson-e2e-01",
            "name": "E2E Vehicle 01",
            "software_version": "1.0.0",
            "active_model_version": "yolov8n-pothole-v1.0.0",
        },
    )
    assert reg_r.status_code == 201
    device_api_key = reg_r.json()["api_key"]

    # 2. Configure EdgeApplication in mock mode (synthetic road w/ pothole + mock GPS + mock HAT)
    cfg = EdgeConfig(
        {
            "device_id": "jetson-e2e-01",
            "camera": {"source_type": "synthetic", "width": 320, "height": 240, "fps": 15.0},
            "inference": {"backend": "mock", "model_version": "yolov8n-pothole-v1.0.0", "confidence_threshold": 0.4},
            "validator": {
                "min_confidence": 0.5,
                "min_consecutive_frames": 3,
                "confirmation_window_frames": 5,
                "cooldown_seconds": 60.0,
            },
            "gps": {"mode": "mock", "persist_interval_sec": 0.0},
            "hat": {"enabled": True, "mode": "mock"},
            "evidence": {"storage_dir": str(tmp_path / "edge_evidence")},
            "storage": {"db_path": str(tmp_path / "edge_outbox.db")},
            "sync": {
                "enabled": True,
                "batch_size": 10,
                "base_backoff_sec": 0.01,
                "max_backoff_sec": 0.05,
                "sync_interval_sec": 0.0,
                "heartbeat_interval_sec": 0.0,
            },
            "server": {"base_url": "http://testserver/api/v1", "device_api_key": device_api_key},
            "logging": {"log_dir": str(tmp_path / "edge_logs"), "enable_console": False},
        }
    )

    edge_app = EdgeApplication(config=cfg, mock_mode=True)
    adapter = _TestClientRequestsAdapter(test_client)
    edge_app.server_client = ServerCommunicationManager(
        base_url="http://testserver/api/v1",
        device_id="jetson-e2e-01",
        device_api_key=device_api_key,
        session=adapter,
    )
    edge_app.upload_queue.client = edge_app.server_client
    edge_app.upload_queue._jitter_fn = lambda: 1.0

    edge_app.start()
    try:
        # Phase A: Server offline during first 4 frames -> event + 3 evidence files accumulate locally
        adapter.online = False
        created_total = []
        for _ in range(4):
            step_res = edge_app.run_step(force_sync=True)
            created_total.extend(step_res["created_events"])

        assert len(created_total) == 1, "3-of-5 temporal confirmation + cooldown must emit exactly 1 event"
        event_id = created_total[0]

        q_counts = edge_app.db_manager.get_queue_counts()
        assert q_counts["pending_events"] == 1
        assert q_counts["pending_evidence"] == 3
        assert edge_app.db_manager.get_event(event_id)["sync_status"] == "retry_scheduled"

        # Phase B: Server comes back online, but first evidence upload hits post-commit timeout!
        with edge_app.db_manager.transaction() as conn:
            conn.execute("UPDATE edge_detection_events SET next_retry_at_utc = NULL")
        adapter.online = True
        adapter.timeout_next_evidence_after_commit = True
        sync_res1 = edge_app.run_step(force_sync=True)
        assert sync_res1["sync_summary"]["events_synced"] == 1
        assert sync_res1["sync_summary"]["evidence_retried"] >= 1
        # Event MUST remain 'event_synced' until all 3 evidence files are acknowledged
        assert edge_app.db_manager.get_event(event_id)["sync_status"] == "event_synced"

        # Phase C: Clear retry timer and run next sync -> timed-out evidence retries idempotently (200 OK)
        with edge_app.db_manager.transaction() as conn:
            conn.execute("UPDATE edge_evidence_files SET next_retry_at_utc = NULL")
        sync_res2 = edge_app.run_step(force_sync=True)
        assert sync_res2["sync_summary"]["evidence_synced"] >= 1
        assert edge_app.db_manager.get_event(event_id)["sync_status"] == "completed"
        assert edge_app.db_manager.get_queue_counts()["upload_queue_size"] == 0
    finally:
        edge_app.stop()

    # 3. Verify central server state via REST API
    potholes_r = test_client.get("/api/v1/potholes", headers=admin_hdr)
    assert potholes_r.status_code == 200
    assert potholes_r.json()["total"] == 1
    pothole = potholes_r.json()["items"][0]
    assert pothole["primary_evidence_id"] is not None

    detail_r = test_client.get(f"/api/v1/potholes/{pothole['id']}", headers=admin_hdr)
    assert detail_r.status_code == 200
    detail = detail_r.json()
    assert len(detail["events"]) == 1
    assert len(detail["evidence"]) == 3

    summary_r = test_client.get("/api/v1/analytics/summary", headers=admin_hdr)
    assert summary_r.status_code == 200
    summary = summary_r.json()
    assert summary["total_unique_potholes"] == 1
    assert summary["total_detection_events"] == 1
    assert summary["evidence_count"] == 3
    assert summary["active_devices"] == 1
    assert summary["pending_uploads"] == 0
