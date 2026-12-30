"""Tests for SQLite WAL outbox, state transitions, exponential backoff, and crash recovery."""

from collections import namedtuple
import os
from pathlib import Path
import sqlite3

import numpy as np
import pytest

from rtqi_edge.evidence_manager import EvidenceManager
from rtqi_edge.local_db import LocalDatabaseManager
from rtqi_edge.server_client import ServerResponse
from rtqi_edge.upload_queue import UploadQueueManager


def _sample_event(event_id: str, idem_key: str) -> dict:
    return {
        "event_id": event_id,
        "idempotency_key": idem_key,
        "device_id": "jetson-01",
        "camera_id": "cam-01",
        "frame_id": 1,
        "track_id": 1,
        "detection_class": "pothole",
        "confidence": 0.91,
        "bbox_x1": 0.2,
        "bbox_y1": 0.4,
        "bbox_x2": 0.4,
        "bbox_y2": 0.6,
        "frame_width": 640,
        "frame_height": 480,
        "captured_at_utc": "2026-12-19T10:00:00.000000Z",
        "capture_monotonic_ns": 1000000,
        "model_version": "yolov8n-pothole-v1.0.0",
        "detection_status": "confirmed",
        "estimated_visual_severity": "medium",
        "severity_score": 0.45,
        "severity_basis": "uncalibrated_visual",
        "latitude": 13.5558,
        "longitude": 80.0267,
        "altitude_m": 14.0,
        "gps_fix_status": "3d_fix",
        "hdop": 0.9,
        "satellites_used": 10,
        "speed_mps": 8.0,
        "heading_deg": 90.0,
        "gps_timestamp_utc": "2026-12-19T10:00:00.000000Z",
        "location_accuracy_m": 3.6,
        "location_assignment_method": "exact_sync",
        "imu_accel_z_peak_g": 1.15,
        "sync_status": "pending",
        "server_pothole_id": None,
        "retry_count": 0,
        "next_retry_at_utc": None,
        "last_error": None,
        "created_at_utc": "2026-12-19T10:00:00.000000Z",
        "synced_at_utc": None,
    }


def _sample_evidence(evidence_id: str, event_id: str, variant: str, file_path: Path) -> dict:
    file_path.write_bytes(b"\xff\xd8\xff\xe0dummy")
    return {
        "evidence_id": evidence_id,
        "event_id": event_id,
        "variant": variant,
        "file_path": str(file_path),
        "file_name": file_path.name,
        "mime_type": "image/jpeg",
        "file_size_bytes": file_path.stat().st_size,
        "sha256_checksum": "0" * 64,
        "width_px": 640,
        "height_px": 480,
        "metadata_json": "{}",
        "upload_status": "pending",
        "retry_count": 0,
        "next_retry_at_utc": None,
        "last_error": None,
        "created_at_utc": "2026-12-19T10:00:00.000000Z",
        "uploaded_at_utc": None,
    }


class _StubServerClient:
    def __init__(self, event_ok=True, evidence_outcomes=None, gps_ok=True):
        self.event_ok = event_ok
        self.evidence_outcomes = evidence_outcomes or {}
        self.gps_ok = gps_ok

    def upload_event(self, ev):
        if self.event_ok:
            return ServerResponse(
                ok=True,
                status_code=201,
                data={"event_id": ev["event_id"], "pothole_id": "pth-123", "idempotency_status": "created"},
            )
        return ServerResponse(ok=False, status_code=503, error="server_unavailable")

    def upload_events_batch(self, events):
        if not self.event_ok:
            return ServerResponse(ok=False, status_code=503, error="server_unavailable")
        return ServerResponse(
            ok=True,
            status_code=200,
            data={
                "results": [
                    {"event_id": e["event_id"], "pothole_id": "pth-123", "idempotency_status": "created"}
                    for e in events
                ]
            },
        )

    def upload_evidence(self, row):
        outcome = self.evidence_outcomes.get(row["variant"], (True, 201, None))
        ok, code, err = outcome
        return ServerResponse(ok=ok, status_code=code, data={}, error=err)

    def upload_gps_batch(self, _rows):
        if self.gps_ok:
            return ServerResponse(ok=True, status_code=201, data={"accepted": 1})
        return ServerResponse(ok=False, status_code=0, error="timeout")


def test_sqlite_wal_mode_and_atomic_transaction(tmp_path):
    db_path = tmp_path / "wal_test.db"
    db = LocalDatabaseManager(db_path=str(db_path))
    conn = db.connect()
    try:
        journal_mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
        fk_on = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
        assert str(journal_mode).lower() == "wal"
        assert int(fk_on) == 1

        # Atomic rollback if evidence insert fails (e.g. duplicate primary key / constraint)
        ev = _sample_event("evt-atomic-1", "idem-atomic-1")
        bad_ev = _sample_evidence("ev-dup", "evt-atomic-1", "original", tmp_path / "a.jpg")
        bad_ev_2 = _sample_evidence("ev-dup", "evt-atomic-1", "annotated", tmp_path / "b.jpg")  # duplicate PK
        with pytest.raises(sqlite3.IntegrityError):
            db.insert_event_with_evidence(ev, [bad_ev, bad_ev_2])
        assert db.get_event("evt-atomic-1") is None, "Failed transaction must roll back event insert"
    finally:
        db.close()


def test_event_synced_to_completed_only_when_all_evidence_complete(tmp_path):
    db = LocalDatabaseManager(db_path=str(tmp_path / "state.db"))
    db.connect()
    try:
        ev = _sample_event("evt-1", "idem-1")
        ev_files = [
            _sample_evidence("img-1", "evt-1", "original", tmp_path / "orig.jpg"),
            _sample_evidence("img-2", "evt-1", "annotated", tmp_path / "ann.jpg"),
        ]
        db.insert_event_with_evidence(ev, ev_files)

        # Fail 'annotated' on first pass while 'original' succeeds -> parent MUST stay 'event_synced'
        client = _StubServerClient(
            event_ok=True,
            evidence_outcomes={"original": (True, 201, None), "annotated": (False, 503, "temp_outage")},
        )
        qm = UploadQueueManager(db, client, base_backoff_sec=2.0, jitter_fn=lambda: 1.0)
        summary = qm.process_once()
        assert summary["events_synced"] == 1
        assert summary["evidence_synced"] == 1
        assert summary["evidence_retried"] == 1

        event_row = db.get_event("evt-1")
        assert event_row["sync_status"] == "event_synced"
        assert event_row["server_pothole_id"] == "pth-123"

        # Now let 'annotated' succeed -> event transitions to 'completed'
        with db.transaction() as conn:
            conn.execute("UPDATE edge_evidence_files SET next_retry_at_utc = NULL WHERE event_id = 'evt-1'")
        client.evidence_outcomes["annotated"] = (True, 201, None)
        summary2 = qm.process_once()
        assert summary2["evidence_synced"] == 1
        assert db.get_event("evt-1")["sync_status"] == "completed"

        # Event with 0 evidence rows transitions directly to 'completed'
        db.insert_event_with_evidence(_sample_event("evt-noimg", "idem-noimg"), [])
        qm.process_once()
        assert db.get_event("evt-noimg")["sync_status"] == "completed"
    finally:
        db.close()


def test_exponential_backoff_retry_and_power_loss_recovery(tmp_path):
    db = LocalDatabaseManager(db_path=str(tmp_path / "recovery.db"))
    db.connect()
    try:
        ev = _sample_event("evt-retry", "idem-retry")
        img = _sample_evidence("img-retry", "evt-retry", "original", tmp_path / "r.jpg")
        db.insert_event_with_evidence(ev, [img])

        failing_client = _StubServerClient(event_ok=False)
        qm = UploadQueueManager(
            db,
            failing_client,
            base_backoff_sec=2.0,
            max_backoff_sec=16.0,
            max_retries=3,
            jitter_fn=lambda: 1.0,
        )
        assert qm.compute_backoff_seconds(0) == 2.0
        assert qm.compute_backoff_seconds(1) == 4.0
        assert qm.compute_backoff_seconds(2) == 8.0
        assert qm.compute_backoff_seconds(5) == 16.0  # capped at max_backoff_sec

        # Attempt 1 fails -> retry_scheduled, record never deleted
        qm.process_once()
        row1 = db.get_event("evt-retry")
        assert row1["sync_status"] == "retry_scheduled"
        assert row1["retry_count"] == 1
        assert row1["next_retry_at_utc"] is not None
        assert (tmp_path / "r.jpg").is_file()

        # Simulate sudden power loss mid-upload ('uploading' left in DB)
        with db.transaction() as conn:
            conn.execute("UPDATE edge_detection_events SET sync_status = 'uploading' WHERE event_id = 'evt-retry'")
            conn.execute("UPDATE edge_evidence_files SET upload_status = 'uploading' WHERE evidence_id = 'img-retry'")

        recovered = db.recover_interrupted_uploads()
        assert recovered["events_recovered"] == 1
        assert recovered["evidence_recovered"] == 1
        assert db.get_event("evt-retry")["sync_status"] == "pending"
        assert db.get_evidence_for_event("evt-retry")[0]["upload_status"] == "pending"
    finally:
        db.close()


def test_evidence_sidecar_cleanup_and_disk_pct_pruning_stops_at_target(tmp_path, monkeypatch):
    Usage = namedtuple("Usage", "total used free")
    rng = np.random.default_rng(123)
    noisy_bgr = rng.integers(0, 255, size=(240, 320, 3), dtype=np.uint8)

    # Part A: quota-based FIFO removes sidecar + empty dir for oldest completed event and stops at target_bytes
    db = LocalDatabaseManager(db_path=str(tmp_path / "prune_a.db"))
    db.connect()
    try:
        ev_mgr = EvidenceManager(storage_dir=str(tmp_path / "ev_a"), max_storage_mb=1.0, high_watermark_pct=50.0)
        arts_old = ev_mgr.capture_evidence_bundle("evt-old", noisy_bgr, (0.2, 0.4, 0.5, 0.7), "old", {})
        arts_new = ev_mgr.capture_evidence_bundle("evt-new", noisy_bgr, (0.2, 0.4, 0.5, 0.7), "new", {})

        ev_old = _sample_event("evt-old", "idem-old")
        ev_old["created_at_utc"] = "2026-12-19T10:00:00.000000Z"
        db.insert_event_with_evidence(ev_old, [a.to_db_row() for a in arts_old])
        db.mark_event_synced("evt-old", "pth-old")
        for a in arts_old:
            db.mark_evidence_completed(a.evidence_id, "evt-old", uploaded_at_utc="2026-12-19T10:00:05.000000Z")

        ev_new = _sample_event("evt-new", "idem-new")
        ev_new["created_at_utc"] = "2026-12-19T10:01:00.000000Z"
        db.insert_event_with_evidence(ev_new, [a.to_db_row() for a in arts_new])
        db.mark_event_synced("evt-new", "pth-new")
        for a in arts_new:
            db.mark_evidence_completed(a.evidence_id, "evt-new", uploaded_at_utc="2026-12-19T10:01:05.000000Z")

        old_dir = Path(arts_old[0].file_path).parent
        new_dir = Path(arts_new[0].file_path).parent
        new_bytes = sum(p.stat().st_size for p in new_dir.iterdir())
        # Set max_storage_mb so threshold == target == new_bytes + 500 bytes
        ev_mgr.max_storage_mb = float(new_bytes + 500) / (0.5 * 1024.0 * 1024.0)

        monkeypatch.setattr("rtqi_edge.evidence_manager.shutil.disk_usage", lambda _p: Usage(10_000_000, 1_000_000, 9_000_000))
        res_a = ev_mgr.prune_completed_if_needed(db)
        assert res_a["pruned_files"] == 3
        assert not (old_dir / "evt-old_metadata.json").exists()
        assert not old_dir.exists()
        assert (new_dir / "evt-new_metadata.json").is_file()
        assert all(os.path.exists(a.file_path) for a in arts_new)
    finally:
        db.close()

    # Part B: host disk_pct >= high_watermark_pct triggers pruning even below max_storage_mb, and stops once satisfied
    db2 = LocalDatabaseManager(db_path=str(tmp_path / "prune_b.db"))
    db2.connect()
    try:
        ev_mgr_disk = EvidenceManager(storage_dir=str(tmp_path / "ev_b"), max_storage_mb=10.0, high_watermark_pct=80.0)
        arts_1 = ev_mgr_disk.capture_evidence_bundle("evt-disk-1", noisy_bgr, (0.2, 0.4, 0.5, 0.7), "d1", {})
        arts_2 = ev_mgr_disk.capture_evidence_bundle("evt-disk-2", noisy_bgr, (0.2, 0.4, 0.5, 0.7), "d2", {})

        for idx, (eid, arts, ts) in enumerate(
            [
                ("evt-disk-1", arts_1, "2026-12-19T10:00:05.000000Z"),
                ("evt-disk-2", arts_2, "2026-12-19T10:05:05.000000Z"),
            ]
        ):
            row = _sample_event(eid, f"idem-{eid}")
            db2.insert_event_with_evidence(row, [a.to_db_row() for a in arts])
            db2.mark_event_synced(eid, f"pth-{idx}")
            for a in arts:
                db2.mark_evidence_completed(a.evidence_id, eid, uploaded_at_utc=ts)

        # Host disk at 81% (100_000 total, 81_000 used) -> freeing >1_000 B drops disk_pct < 80% and exits loop
        monkeypatch.setattr("rtqi_edge.evidence_manager.shutil.disk_usage", lambda _p: Usage(100_000, 81_000, 19_000))
        res_b = ev_mgr_disk.prune_completed_if_needed(db2)
        assert res_b["pruned_files"] >= 1
        assert res_b["pruned_files"] < 6
        assert all(os.path.exists(a.file_path) for a in arts_2), "Newer completed event must not be wiped once watermark met"
    finally:
        db2.close()
