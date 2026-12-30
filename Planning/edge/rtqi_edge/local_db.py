"""Local SQLite WAL outbox manager for offline-first persistence and power-loss recovery."""

from contextlib import contextmanager
import logging
import os
import sqlite3
import threading
from typing import Any, Dict, Iterator, List, Optional

from rtqi_edge import utc_now_iso

logger = logging.getLogger("rtqi_edge.local_db")


class LocalDatabaseManager(object):
    """Manages SQLite WAL database, atomic transactions, and startup crash recovery."""

    def __init__(self, db_path, init_sql_path=None):
        # type: (str, Optional[str]) -> None
        self.db_path = db_path
        if init_sql_path is not None:
            self.init_sql_path = init_sql_path
        else:
            pkg_dir = os.path.dirname(os.path.abspath(__file__))
            self.init_sql_path = os.path.abspath(os.path.join(pkg_dir, "..", "sql", "init_edge.sql"))
        self._conn = None  # type: Optional[sqlite3.Connection]
        self._lock = threading.RLock()

    def connect(self):
        # type: () -> sqlite3.Connection
        with self._lock:
            if self._conn is not None:
                return self._conn
            if self.db_path != ":memory:":
                parent = os.path.dirname(os.path.abspath(self.db_path))
                if parent:
                    os.makedirs(parent, exist_ok=True)
            conn = sqlite3.connect(self.db_path, check_same_thread=False, timeout=30.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=NORMAL;")
            conn.execute("PRAGMA foreign_keys=ON;")
            self._conn = conn
            self.initialize_schema()
            return conn

    def initialize_schema(self):
        # type: () -> None
        with self._lock:
            conn = self._conn
            if conn is None:
                raise RuntimeError("Database connection not initialized")
            if os.path.exists(self.init_sql_path):
                with open(self.init_sql_path, "r", encoding="utf-8") as f:
                    sql_script = f.read()
                conn.executescript(sql_script)
                conn.commit()
            else:
                raise FileNotFoundError("SQLite init script not found: {}".format(self.init_sql_path))

    @contextmanager
    def transaction(self):
        # type: () -> Iterator[sqlite3.Connection]
        with self._lock:
            conn = self.connect()
            try:
                conn.execute("BEGIN IMMEDIATE;")
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise

    def recover_interrupted_uploads(self):
        # type: () -> Dict[str, int]
        """Reset rows left in 'uploading' state after unexpected power loss back to 'pending'."""
        with self.transaction() as conn:
            cur_events = conn.execute(
                """
                UPDATE edge_detection_events
                SET sync_status = 'pending',
                    last_error = COALESCE(last_error, 'recovered_from_interrupted_upload')
                WHERE sync_status = 'uploading'
                """
            )
            cur_evidence = conn.execute(
                """
                UPDATE edge_evidence_files
                SET upload_status = 'pending',
                    last_error = COALESCE(last_error, 'recovered_from_interrupted_upload')
                WHERE upload_status = 'uploading'
                """
            )
            recovered = {
                "events_recovered": cur_events.rowcount,
                "evidence_recovered": cur_evidence.rowcount,
            }
        if recovered["events_recovered"] or recovered["evidence_recovered"]:
            logger.warning(
                "Recovered interrupted uploads on startup: events=%d, evidence=%d",
                recovered["events_recovered"],
                recovered["evidence_recovered"],
            )
        return recovered

    def insert_event_with_evidence(self, event_row, evidence_rows):
        # type: (Dict[str, Any], List[Dict[str, Any]]) -> None
        """Atomically persist one detection event and all linked evidence records."""
        with self.transaction() as conn:
            conn.execute(
                """
                INSERT INTO edge_detection_events (
                    event_id, idempotency_key, device_id, camera_id, frame_id, track_id,
                    detection_class, confidence, bbox_x1, bbox_y1, bbox_x2, bbox_y2,
                    frame_width, frame_height, captured_at_utc, capture_monotonic_ns,
                    model_version, detection_status, estimated_visual_severity,
                    severity_score, severity_basis, latitude, longitude, altitude_m,
                    gps_fix_status, hdop, satellites_used, speed_mps, heading_deg,
                    gps_timestamp_utc, location_accuracy_m, location_assignment_method,
                    imu_accel_z_peak_g, sync_status, server_pothole_id, retry_count,
                    next_retry_at_utc, last_error, created_at_utc, synced_at_utc
                ) VALUES (
                    :event_id, :idempotency_key, :device_id, :camera_id, :frame_id, :track_id,
                    :detection_class, :confidence, :bbox_x1, :bbox_y1, :bbox_x2, :bbox_y2,
                    :frame_width, :frame_height, :captured_at_utc, :capture_monotonic_ns,
                    :model_version, :detection_status, :estimated_visual_severity,
                    :severity_score, :severity_basis, :latitude, :longitude, :altitude_m,
                    :gps_fix_status, :hdop, :satellites_used, :speed_mps, :heading_deg,
                    :gps_timestamp_utc, :location_accuracy_m, :location_assignment_method,
                    :imu_accel_z_peak_g, :sync_status, :server_pothole_id, :retry_count,
                    :next_retry_at_utc, :last_error, :created_at_utc, :synced_at_utc
                )
                """,
                event_row,
            )
            for ev in evidence_rows:
                conn.execute(
                    """
                    INSERT INTO edge_evidence_files (
                        evidence_id, event_id, variant, file_path, file_name, mime_type,
                        file_size_bytes, sha256_checksum, width_px, height_px, metadata_json,
                        upload_status, retry_count, next_retry_at_utc, last_error,
                        created_at_utc, uploaded_at_utc
                    ) VALUES (
                        :evidence_id, :event_id, :variant, :file_path, :file_name, :mime_type,
                        :file_size_bytes, :sha256_checksum, :width_px, :height_px, :metadata_json,
                        :upload_status, :retry_count, :next_retry_at_utc, :last_error,
                        :created_at_utc, :uploaded_at_utc
                    )
                    """,
                    ev,
                )

    def insert_gps_observation(self, obs_row):
        # type: (Dict[str, Any]) -> None
        with self.transaction() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO edge_gps_observations (
                    observation_id, device_id, observed_at_utc, monotonic_ns,
                    latitude, longitude, altitude_m, fix_status, satellites_used,
                    hdop, speed_mps, heading_deg, source, synced
                ) VALUES (
                    :observation_id, :device_id, :observed_at_utc, :monotonic_ns,
                    :latitude, :longitude, :altitude_m, :fix_status, :satellites_used,
                    :hdop, :speed_mps, :heading_deg, :source, :synced
                )
                """,
                obs_row,
            )

    def get_due_events(self, now_utc_iso, limit=20):
        # type: (str, int) -> List[Dict[str, Any]]
        with self._lock:
            conn = self.connect()
            rows = conn.execute(
                """
                SELECT * FROM edge_detection_events
                WHERE sync_status IN ('pending', 'retry_scheduled')
                  AND (next_retry_at_utc IS NULL OR next_retry_at_utc <= ?)
                ORDER BY created_at_utc ASC
                LIMIT ?
                """,
                (now_utc_iso, int(limit)),
            ).fetchall()
            return [dict(r) for r in rows]

    def mark_events_uploading(self, event_ids):
        # type: (List[str]) -> None
        if not event_ids:
            return
        with self.transaction() as conn:
            placeholders = ",".join(["?"] * len(event_ids))
            conn.execute(
                "UPDATE edge_detection_events SET sync_status = 'uploading' WHERE event_id IN ({})".format(
                    placeholders
                ),
                tuple(event_ids),
            )

    def mark_event_synced(self, event_id, server_pothole_id=None, synced_at_utc=None):
        # type: (str, Optional[str], Optional[str]) -> str
        """Transition event to 'event_synced', or 'completed' if 0 evidence files are linked."""
        now_iso = synced_at_utc or utc_now_iso()
        with self.transaction() as conn:
            ev_counts = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_count,
                    SUM(CASE WHEN upload_status = 'completed' THEN 1 ELSE 0 END) AS completed_count
                FROM edge_evidence_files
                WHERE event_id = ?
                """,
                (event_id,),
            ).fetchone()
            total = int(ev_counts["total_count"] or 0)
            completed = int(ev_counts["completed_count"] or 0)
            next_status = "completed" if (total == 0 or total == completed) else "event_synced"
            conn.execute(
                """
                UPDATE edge_detection_events
                SET sync_status = ?,
                    server_pothole_id = COALESCE(?, server_pothole_id),
                    synced_at_utc = COALESCE(synced_at_utc, ?),
                    last_error = NULL,
                    next_retry_at_utc = NULL
                WHERE event_id = ?
                """,
                (next_status, server_pothole_id, now_iso, event_id),
            )
            return next_status

    def mark_event_retry(self, event_id, status, retry_count, next_retry_at_utc, last_error):
        # type: (str, str, int, Optional[str], str) -> None
        with self.transaction() as conn:
            conn.execute(
                """
                UPDATE edge_detection_events
                SET sync_status = ?,
                    retry_count = ?,
                    next_retry_at_utc = ?,
                    last_error = ?
                WHERE event_id = ?
                """,
                (status, int(retry_count), next_retry_at_utc, str(last_error), event_id),
            )

    def get_due_evidence(self, now_utc_iso, limit=20):
        # type: (str, int) -> List[Dict[str, Any]]
        with self._lock:
            conn = self.connect()
            rows = conn.execute(
                """
                SELECT ef.*
                FROM edge_evidence_files ef
                JOIN edge_detection_events ev ON ef.event_id = ev.event_id
                WHERE ev.sync_status IN ('event_synced', 'completed')
                  AND ef.upload_status IN ('pending', 'retry_scheduled')
                  AND (ef.next_retry_at_utc IS NULL OR ef.next_retry_at_utc <= ?)
                ORDER BY ef.created_at_utc ASC
                LIMIT ?
                """,
                (now_utc_iso, int(limit)),
            ).fetchall()
            return [dict(r) for r in rows]

    def mark_evidence_uploading(self, evidence_id):
        # type: (str) -> None
        with self.transaction() as conn:
            conn.execute(
                "UPDATE edge_evidence_files SET upload_status = 'uploading' WHERE evidence_id = ?",
                (evidence_id,),
            )

    def mark_evidence_completed(self, evidence_id, event_id, uploaded_at_utc=None):
        # type: (str, str, Optional[str]) -> str
        """Mark evidence completed and promote parent event to 'completed' iff ALL linked evidence completed."""
        now_iso = uploaded_at_utc or utc_now_iso()
        with self.transaction() as conn:
            conn.execute(
                """
                UPDATE edge_evidence_files
                SET upload_status = 'completed',
                    uploaded_at_utc = COALESCE(uploaded_at_utc, ?),
                    last_error = NULL,
                    next_retry_at_utc = NULL
                WHERE evidence_id = ?
                """,
                (now_iso, evidence_id),
            )
            counts = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_count,
                    SUM(CASE WHEN upload_status = 'completed' THEN 1 ELSE 0 END) AS completed_count
                FROM edge_evidence_files
                WHERE event_id = ?
                """,
                (event_id,),
            ).fetchone()
            total = int(counts["total_count"] or 0)
            completed = int(counts["completed_count"] or 0)
            if total > 0 and total == completed:
                conn.execute(
                    """
                    UPDATE edge_detection_events
                    SET sync_status = 'completed',
                        synced_at_utc = COALESCE(synced_at_utc, ?)
                    WHERE event_id = ? AND sync_status = 'event_synced'
                    """,
                    (now_iso, event_id),
                )
                return "completed"
            return "event_synced"

    def mark_evidence_retry(self, evidence_id, status, retry_count, next_retry_at_utc, last_error):
        # type: (str, str, int, Optional[str], str) -> None
        with self.transaction() as conn:
            conn.execute(
                """
                UPDATE edge_evidence_files
                SET upload_status = ?,
                    retry_count = ?,
                    next_retry_at_utc = ?,
                    last_error = ?
                WHERE evidence_id = ?
                """,
                (status, int(retry_count), next_retry_at_utc, str(last_error), evidence_id),
            )

    def get_unsynced_gps_observations(self, limit=50):
        # type: (int) -> List[Dict[str, Any]]
        with self._lock:
            conn = self.connect()
            rows = conn.execute(
                """
                SELECT * FROM edge_gps_observations
                WHERE synced = 0
                ORDER BY observed_at_utc ASC
                LIMIT ?
                """,
                (int(limit),),
            ).fetchall()
            return [dict(r) for r in rows]

    def mark_gps_observations_synced(self, observation_ids):
        # type: (List[str]) -> None
        if not observation_ids:
            return
        with self.transaction() as conn:
            placeholders = ",".join(["?"] * len(observation_ids))
            conn.execute(
                "UPDATE edge_gps_observations SET synced = 1 WHERE observation_id IN ({})".format(
                    placeholders
                ),
                tuple(observation_ids),
            )

    def add_sync_log(self, entity_type, entity_id, attempt_no, status, http_status=None, message=None):
        # type: (str, str, int, str, Optional[int], Optional[str]) -> None
        with self.transaction() as conn:
            conn.execute(
                """
                INSERT INTO edge_sync_logs (
                    entity_type, entity_id, attempt_no, status, http_status, message, attempted_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (entity_type, entity_id, int(attempt_no), status, http_status, message, utc_now_iso()),
            )

    def get_event(self, event_id):
        # type: (str) -> Optional[Dict[str, Any]]
        with self._lock:
            conn = self.connect()
            row = conn.execute("SELECT * FROM edge_detection_events WHERE event_id = ?", (event_id,)).fetchone()
            return dict(row) if row is not None else None

    def get_evidence_for_event(self, event_id):
        # type: (str) -> List[Dict[str, Any]]
        with self._lock:
            conn = self.connect()
            rows = conn.execute("SELECT * FROM edge_evidence_files WHERE event_id = ?", (event_id,)).fetchall()
            return [dict(r) for r in rows]

    def get_prunable_completed_evidence(self):
        # type: () -> List[Dict[str, Any]]
        """Return completed evidence files whose parent event is also completed, ordered FIFO."""
        with self._lock:
            conn = self.connect()
            rows = conn.execute(
                """
                SELECT ef.*
                FROM edge_evidence_files ef
                JOIN edge_detection_events ev ON ef.event_id = ev.event_id
                WHERE ef.upload_status = 'completed'
                  AND ev.sync_status = 'completed'
                ORDER BY COALESCE(ef.uploaded_at_utc, ef.created_at_utc) ASC, ef.created_at_utc ASC
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def get_queue_counts(self):
        # type: () -> Dict[str, int]
        with self._lock:
            conn = self.connect()
            ev_pending = conn.execute(
                "SELECT COUNT(*) FROM edge_detection_events WHERE sync_status != 'completed'"
            ).fetchone()[0]
            ef_pending = conn.execute(
                "SELECT COUNT(*) FROM edge_evidence_files WHERE upload_status != 'completed'"
            ).fetchone()[0]
            total_events = conn.execute("SELECT COUNT(*) FROM edge_detection_events").fetchone()[0]
            return {
                "pending_events": int(ev_pending),
                "pending_evidence": int(ef_pending),
                "upload_queue_size": int(ev_pending) + int(ef_pending),
                "total_events": int(total_events),
            }

    def close(self):
        # type: () -> None
        with self._lock:
            if self._conn is not None:
                try:
                    self._conn.close()
                except Exception:
                    pass
                self._conn = None
