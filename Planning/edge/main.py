#!/usr/bin/env python3
"""RTQI Edge Application entrypoint and long-running orchestrator loop."""

import argparse
import os
import signal
import sys
import time
from typing import Any, Dict, Optional

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from rtqi_edge import monotonic_ns  # noqa: E402
from rtqi_edge.ai_inference import AIInferenceEngine  # noqa: E402
from rtqi_edge.camera_manager import CameraManager  # noqa: E402
from rtqi_edge.config_manager import ConfigManager, EdgeConfig  # noqa: E402
from rtqi_edge.detection_tracker import DetectionTracker  # noqa: E402
from rtqi_edge.detection_validator import DetectionValidator, SeverityEstimator  # noqa: E402
from rtqi_edge.event_manager import EventManager  # noqa: E402
from rtqi_edge.evidence_manager import EvidenceManager  # noqa: E402
from rtqi_edge.frame_processor import FrameProcessor, FrameProcessorConfig  # noqa: E402
from rtqi_edge.gps_manager import GPSFix, GPSManager, MockGPSStream  # noqa: E402
from rtqi_edge.hat_sensors import HATSensorsManager  # noqa: E402
from rtqi_edge.health_monitor import DeviceHealthMonitor  # noqa: E402
from rtqi_edge.local_db import LocalDatabaseManager  # noqa: E402
from rtqi_edge.logging_manager import LoggingManager  # noqa: E402
from rtqi_edge.server_client import ServerCommunicationManager  # noqa: E402
from rtqi_edge.time_sync import TimeSyncManager  # noqa: E402
from rtqi_edge.upload_queue import UploadQueueManager  # noqa: E402


class EdgeApplication(object):
    """Coordinates all 15 edge modules + HAT sensors for reliable long-running operation."""

    def __init__(self, config, mock_mode=False, sync_enabled_override=None):
        # type: (EdgeConfig, bool, Optional[bool]) -> None
        self.config = config
        self.mock_mode = bool(mock_mode)
        self._stop_requested = False

        if self.mock_mode:
            self.config.camera.source_type = "synthetic"
            self.config.inference.backend = "mock"
            if self.config.gps.mode == "uart":
                self.config.gps.mode = "mock"
            if self.config.hat.mode == "hardware":
                self.config.hat.mode = "mock"
        if sync_enabled_override is not None:
            self.config.sync.enabled = bool(sync_enabled_override)

        self.logging_manager = LoggingManager(
            log_dir=self.config.logging.log_dir,
            log_file=self.config.logging.log_file,
            level=self.config.logging.level,
            max_bytes=self.config.logging.max_bytes,
            backup_count=self.config.logging.backup_count,
            json_format=self.config.logging.json_format,
            enable_console=self.config.logging.enable_console,
        )
        self.logger = self.logging_manager.configure("rtqi_edge")

        self.db_manager = LocalDatabaseManager(
            db_path=self.config.storage.db_path,
            init_sql_path=self.config.storage.init_sql_path,
        )
        self.hat_sensors = HATSensorsManager(
            mode=self.config.hat.mode if self.config.hat.enabled else "disabled",
            spi_bus=self.config.hat.spi_bus,
            spi_chip_select=self.config.hat.spi_chip_select,
            i2c_bus=self.config.hat.i2c_bus,
            pps_pin=self.config.hat.pps_pin,
            enable_magnetometer=self.config.hat.enable_magnetometer,
        )

        mock_gps_stream = None
        if self.config.gps.mode == "mock":
            mock_gps_stream = MockGPSStream(
                fixes=[
                    GPSFix(
                        latitude=13.5558,
                        longitude=80.0267,
                        altitude_m=14.5,
                        fix_status="3d_fix",
                        satellites_used=11,
                        hdop=0.9,
                        speed_mps=8.5,
                        heading_deg=90.0,
                        source="gnss_uart",
                    )
                ]
            )

        self.gps_manager = GPSManager(
            mode=self.config.gps.mode if self.config.gps.enabled else "disabled",
            port=self.config.gps.port,
            baudrate=self.config.gps.baudrate,
            read_timeout_sec=self.config.gps.read_timeout_sec,
            buffer_size=self.config.gps.buffer_size,
            mock_stream=mock_gps_stream,
        )
        self.time_sync = TimeSyncManager(
            exact_sync_tolerance_sec=self.config.gps.exact_sync_tolerance_sec,
            max_sync_age_sec=self.config.gps.max_sync_age_sec,
            hat_sensors=self.hat_sensors if self.config.hat.rtc_fallback_enabled else None,
        )
        self.camera = CameraManager(
            camera_id=self.config.camera.camera_id,
            source_type=self.config.camera.source_type,
            device_index=self.config.camera.device_index,
            device_path=self.config.camera.device_path,
            folder_path=self.config.camera.folder_path,
            width=self.config.camera.width,
            height=self.config.camera.height,
            fps=self.config.camera.fps,
            flip_method=self.config.camera.flip_method,
            loop_folder=self.config.camera.loop_folder,
            reconnect_backoff_sec=self.config.camera.reconnect_backoff_sec,
        )
        self.frame_processor = FrameProcessor(
            FrameProcessorConfig(
                camera_matrix_k=self.config.preprocess.camera_matrix_k,
                dist_coeffs=self.config.preprocess.dist_coeffs,
                roi_normalized=self.config.preprocess.roi_normalized,
                target_size=self.config.preprocess.target_size,
                letterbox=self.config.preprocess.letterbox,
                enable_clahe=self.config.preprocess.enable_clahe,
                blur_laplacian_threshold=self.config.preprocess.blur_laplacian_threshold,
            )
        )
        self.inference = AIInferenceEngine(
            backend=self.config.inference.backend,
            model_path=self.config.inference.model_path,
            model_version=self.config.inference.model_version,
            confidence_threshold=self.config.inference.confidence_threshold,
            class_names=self.config.inference.class_names,
        )
        self.tracker = DetectionTracker(
            iou_threshold=self.config.tracker.iou_threshold,
            max_centroid_distance_norm=self.config.tracker.max_centroid_distance_norm,
            max_missed_frames=self.config.tracker.max_missed_frames,
            window_size=max(10, self.config.validator.confirmation_window_frames),
        )
        self.validator = DetectionValidator(
            min_confidence=self.config.validator.min_confidence,
            nms_iou_threshold=self.config.validator.nms_iou_threshold,
            min_consecutive_frames=self.config.validator.min_consecutive_frames,
            confirmation_window_frames=self.config.validator.confirmation_window_frames,
            cooldown_seconds=self.config.validator.cooldown_seconds,
            cooldown_iou_threshold=self.config.validator.cooldown_iou_threshold,
            cooldown_centroid_distance_norm=self.config.validator.cooldown_centroid_distance_norm,
            reject_blurry_frames=self.config.validator.reject_blurry_frames,
            severity_estimator=SeverityEstimator(h_road_plane=self.config.validator.h_road_plane),
        )
        self.evidence_manager = EvidenceManager(
            storage_dir=self.config.evidence.storage_dir,
            jpeg_quality_original=self.config.evidence.jpeg_quality_original,
            jpeg_quality_annotated=self.config.evidence.jpeg_quality_annotated,
            jpeg_quality_thumbnail=self.config.evidence.jpeg_quality_thumbnail,
            thumbnail_size=self.config.evidence.thumbnail_size,
            privacy_blur_enabled=self.config.evidence.privacy_blur_enabled,
            privacy_blur_top_fraction=self.config.evidence.privacy_blur_top_fraction,
            max_storage_mb=self.config.evidence.max_storage_mb,
            high_watermark_pct=self.config.evidence.high_watermark_pct,
        )
        self.event_manager = EventManager(
            device_id=self.config.device_id,
            model_version=self.config.inference.model_version,
            db_manager=self.db_manager,
            evidence_manager=self.evidence_manager,
            time_sync_manager=self.time_sync,
        )
        self.server_client = ServerCommunicationManager(
            base_url=self.config.server.base_url,
            device_id=self.config.device_id,
            device_api_key=self.config.server.device_api_key,
            timeout_sec=self.config.server.timeout_sec,
            verify_tls=self.config.server.verify_tls,
        )
        self.upload_queue = UploadQueueManager(
            db_manager=self.db_manager,
            server_client=self.server_client,
            batch_size=self.config.sync.batch_size,
            gps_batch_size=self.config.sync.gps_batch_size,
            base_backoff_sec=self.config.sync.base_backoff_sec,
            max_backoff_sec=self.config.sync.max_backoff_sec,
            max_retries=self.config.sync.max_retries,
        )
        self.health_monitor = DeviceHealthMonitor(
            device_id=self.config.device_id,
            software_version=self.config.software_version,
            model_version=self.config.inference.model_version,
            storage_path=self.config.evidence.storage_dir,
        )

        self._last_sync_ns = 0
        self._last_heartbeat_ns = 0
        self._last_gps_persist_ns = 0
        self._frames_processed = 0

    def request_stop(self):
        # type: () -> None
        self._stop_requested = True

    def start(self):
        # type: () -> None
        self.db_manager.connect()
        self.db_manager.recover_interrupted_uploads()
        self.hat_sensors.start()
        self.gps_manager.start(background=(self.gps_manager.mode == "uart"))
        self.inference.initialize()
        self.camera.start()
        self.logger.info(
            "RTQI Edge started (device_id=%s, camera=%s, backend=%s, gps=%s)",
            self.config.device_id,
            self.config.camera.source_type,
            self.config.inference.backend,
            self.config.gps.mode,
        )

    def run_step(self, force_sync=False):
        # type: (bool) -> Dict[str, Any]
        now_ns = monotonic_ns()
        if self.gps_manager.mode == "mock":
            fix = self.gps_manager.poll_once()
        else:
            fix = self.gps_manager.get_latest()

        if fix is not None and (now_ns - self._last_gps_persist_ns) >= int(self.config.gps.persist_interval_sec * 1e9):
            row = fix.to_dict()
            row["device_id"] = self.config.device_id
            row["synced"] = 0
            self.db_manager.insert_gps_observation(row)
            self._last_gps_persist_ns = now_ns

        imu_sample = None
        try:
            imu_sample = self.hat_sensors.read_imu()
        except Exception as exc:
            self.logger.warning("HAT IMU read error (continuing without IMU sample): %s", exc)
        imu_z_peak = imu_sample.accel_z_g if imu_sample is not None else None

        frame = self.camera.read_frame()
        created_events = []
        if frame is not None:
            self._frames_processed += 1
            processed = self.frame_processor.process(frame.image_bgr)
            inf_res = self.inference.infer(frame, processed)
            kept_candidates = self.validator.apply_nms(inf_res.candidates)
            tracks = self.tracker.update(
                kept_candidates,
                frame_id=frame.frame_id,
                frame_monotonic_ns=frame.capture_monotonic_ns,
            )
            validated = self.validator.validate_tracks(
                tracks=tracks,
                image_bgr=frame.image_bgr,
                is_blurry=processed.is_blurry,
                imu_accel_z_peak_g=imu_z_peak,
                now_monotonic_ns=frame.capture_monotonic_ns,
            )
            created_events = self.event_manager.record_confirmed_detections(
                frame=frame,
                validated_detections=validated,
                gps_observations=self.gps_manager.get_observations(),
                imu_accel_z_peak_g=imu_z_peak,
            )

        sync_summary = {}  # type: Dict[str, int]
        if self.config.sync.enabled and (
            force_sync or (now_ns - self._last_sync_ns) >= int(self.config.sync.sync_interval_sec * 1e9)
        ):
            sync_summary = self.upload_queue.process_once()
            self.evidence_manager.prune_completed_if_needed(self.db_manager)
            self._last_sync_ns = now_ns

        if self.config.sync.enabled and (
            force_sync or (now_ns - self._last_heartbeat_ns) >= int(self.config.sync.heartbeat_interval_sec * 1e9)
        ):
            latest_gps = self.gps_manager.get_latest()
            q_counts = self.db_manager.get_queue_counts()
            inf_metrics = self.inference.get_metrics()
            hb = self.health_monitor.build_heartbeat_payload(
                camera_status=self.camera.get_status(),
                gps_status=self.gps_manager.get_status(),
                gps_fix_status=latest_gps.fix_status if latest_gps else "unavailable",
                gps_satellites=latest_gps.satellites_used if latest_gps else None,
                gps_hdop=latest_gps.hdop if latest_gps else None,
                inference_fps=inf_metrics["inference_fps"],
                inference_latency_ms=inf_metrics["inference_latency_ms"],
                detection_count_total=q_counts["total_events"],
                upload_queue_size=q_counts["upload_queue_size"],
                last_sync_at_utc=self.upload_queue.last_sync_at_utc,
            )
            self.server_client.send_heartbeat(hb)
            self._last_heartbeat_ns = now_ns

        return {
            "frames_processed": self._frames_processed,
            "created_events": created_events,
            "sync_summary": sync_summary,
        }

    def run(self, once=False, max_frames=None):
        # type: (bool, Optional[int]) -> None
        self.start()
        try:
            if once and max_frames is None:
                self.run_step(force_sync=True)
                return

            while not self._stop_requested:
                self.run_step(force_sync=False)
                if max_frames is not None and self._frames_processed >= int(max_frames):
                    break
                if once:
                    break
                time.sleep(max(0.001, self.config.loop_sleep_sec))
        finally:
            self.stop()

    def stop(self):
        # type: () -> None
        self.camera.stop()
        self.gps_manager.stop()
        self.hat_sensors.stop()
        self.server_client.close()
        self.db_manager.close()
        self.logger.info("RTQI Edge stopped cleanly (frames=%d)", self._frames_processed)
        self.logging_manager.close()


def parse_args(argv=None):
    # type: (Optional[list]) -> argparse.Namespace
    parser = argparse.ArgumentParser(description="RTQI Edge Pothole Detection Application")
    parser.add_argument("--config", default=None, help="Path to YAML configuration file")
    parser.add_argument("--mock", action="store_true", help="Run in software-only mock sensor/camera/AI mode")
    parser.add_argument("--once", action="store_true", help="Execute a single pipeline step and exit")
    parser.add_argument("--max-frames", type=int, default=None, help="Stop after processing N frames")
    parser.add_argument("--no-sync", action="store_true", help="Disable server upload/heartbeat requests")
    parser.add_argument("--log-level", default=None, help="Override logging level (DEBUG, INFO, WARNING, ERROR)")
    return parser.parse_args(argv)


def main(argv=None):
    # type: (Optional[list]) -> int
    args = parse_args(argv)
    cfg = ConfigManager.load(config_path=args.config)
    if args.log_level:
        cfg.logging.level = args.log_level.upper()

    app = EdgeApplication(
        config=cfg,
        mock_mode=args.mock,
        sync_enabled_override=(False if args.no_sync else None),
    )

    def _handle_signal(_signum, _frame):
        # type: (Any, Any) -> None
        app.request_stop()

    signal.signal(signal.SIGINT, _handle_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_signal)

    app.run(once=args.once, max_frames=args.max_frames)
    return 0


if __name__ == "__main__":
    sys.exit(main())
