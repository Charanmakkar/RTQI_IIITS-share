"""Event Manager: coordinates validated detections, GPS/IMU context, evidence capture, and SQLite persistence."""

import logging
from typing import Any, Dict, List, Optional

from rtqi_edge import new_uuid, utc_now_iso
from rtqi_edge.camera_manager import CameraFrame
from rtqi_edge.detection_validator import ValidatedDetection
from rtqi_edge.evidence_manager import EvidenceManager
from rtqi_edge.gps_manager import GPSFix
from rtqi_edge.local_db import LocalDatabaseManager
from rtqi_edge.time_sync import TimeSyncManager

logger = logging.getLogger("rtqi_edge.event_manager")


class EventManager(object):
    """Persists confirmed detections with aligned GPS, IMU, and evidence into SQLite."""

    def __init__(
        self,
        device_id,
        model_version,
        db_manager,
        evidence_manager,
        time_sync_manager,
    ):
        # type: (str, str, LocalDatabaseManager, EvidenceManager, TimeSyncManager) -> None
        self.device_id = device_id
        self.model_version = model_version
        self.db_manager = db_manager
        self.evidence_manager = evidence_manager
        self.time_sync_manager = time_sync_manager
        self.total_events_created = 0

    def record_confirmed_detections(
        self,
        frame,
        validated_detections,
        gps_observations,
        imu_accel_z_peak_g=None,
    ):
        # type: (CameraFrame, List[ValidatedDetection], List[GPSFix], Optional[float]) -> List[str]
        """Create atomic edge_detection_events + edge_evidence_files for confirmed detections."""
        created_event_ids = []  # type: List[str]

        for det in validated_detections:
            if det.detection_status != "confirmed":
                continue

            event_id = new_uuid()
            idempotency_key = new_uuid()
            now_iso = utc_now_iso()

            location = self.time_sync_manager.assign_location(
                target_monotonic_ns=frame.capture_monotonic_ns,
                observations=gps_observations,
            )

            label_text = "{} {:.2f} [{}]".format(
                det.class_name,
                det.confidence,
                det.severity.estimated_visual_severity,
            )
            metadata = {
                "device_id": self.device_id,
                "camera_id": frame.camera_id,
                "frame_id": frame.frame_id,
                "track_id": det.track_id,
                "detection_class": det.class_name,
                "confidence": round(det.confidence, 4),
                "bbox_norm": [
                    round(det.bbox_x1, 6),
                    round(det.bbox_y1, 6),
                    round(det.bbox_x2, 6),
                    round(det.bbox_y2, 6),
                ],
                "captured_at_utc": frame.captured_at_utc,
                "model_version": self.model_version,
                "estimated_visual_severity": det.severity.estimated_visual_severity,
                "severity_score": det.severity.severity_score,
                "severity_basis": det.severity.severity_basis,
                "latitude": location.latitude,
                "longitude": location.longitude,
                "gps_fix_status": location.gps_fix_status,
                "location_assignment_method": location.location_assignment_method,
                "imu_accel_z_peak_g": imu_accel_z_peak_g,
            }

            artifacts = self.evidence_manager.capture_evidence_bundle(
                event_id=event_id,
                image_bgr=frame.image_bgr,
                bbox_norm=(det.bbox_x1, det.bbox_y1, det.bbox_x2, det.bbox_y2),
                label_text=label_text,
                metadata=metadata,
            )

            event_row = {
                "event_id": event_id,
                "idempotency_key": idempotency_key,
                "device_id": self.device_id,
                "camera_id": frame.camera_id,
                "frame_id": frame.frame_id,
                "track_id": det.track_id,
                "detection_class": det.class_name,
                "confidence": round(det.confidence, 6),
                "bbox_x1": round(det.bbox_x1, 6),
                "bbox_y1": round(det.bbox_y1, 6),
                "bbox_x2": round(det.bbox_x2, 6),
                "bbox_y2": round(det.bbox_y2, 6),
                "frame_width": det.frame_width,
                "frame_height": det.frame_height,
                "captured_at_utc": frame.captured_at_utc,
                "capture_monotonic_ns": frame.capture_monotonic_ns,
                "model_version": self.model_version,
                "detection_status": det.detection_status,
                "estimated_visual_severity": det.severity.estimated_visual_severity,
                "severity_score": det.severity.severity_score,
                "severity_basis": det.severity.severity_basis,
                "latitude": location.latitude,
                "longitude": location.longitude,
                "altitude_m": location.altitude_m,
                "gps_fix_status": location.gps_fix_status,
                "hdop": location.hdop,
                "satellites_used": location.satellites_used,
                "speed_mps": location.speed_mps,
                "heading_deg": location.heading_deg,
                "gps_timestamp_utc": location.gps_timestamp_utc,
                "location_accuracy_m": location.location_accuracy_m,
                "location_assignment_method": location.location_assignment_method,
                "imu_accel_z_peak_g": imu_accel_z_peak_g,
                "sync_status": "pending",
                "server_pothole_id": None,
                "retry_count": 0,
                "next_retry_at_utc": None,
                "last_error": None,
                "created_at_utc": now_iso,
                "synced_at_utc": None,
            }

            evidence_rows = [a.to_db_row() for a in artifacts]
            self.db_manager.insert_event_with_evidence(event_row, evidence_rows)
            self.total_events_created += 1
            created_event_ids.append(event_id)
            logger.info(
                "Persisted detection event %s (track=%d conf=%.2f gps=%s/%s)",
                event_id,
                det.track_id,
                det.confidence,
                location.gps_fix_status,
                location.location_assignment_method,
            )

        return created_event_ids
