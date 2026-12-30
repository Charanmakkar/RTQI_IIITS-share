"""Persistent upload queue with exponential backoff, jitter, and strict state transitions."""

from datetime import timedelta
import logging
import random
from typing import Any, Callable, Dict, List, Optional

from rtqi_edge import format_utc_iso, utc_now, utc_now_iso
from rtqi_edge.local_db import LocalDatabaseManager
from rtqi_edge.server_client import ServerCommunicationManager

logger = logging.getLogger("rtqi_edge.upload_queue")


class UploadQueueManager(object):
    """Processes events, linked evidence files, and GPS observations in offline-safe order.

    Enforces SPEC.md Section 2.3 invariants:
    - pending -> uploading -> event_synced -> completed ONLY when ALL linked evidence files
      reach upload_status = 'completed' (or directly to completed if 0 evidence rows exist).
    - Never deletes unsynced data.
    """

    def __init__(
        self,
        db_manager,
        server_client,
        batch_size=20,
        gps_batch_size=50,
        base_backoff_sec=2.0,
        max_backoff_sec=300.0,
        max_retries=20,
        jitter_fn=None,
    ):
        # type: (LocalDatabaseManager, ServerCommunicationManager, int, int, float, float, int, Optional[Callable[[], float]]) -> None
        self.db = db_manager
        self.client = server_client
        self.batch_size = int(batch_size)
        self.gps_batch_size = int(gps_batch_size)
        self.base_backoff_sec = float(base_backoff_sec)
        self.max_backoff_sec = float(max_backoff_sec)
        self.max_retries = int(max_retries)
        self._jitter_fn = jitter_fn or (lambda: random.uniform(0.8, 1.2))
        self.last_sync_at_utc = None  # type: Optional[str]

    def compute_backoff_seconds(self, retry_count):
        # type: (int) -> float
        raw = min(self.max_backoff_sec, self.base_backoff_sec * (2 ** max(0, int(retry_count))))
        return round(raw * float(self._jitter_fn()), 3)

    def _next_retry_iso(self, retry_count):
        # type: (int) -> str
        delay = self.compute_backoff_seconds(retry_count)
        return format_utc_iso(utc_now() + timedelta(seconds=delay))

    def _sync_events(self):
        # type: () -> Dict[str, int]
        stats = {"events_synced": 0, "events_retried": 0, "events_failed": 0}
        now_iso = utc_now_iso()
        due_events = self.db.get_due_events(now_iso, limit=self.batch_size)
        if not due_events:
            return stats

        event_ids = [ev["event_id"] for ev in due_events]
        self.db.mark_events_uploading(event_ids)

        if len(due_events) == 1:
            ev = due_events[0]
            resp = self.client.upload_event(ev)
            attempt = int(ev["retry_count"]) + 1
            if resp.ok:
                pothole_id = resp.data.get("pothole_id")
                final_state = self.db.mark_event_synced(ev["event_id"], server_pothole_id=pothole_id)
                self.db.add_sync_log(
                    "event",
                    ev["event_id"],
                    attempt,
                    resp.data.get("idempotency_status", final_state),
                    http_status=resp.status_code,
                )
                self.last_sync_at_utc = utc_now_iso()
                stats["events_synced"] += 1
            else:
                self._handle_event_failure(ev, attempt, resp.status_code, resp.error or "upload_failed", stats)
            return stats

        # Batch upload
        resp = self.client.upload_events_batch(due_events)
        if not resp.ok:
            for ev in due_events:
                attempt = int(ev["retry_count"]) + 1
                self._handle_event_failure(ev, attempt, resp.status_code, resp.error or "batch_failed", stats)
            return stats

        results_by_id = {}  # type: Dict[str, Dict[str, Any]]
        for item in resp.data.get("results", []):
            if isinstance(item, dict) and item.get("event_id"):
                results_by_id[item["event_id"]] = item

        for ev in due_events:
            eid = ev["event_id"]
            attempt = int(ev["retry_count"]) + 1
            res = results_by_id.get(eid)
            if res is None:
                self._handle_event_failure(ev, attempt, resp.status_code, "missing_batch_result", stats)
                continue
            idem_status = res.get("idempotency_status", "")
            if idem_status in ("created", "duplicate_ignored"):
                self.db.mark_event_synced(eid, server_pothole_id=res.get("pothole_id"))
                self.db.add_sync_log("event", eid, attempt, idem_status, http_status=resp.status_code)
                self.last_sync_at_utc = utc_now_iso()
                stats["events_synced"] += 1
            else:
                self._handle_event_failure(
                    ev,
                    attempt,
                    resp.status_code,
                    res.get("error") or "batch_item_error",
                    stats,
                )
        return stats

    def _handle_event_failure(self, ev, attempt, http_status, error_msg, stats):
        # type: (Dict[str, Any], int, int, str, Dict[str, int]) -> None
        if http_status == 409 or attempt >= self.max_retries:
            status = "failed"
            next_retry = None
            stats["events_failed"] += 1
        else:
            status = "retry_scheduled"
            next_retry = self._next_retry_iso(attempt - 1)
            stats["events_retried"] += 1

        self.db.mark_event_retry(ev["event_id"], status, attempt, next_retry, error_msg)
        self.db.add_sync_log(
            "event",
            ev["event_id"],
            attempt,
            status,
            http_status=http_status or None,
            message=error_msg,
        )

    def _sync_evidence(self):
        # type: () -> Dict[str, int]
        stats = {"evidence_synced": 0, "evidence_retried": 0, "evidence_failed": 0}
        now_iso = utc_now_iso()
        due_evidence = self.db.get_due_evidence(now_iso, limit=self.batch_size)
        for row in due_evidence:
            ev_id = row["evidence_id"]
            event_id = row["event_id"]
            attempt = int(row["retry_count"]) + 1
            self.db.mark_evidence_uploading(ev_id)
            resp = self.client.upload_evidence(row)
            if resp.ok:
                self.db.mark_evidence_completed(ev_id, event_id)
                self.db.add_sync_log(
                    "evidence",
                    ev_id,
                    attempt,
                    "completed",
                    http_status=resp.status_code,
                )
                self.last_sync_at_utc = utc_now_iso()
                stats["evidence_synced"] += 1
            else:
                if resp.status_code == 409 or attempt >= self.max_retries:
                    status = "failed"
                    next_retry = None
                    stats["evidence_failed"] += 1
                else:
                    status = "retry_scheduled"
                    next_retry = self._next_retry_iso(attempt - 1)
                    stats["evidence_retried"] += 1
                err_msg = resp.error or "evidence_upload_failed"
                self.db.mark_evidence_retry(ev_id, status, attempt, next_retry, err_msg)
                self.db.add_sync_log(
                    "evidence",
                    ev_id,
                    attempt,
                    status,
                    http_status=resp.status_code or None,
                    message=err_msg,
                )
        return stats

    def _sync_gps(self):
        # type: () -> Dict[str, int]
        stats = {"gps_synced": 0}
        rows = self.db.get_unsynced_gps_observations(limit=self.gps_batch_size)
        if not rows:
            return stats
        resp = self.client.upload_gps_batch(rows)
        if resp.ok:
            obs_ids = [r["observation_id"] for r in rows]
            self.db.mark_gps_observations_synced(obs_ids)
            self.db.add_sync_log(
                "gps_batch",
                obs_ids[0],
                1,
                "completed",
                http_status=resp.status_code,
                message="count={}".format(len(obs_ids)),
            )
            self.last_sync_at_utc = utc_now_iso()
            stats["gps_synced"] = len(obs_ids)
        else:
            self.db.add_sync_log(
                "gps_batch",
                rows[0]["observation_id"],
                1,
                "retry_scheduled",
                http_status=resp.status_code or None,
                message=resp.error,
            )
        return stats

    def process_once(self):
        # type: () -> Dict[str, int]
        """Run one sync cycle for events, evidence files, and GPS observations."""
        summary = {}  # type: Dict[str, int]
        summary.update(self._sync_events())
        summary.update(self._sync_evidence())
        summary.update(self._sync_gps())
        return summary
