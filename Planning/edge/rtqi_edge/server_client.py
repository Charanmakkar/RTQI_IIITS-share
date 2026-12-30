"""HTTP/HTTPS client for Central Server REST API (/api/v1/*) matching SPEC.md Section 2.6.1."""

import logging
import os
from typing import Any, Dict, List, Optional
import requests

logger = logging.getLogger("rtqi_edge.server_client")


class ServerResponse(object):
    """Normalized response wrapper for edge-to-server HTTP requests."""

    def __init__(self, ok, status_code, data=None, error=None):
        # type: (bool, int, Optional[Dict[str, Any]], Optional[str]) -> None
        self.ok = bool(ok)
        self.status_code = int(status_code)
        self.data = data or {}
        self.error = error


def build_event_wire_payload(event_row):
    # type: (Dict[str, Any]) -> Dict[str, Any]
    """Convert an edge_detection_events row into the exact SPEC Section 2.6.1 wire object."""
    return {
        "event_id": event_row["event_id"],
        "idempotency_key": event_row["idempotency_key"],
        "device_id": event_row["device_id"],
        "camera_id": event_row["camera_id"],
        "frame_id": int(event_row["frame_id"]),
        "track_id": int(event_row["track_id"]),
        "detection_class": event_row["detection_class"],
        "confidence": float(event_row["confidence"]),
        "bbox_x1": float(event_row["bbox_x1"]),
        "bbox_y1": float(event_row["bbox_y1"]),
        "bbox_x2": float(event_row["bbox_x2"]),
        "bbox_y2": float(event_row["bbox_y2"]),
        "frame_width": int(event_row["frame_width"]),
        "frame_height": int(event_row["frame_height"]),
        "captured_at_utc": event_row["captured_at_utc"],
        "capture_monotonic_ns": event_row.get("capture_monotonic_ns"),
        "model_version": event_row["model_version"],
        "detection_status": event_row["detection_status"],
        "estimated_visual_severity": event_row["estimated_visual_severity"],
        "severity_score": event_row.get("severity_score"),
        "severity_basis": event_row.get("severity_basis"),
        "latitude": event_row.get("latitude"),
        "longitude": event_row.get("longitude"),
        "altitude_m": event_row.get("altitude_m"),
        "gps_fix_status": event_row["gps_fix_status"],
        "hdop": event_row.get("hdop"),
        "satellites_used": event_row.get("satellites_used"),
        "speed_mps": event_row.get("speed_mps"),
        "heading_deg": event_row.get("heading_deg"),
        "gps_timestamp_utc": event_row.get("gps_timestamp_utc"),
        "location_accuracy_m": event_row.get("location_accuracy_m"),
        "location_assignment_method": event_row["location_assignment_method"],
        "imu_accel_z_peak_g": event_row.get("imu_accel_z_peak_g"),
    }


def build_gps_wire_item(obs_row):
    # type: (Dict[str, Any]) -> Dict[str, Any]
    """Convert an edge_gps_observations row into the exact SPEC Section 2.6.1 GPS batch item."""
    return {
        "idempotency_key": obs_row["observation_id"],
        "device_id": obs_row["device_id"],
        "observed_at_utc": obs_row["observed_at_utc"],
        "latitude": obs_row.get("latitude"),
        "longitude": obs_row.get("longitude"),
        "altitude_m": obs_row.get("altitude_m"),
        "fix_status": obs_row["fix_status"],
        "satellites_used": obs_row.get("satellites_used"),
        "hdop": obs_row.get("hdop"),
        "speed_mps": obs_row.get("speed_mps"),
        "heading_deg": obs_row.get("heading_deg"),
        "source": obs_row["source"],
    }


class ServerCommunicationManager(object):
    """REST client using Device API headers (X-Device-ID, X-Device-Key)."""

    def __init__(
        self,
        base_url,
        device_id,
        device_api_key,
        timeout_sec=10.0,
        verify_tls=True,
        session=None,
    ):
        # type: (str, str, str, float, bool, Optional[Any]) -> None
        self.base_url = str(base_url).rstrip("/")
        self.device_id = device_id
        self.device_api_key = device_api_key
        self.timeout_sec = float(timeout_sec)
        self.verify_tls = bool(verify_tls)
        self.session = session or requests.Session()
        self.session.headers.update(
            {
                "X-Device-ID": self.device_id,
                "X-Device-Key": self.device_api_key,
            }
        )

    def _request_json(self, method, path, json_body=None):
        # type: (str, str, Optional[Dict[str, Any]]) -> ServerResponse
        url = "{}{}".format(self.base_url, path)
        try:
            resp = self.session.request(
                method=method,
                url=url,
                json=json_body,
                timeout=self.timeout_sec,
                verify=self.verify_tls,
            )
        except requests.RequestException as exc:
            return ServerResponse(ok=False, status_code=0, error=str(exc))

        parsed = {}
        try:
            parsed = resp.json() if resp.content else {}
        except ValueError:
            parsed = {"raw_text": resp.text}

        if resp.status_code in (200, 201):
            return ServerResponse(ok=True, status_code=resp.status_code, data=parsed)

        err_msg = parsed.get("detail") if isinstance(parsed, dict) else None
        if not err_msg:
            err_msg = "HTTP {}: {}".format(resp.status_code, resp.text[:300])
        if resp.status_code == 409:
            logger.warning("Server conflict (409) on %s: %s", path, err_msg)
        return ServerResponse(ok=False, status_code=resp.status_code, data=parsed, error=str(err_msg))

    def send_heartbeat(self, heartbeat_payload):
        # type: (Dict[str, Any]) -> ServerResponse
        return self._request_json("POST", "/devices/heartbeat", json_body=heartbeat_payload)

    def upload_event(self, event_row):
        # type: (Dict[str, Any]) -> ServerResponse
        wire = build_event_wire_payload(event_row)
        return self._request_json("POST", "/detection-events", json_body=wire)

    def upload_events_batch(self, event_rows):
        # type: (List[Dict[str, Any]]) -> ServerResponse
        items = [build_event_wire_payload(row) for row in event_rows]
        return self._request_json("POST", "/detection-events/batch", json_body={"items": items})

    def upload_evidence(self, evidence_row):
        # type: (Dict[str, Any]) -> ServerResponse
        file_path = evidence_row["file_path"]
        if not os.path.exists(file_path):
            return ServerResponse(
                ok=False,
                status_code=0,
                error="Local evidence file missing: {}".format(file_path),
            )
        event_id = evidence_row["event_id"]
        url = "{}/detection-events/{}/evidence".format(self.base_url, event_id)
        data = {
            "evidence_id": evidence_row["evidence_id"],
            "variant": evidence_row["variant"],
            "sha256_checksum": evidence_row["sha256_checksum"],
            "metadata_json": evidence_row["metadata_json"],
        }
        try:
            with open(file_path, "rb") as handle:
                files = {
                    "file": (
                        evidence_row["file_name"],
                        handle,
                        evidence_row.get("mime_type", "image/jpeg"),
                    )
                }
                resp = self.session.post(
                    url,
                    data=data,
                    files=files,
                    timeout=self.timeout_sec,
                    verify=self.verify_tls,
                )
        except requests.RequestException as exc:
            return ServerResponse(ok=False, status_code=0, error=str(exc))

        parsed = {}
        try:
            parsed = resp.json() if resp.content else {}
        except ValueError:
            parsed = {"raw_text": resp.text}

        if resp.status_code in (200, 201):
            return ServerResponse(ok=True, status_code=resp.status_code, data=parsed)

        err_msg = parsed.get("detail") if isinstance(parsed, dict) else None
        if not err_msg:
            err_msg = "HTTP {}: {}".format(resp.status_code, resp.text[:300])
        if resp.status_code == 409:
            logger.warning(
                "Evidence conflict (409) for event=%s evidence=%s: %s",
                event_id,
                evidence_row["evidence_id"],
                err_msg,
            )
        return ServerResponse(ok=False, status_code=resp.status_code, data=parsed, error=str(err_msg))

    def upload_gps_batch(self, gps_rows):
        # type: (List[Dict[str, Any]]) -> ServerResponse
        items = [build_gps_wire_item(row) for row in gps_rows]
        return self._request_json("POST", "/gps-observations", json_body={"items": items})

    def close(self):
        # type: () -> None
        try:
            self.session.close()
        except Exception:
            pass
