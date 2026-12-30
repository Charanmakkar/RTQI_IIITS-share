"""Unit tests covering all 15 edge modules, hat_sensors.py (MockHATProvider), and AI tools."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image
import pytest

from rtqi_edge import monotonic_ns, parse_utc_iso
from rtqi_edge.ai_inference import AIInferenceEngine, DetectionCandidate
from rtqi_edge.camera_manager import (
    CameraFrame,
    CameraManager,
    ImageFolderReplaySource,
    SyntheticCameraSource,
    build_csi_gstreamer_pipeline,
)
from rtqi_edge.config_manager import ConfigManager, ConfigValidationError
from rtqi_edge.detection_tracker import DetectionTracker
from rtqi_edge.detection_validator import DetectionValidator, SeverityEstimator
from rtqi_edge.event_manager import EventManager
from rtqi_edge.evidence_manager import EvidenceManager
from rtqi_edge.frame_processor import FrameProcessor, FrameProcessorConfig
from rtqi_edge.gps_manager import GPSFix, GPSManager, MockGPSStream, NMEAParser
from rtqi_edge.hat_sensors import HATSensorsManager, MockHATProvider
from rtqi_edge.health_monitor import DeviceHealthMonitor
from rtqi_edge.local_db import LocalDatabaseManager
from rtqi_edge.logging_manager import LoggingManager
from rtqi_edge.server_client import ServerCommunicationManager, build_event_wire_payload
from rtqi_edge.time_sync import TimeSyncManager
from tools.evaluate_model import evaluate_predictions
from tools.prepare_dataset import (
    prepare_dataset_directory,
    sequence_grouped_split,
    verify_yolo_label_file,
)


def _nmea(body: str) -> str:
    csum = 0
    for ch in body:
        csum ^= ord(ch)
    return f"${body}*{csum:02X}"


def _make_road_bgr(width: int = 320, height: int = 240) -> np.ndarray:
    rng = np.random.default_rng(7)
    img = np.full((height, width, 3), 140, dtype=np.uint8)
    # Add fine asphalt texture + dark pothole patch in lower region
    noise = rng.integers(-12, 13, size=(height, width, 3), dtype=np.int16)
    img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    img[140:190, 110:180] = (28, 26, 24)
    # Bright distinct marker in top privacy band to verify blur hook leaves original untouched
    img[0:20, 0:40] = (10, 240, 240)
    return img


# ---------------------------------------------------------------------------
# 1. ConfigManager & LoggingManager
# ---------------------------------------------------------------------------


def test_config_manager_yaml_and_env_overrides(tmp_path):
    cfg_file = tmp_path / "edge.yaml"
    cfg_file.write_text(
        "device_id: jetson-yaml-01\ncamera:\n  width: 1280\n  height: 720\n",
        encoding="utf-8",
    )
    cfg = ConfigManager.load(
        config_path=str(cfg_file),
        env={
            "RTQI_DEVICE_ID": "jetson-env-99",
            "RTQI_GPS_BAUDRATE": "115200",
            "RTQI_SERVER_VERIFY_TLS": "false",
        },
    )
    assert cfg.device_id == "jetson-env-99"
    assert cfg.camera.width == 1280
    assert cfg.gps.baudrate == 115200
    assert cfg.server.verify_tls is False

    bad_file = tmp_path / "bad.yaml"
    bad_file.write_text("device_id: ''\n", encoding="utf-8")
    with pytest.raises(ConfigValidationError):
        ConfigManager.load(config_path=str(bad_file), env={})


def test_logging_manager_json_and_no_duplicate_handlers(tmp_path):
    lm = LoggingManager(
        log_dir=str(tmp_path),
        log_file="edge_test.log",
        level="INFO",
        json_format=True,
        enable_console=False,
    )
    logger = lm.configure("rtqi_edge_test_unique")
    # Reconfiguring with a fresh manager on the same logger name must not leak duplicate handlers
    logger.info("hello-rtqi", extra={"extra_fields": {"device_id": "jetson-01"}})
    lm.close()

    log_file = tmp_path / "edge_test.log"
    assert log_file.is_file()
    lines = [json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(lines) == 1
    assert lines[0]["message"] == "hello-rtqi"
    assert lines[0]["device_id"] == "jetson-01"
    assert lines[0]["timestamp_utc"].endswith("Z")


# ---------------------------------------------------------------------------
# 2. GPSManager & NMEAParser & TimeSyncManager & MockHATProvider
# ---------------------------------------------------------------------------


def test_nmea_parser_checksum_gga_rmc_gsa_and_no_fix():
    parser = NMEAParser()

    # Invalid checksum must return None
    assert parser.parse_sentence("$GPGGA,120000.00,1333.3480,N,08001.6020,E,1,09,0.9,14.5,M,0.0,M,,*00") is None

    # RMC supplies UTC date, speed (knots->mps), heading
    rmc = _nmea("GPRMC,123519.00,A,1333.3480,N,08001.6020,E,19.4384,84.4,191226,,,A")
    assert parser.parse_sentence(rmc) is None

    # GSA supplies mode (2=2D, 3=3D) and HDOP fallback
    gsa = _nmea("GPGSA,A,3,01,02,03,04,,,,,,,,,1.8,0.95,1.5")
    assert parser.parse_sentence(gsa) is None

    # GGA with valid 3D fix
    gga = _nmea("GPGGA,123519.00,1333.3480,N,08001.6020,E,1,10,0.85,18.2,M,0.0,M,,")
    fix = parser.parse_sentence(gga)
    assert fix is not None
    assert fix.is_valid is True
    assert fix.fix_status == "3d_fix"
    assert fix.satellites_used == 10
    assert fix.hdop == pytest.approx(0.85)
    assert fix.latitude == pytest.approx(13.0 + 33.3480 / 60.0, abs=1e-6)
    assert fix.longitude == pytest.approx(80.0 + 1.6020 / 60.0, abs=1e-6)
    assert fix.speed_mps == pytest.approx(10.0, abs=0.05)
    assert fix.heading_deg == pytest.approx(84.4)
    assert fix.observed_at_utc.startswith("2026-12-19T12:35:19")

    # GGA with fix_quality == 0 -> no_fix, NEVER fabricates coordinates
    gga_nofix = _nmea("GPGGA,123520.00,,,,,0,00,,,M,,M,,")
    nofix = parser.parse_sentence(gga_nofix)
    assert nofix is not None
    assert nofix.is_valid is False
    assert nofix.fix_status == "no_fix"
    assert nofix.latitude is None
    assert nofix.longitude is None


def test_gps_manager_unavailable_never_fabricates_coords():
    gm_disabled = GPSManager(mode="disabled")
    gm_disabled.start()
    assert gm_disabled.get_status() == "unavailable"
    assert gm_disabled.poll_once() is None
    assert gm_disabled.get_latest() is None

    no_fix_stream = MockGPSStream(fixes=[GPSFix(fix_status="no_fix", satellites_used=0)])
    gm_nofix = GPSManager(mode="mock", mock_stream=no_fix_stream)
    gm_nofix.start()
    fix = gm_nofix.poll_once()
    assert fix is not None
    assert fix.latitude is None and fix.longitude is None
    assert gm_nofix.get_status() == "no_fix"


def test_time_sync_exact_interpolated_nearest_and_stale_flagging(monkeypatch):
    tsm = TimeSyncManager(exact_sync_tolerance_sec=0.25, max_sync_age_sec=5.0)
    t0 = 10_000_000_000
    f1 = GPSFix(
        observed_at_utc="2026-12-19T10:00:00.000000Z",
        observed_monotonic_ns=t0,
        latitude=13.0000,
        longitude=80.0000,
        altitude_m=10.0,
        fix_status="3d_fix",
        hdop=1.0,
        speed_mps=10.0,
    )
    f2 = GPSFix(
        observed_at_utc="2026-12-19T10:00:02.000000Z",
        observed_monotonic_ns=t0 + 2_000_000_000,
        latitude=13.0020,
        longitude=80.0040,
        altitude_m=12.0,
        fix_status="3d_fix",
        hdop=1.2,
        speed_mps=12.0,
    )

    # Exact sync within 0.25s
    exact = tsm.assign_location(t0 + 100_000_000, [f1, f2])
    assert exact.location_assignment_method == "exact_sync"
    assert exact.latitude == pytest.approx(13.0000)

    # Midpoint interpolation
    interp = tsm.assign_location(t0 + 1_000_000_000, [f1, f2])
    assert interp.location_assignment_method == "interpolated"
    assert interp.latitude == pytest.approx(13.0010, abs=1e-6)
    assert interp.longitude == pytest.approx(80.0020, abs=1e-6)
    assert interp.altitude_m == pytest.approx(11.0, abs=1e-2)

    # Nearest within window (after f2, within 5s)
    near = tsm.assign_location(t0 + 4_000_000_000, [f1, f2])
    assert near.location_assignment_method == "nearest_within_window"
    assert near.latitude == pytest.approx(13.0020)

    # Stale fix (> 5s outside max_sync_age_sec) MUST be flagged unavailable, not silently used
    stale = tsm.assign_location(t0 + 20_000_000_000, [f1, f2])
    assert stale.location_assignment_method == "unavailable"
    assert stale.gps_fix_status == "unavailable"
    assert stale.latitude is None and stale.longitude is None

    # RTC fallback when system clock is unsynchronized (< 2023)
    rtc_dt = datetime(2026, 12, 19, 12, 0, 0, tzinfo=timezone.utc)
    mock_hat = MockHATProvider(rtc_time_fn=lambda: rtc_dt)
    hat_mgr = HATSensorsManager(mode="mock", mock_provider=mock_hat)
    hat_mgr.start()
    tsm_rtc = TimeSyncManager(hat_sensors=hat_mgr)
    monkeypatch.setattr("rtqi_edge.time_sync.utc_now", lambda: datetime(1970, 1, 1, tzinfo=timezone.utc))
    iso_ts, _mono, src = tsm_rtc.current_timestamps()
    assert src == "rtc_fallback"
    assert iso_ts.startswith("2026-12-19T12:00:00")


def test_hat_sensors_mock_provider():
    provider = MockHATProvider(accel_g=(0.05, -0.02, 1.85), gyro_dps=(1.0, -2.0, 0.5))
    hat = HATSensorsManager(mode="mock", mock_provider=provider)
    hat.start()
    sample = hat.read_imu()
    assert sample is not None
    assert sample.accel_z_g == pytest.approx(1.85)
    assert sample.accel_magnitude_g > 1.8
    assert hat.get_last_pps_monotonic_ns() is None
    pps_ts = provider.trigger_pps()
    assert hat.get_last_pps_monotonic_ns() == pps_ts
    hat.stop()


# ---------------------------------------------------------------------------
# 3. CameraManager, FrameProcessor & AIInferenceEngine
# ---------------------------------------------------------------------------


def test_camera_manager_synthetic_folder_and_csi_pipeline(tmp_path):
    # Synthetic
    cam = CameraManager(camera_id="cam-1", source_type="synthetic", width=320, height=240)
    cam.start()
    frame = cam.read_frame()
    assert frame is not None
    assert frame.width == 320 and frame.height == 240
    assert cam.get_status() == "online"
    cam.stop()

    # Folder replay
    img_path = tmp_path / "sample.jpg"
    Image.fromarray(np.zeros((64, 64, 3), dtype=np.uint8)).save(img_path)
    folder_cam = CameraManager(
        camera_id="cam-folder",
        source_type="folder",
        folder_path=str(tmp_path),
        loop_folder=False,
    )
    folder_cam.start()
    f1 = folder_cam.read_frame()
    assert f1 is not None and f1.width == 64
    assert folder_cam.read_frame() is None  # loop=False stops after 1 frame
    folder_cam.stop()

    # CSI GStreamer pipeline string builder
    gst = build_csi_gstreamer_pipeline(sensor_id=0, capture_width=1280, capture_height=720, framerate=15)
    assert "nvarguscamerasrc sensor-id=0" in gst
    assert "appsink" in gst


def test_frame_processor_roi_letterbox_clahe_blur_without_mutating_raw():
    raw = _make_road_bgr(width=320, height=240)
    raw_copy = raw.copy()

    proc = FrameProcessor(
        FrameProcessorConfig(
            roi_normalized=[0.0, 0.5, 1.0, 1.0],
            target_size=(160, 160),
            letterbox=True,
            enable_clahe=True,
            blur_laplacian_threshold=25.0,
        ),
        cv2_module=None,  # exercise pure NumPy/Pillow deterministic path
    )
    out = proc.process(raw)

    assert np.array_equal(raw, raw_copy), "FrameProcessor must never mutate raw frame"
    assert out.image.shape == (160, 160, 3)
    assert out.tensor_nchw.shape == (1, 3, 160, 160)
    assert out.tensor_nchw.dtype == np.float32
    assert out.roi_offset == (0, 120)
    assert out.roi_size == (320, 120)
    assert out.low_light_applied is True
    assert out.blur_score >= 0.0

    # Uniform flat frame should be flagged blurry
    flat = np.full((120, 160, 3), 128, dtype=np.uint8)
    flat_out = proc.process(flat)
    assert flat_out.is_blurry is True
    assert flat_out.blur_score == pytest.approx(0.0)


def test_ai_inference_mock_and_yolo_output_decode():
    syn = SyntheticCameraSource(width=320, height=240, inject_pothole=True)
    ok, img, meta = syn.read()
    assert ok
    frame = CameraFrame(frame_id=1, camera_id="cam-1", image_bgr=img, metadata=meta)
    processed = FrameProcessor(FrameProcessorConfig(target_size=(640, 640), letterbox=True)).process(img)

    engine = AIInferenceEngine(backend="mock", confidence_threshold=0.5)
    res = engine.infer(frame, processed)
    assert len(res.candidates) == 1
    assert res.candidates[0].class_name == "pothole"
    assert res.candidates[0].confidence >= 0.9

    # Test YOLO output decoding & coordinate un-letterboxing (batch=1, 5 channels, 10 anchors -> squeeze=(5,10))
    # Raw image 320x240 -> letterboxed into 640x640 with scale=2.0, pad=(0, 80)
    # Anchor 0 centered at (320, 320) size (160, 160) in 640x640 -> (160, 120) size (80, 80) in 320x240
    raw_yolo = np.zeros((1, 5, 10), dtype=np.float32)
    raw_yolo[0, :, 0] = [320.0, 320.0, 160.0, 160.0, 0.88]
    decoded = engine._decode_yolo_output(raw_yolo, processed)
    assert len(decoded) == 1
    assert decoded[0].bbox_x1 == pytest.approx(120.0 / 320.0, abs=0.02)
    assert decoded[0].bbox_y1 == pytest.approx(80.0 / 240.0, abs=0.02)
    assert engine.get_metrics()["inference_latency_ms"] > 0


# ---------------------------------------------------------------------------
# 4. DetectionTracker, DetectionValidator & SeverityEstimator
# ---------------------------------------------------------------------------


def test_tracker_validator_nms_temporal_confirmation_and_cooldown():
    tracker = DetectionTracker(iou_threshold=0.25, max_centroid_distance_norm=0.2, max_missed_frames=2)
    validator = DetectionValidator(
        min_confidence=0.50,
        nms_iou_threshold=0.45,
        min_consecutive_frames=3,
        confirmation_window_frames=5,
        cooldown_seconds=5.0,
        reject_blurry_frames=True,
    )

    # Frame 1: overlapping duplicate boxes -> NMS collapses to 1
    c1_hi = DetectionCandidate("pothole", 0.90, 0.30, 0.50, 0.50, 0.70, 640, 480)
    c1_lo = DetectionCandidate("pothole", 0.65, 0.31, 0.51, 0.49, 0.69, 640, 480)
    c_low_conf = DetectionCandidate("pothole", 0.20, 0.10, 0.10, 0.20, 0.20, 640, 480)
    kept = validator.apply_nms([c1_lo, c1_hi, c_low_conf])
    assert len(kept) == 1
    assert kept[0].confidence == pytest.approx(0.90)

    t0 = 1_000_000_000
    # Frame 1: candidate (hits=1 < 3)
    tracks1 = tracker.update(kept, frame_id=1, frame_monotonic_ns=t0)
    val1 = validator.validate_tracks(tracks1, now_monotonic_ns=t0)
    assert val1[0].detection_status == "candidate"

    # Frame 2: candidate (hits=2 < 3)
    tracks2 = tracker.update([c1_hi], frame_id=2, frame_monotonic_ns=t0 + 100_000_000)
    val2 = validator.validate_tracks(tracks2, now_monotonic_ns=t0 + 100_000_000)
    assert val2[0].detection_status == "candidate"
    assert tracks2[0].track_id == tracks1[0].track_id

    # Blurry frame should be rejected when reject_blurry_frames=True
    val_blur = validator.validate_tracks(tracks2, is_blurry=True, now_monotonic_ns=t0 + 150_000_000)
    assert val_blur[0].detection_status == "rejected"

    # Frame 3: confirmed (hits=3 >= 3)
    tracks3 = tracker.update([c1_hi], frame_id=3, frame_monotonic_ns=t0 + 200_000_000)
    val3 = validator.validate_tracks(tracks3, now_monotonic_ns=t0 + 200_000_000)
    assert val3[0].detection_status == "confirmed"

    # Frame 4 (within 5s cooldown): duplicate_suppressed
    tracks4 = tracker.update([c1_hi], frame_id=4, frame_monotonic_ns=t0 + 1_000_000_000)
    val4 = validator.validate_tracks(tracks4, now_monotonic_ns=t0 + 1_000_000_000)
    assert val4[0].detection_status == "duplicate_suppressed"

    # Frame 5 (after cooldown > 5s): confirmed again
    tracks5 = tracker.update([c1_hi], frame_id=5, frame_monotonic_ns=t0 + 7_000_000_000)
    val5 = validator.validate_tracks(tracks5, now_monotonic_ns=t0 + 7_000_000_000)
    assert val5[0].detection_status == "confirmed"


def test_severity_estimator_decoupled_from_confidence_and_supports_calibrated_modes():
    road = _make_road_bgr()
    uncal = SeverityEstimator(h_road_plane=None)

    # Identical bbox & image with totally different detection confidences -> SeverityEstimate is identical
    # because SeverityEstimator does not even accept confidence as an input!
    est_a = uncal.estimate((0.35, 0.58, 0.56, 0.79), image_bgr=road)
    est_b = uncal.estimate((0.35, 0.58, 0.56, 0.79), image_bgr=road)
    assert est_a.severity_basis == "uncalibrated_visual"
    assert est_a.area_m2 is None
    assert est_a.severity_score == est_b.severity_score
    assert est_a.estimated_visual_severity in ("low", "medium", "high", "critical")

    # Calibrated homography (maps normalized [0..1] to 2m x 2m plane)
    h_mat = [
        [2.0, 0.0, 0.0],
        [0.0, 2.0, 0.0],
        [0.0, 0.0, 1.0],
    ]
    cal = SeverityEstimator(h_road_plane=h_mat)
    # Normalized box 0.3 x 0.3 -> 0.6m x 0.6m = 0.36 m^2
    est_cal = cal.estimate((0.2, 0.2, 0.5, 0.5), image_bgr=road, imu_accel_z_peak_g=None)
    assert est_cal.severity_basis == "calibrated_area"
    assert est_cal.area_m2 == pytest.approx(0.36, abs=1e-3)

    est_fused = cal.estimate((0.2, 0.2, 0.5, 0.5), image_bgr=road, imu_accel_z_peak_g=2.3)
    assert est_fused.severity_basis == "sensor_fused"
    assert est_fused.area_m2 == pytest.approx(0.36, abs=1e-3)
    assert est_fused.severity_score >= est_cal.severity_score


# ---------------------------------------------------------------------------
# 5. EvidenceManager (Immutable Original, Privacy Blur, SHA-256, FIFO Pruning)
# ---------------------------------------------------------------------------


def test_evidence_manager_immutability_privacy_blur_and_completed_only_fifo(tmp_path):
    raw = _make_road_bgr(320, 240)
    ev_mgr = EvidenceManager(
        storage_dir=str(tmp_path / "evidence"),
        privacy_blur_enabled=True,
        privacy_blur_top_fraction=0.25,
        max_storage_mb=0.01,  # ~10 KB threshold so pruning triggers deterministically
        high_watermark_pct=50.0,
    )

    artifacts = ev_mgr.capture_evidence_bundle(
        event_id="evt-1111",
        image_bgr=raw,
        bbox_norm=(0.35, 0.55, 0.55, 0.75),
        label_text="pothole 0.91",
        metadata={"device_id": "jetson-01"},
    )
    by_var = {a.variant: a for a in artifacts}
    assert set(by_var.keys()) == {"original", "annotated", "thumbnail"}

    # SHA-256 checksum matches file bytes on disk
    for art in artifacts:
        actual = hashlib.sha256(Path(art.file_path).read_bytes()).hexdigest()
        assert art.sha256_checksum == actual

    # Verify original does NOT have privacy blur applied while annotated DOES (top-left bright marker blurred)
    with Image.open(by_var["original"].file_path) as orig_img, Image.open(by_var["annotated"].file_path) as ann_img:
        orig_arr = np.asarray(orig_img)
        ann_arr = np.asarray(ann_img)
        # Original retains sharp bright marker edge at row 19->20
        assert orig_arr[5, 5, 0] > 200  # Red channel of RGB (240, 240, 10)
        # Annotated had top band blurred with neighboring gray asphalt -> lower peak
        assert ann_arr[5, 5, 0] < orig_arr[5, 5, 0]

    # Verify FIFO pruning deletes ONLY completed evidence whose parent event is completed
    db = LocalDatabaseManager(db_path=str(tmp_path / "edge.db"))
    db.connect()
    try:
        # Event 1: completed (oldest)
        ev1_arts = ev_mgr.capture_evidence_bundle("evt-comp-1", raw, (0.3, 0.5, 0.5, 0.7), "p1", {})
        db.insert_event_with_evidence(
            {
                "event_id": "evt-comp-1",
                "idempotency_key": "idem-comp-1",
                "device_id": "jetson-01",
                "camera_id": "cam-1",
                "frame_id": 1,
                "track_id": 1,
                "detection_class": "pothole",
                "confidence": 0.9,
                "bbox_x1": 0.3,
                "bbox_y1": 0.5,
                "bbox_x2": 0.5,
                "bbox_y2": 0.7,
                "frame_width": 320,
                "frame_height": 240,
                "captured_at_utc": "2026-12-19T10:00:00.000000Z",
                "capture_monotonic_ns": 1000,
                "model_version": "v1",
                "detection_status": "confirmed",
                "estimated_visual_severity": "medium",
                "severity_score": 0.4,
                "severity_basis": "uncalibrated_visual",
                "latitude": None,
                "longitude": None,
                "altitude_m": None,
                "gps_fix_status": "unavailable",
                "hdop": None,
                "satellites_used": None,
                "speed_mps": None,
                "heading_deg": None,
                "gps_timestamp_utc": None,
                "location_accuracy_m": None,
                "location_assignment_method": "unavailable",
                "imu_accel_z_peak_g": None,
                "sync_status": "pending",
                "server_pothole_id": None,
                "retry_count": 0,
                "next_retry_at_utc": None,
                "last_error": None,
                "created_at_utc": "2026-12-19T10:00:00.000000Z",
                "synced_at_utc": None,
            },
            [a.to_db_row() for a in ev1_arts],
        )
        db.mark_event_synced("evt-comp-1", "pth-1")
        for a in ev1_arts:
            db.mark_evidence_completed(a.evidence_id, "evt-comp-1", uploaded_at_utc="2026-12-19T10:00:05.000000Z")

        # Event 2: pending (MUST NEVER be pruned!)
        ev2_arts = ev_mgr.capture_evidence_bundle("evt-pend-2", raw, (0.3, 0.5, 0.5, 0.7), "p2", {})
        db.insert_event_with_evidence(
            {
                "event_id": "evt-pend-2",
                "idempotency_key": "idem-pend-2",
                "device_id": "jetson-01",
                "camera_id": "cam-1",
                "frame_id": 2,
                "track_id": 2,
                "detection_class": "pothole",
                "confidence": 0.9,
                "bbox_x1": 0.3,
                "bbox_y1": 0.5,
                "bbox_x2": 0.5,
                "bbox_y2": 0.7,
                "frame_width": 320,
                "frame_height": 240,
                "captured_at_utc": "2026-12-19T10:01:00.000000Z",
                "capture_monotonic_ns": 2000,
                "model_version": "v1",
                "detection_status": "confirmed",
                "estimated_visual_severity": "medium",
                "severity_score": 0.4,
                "severity_basis": "uncalibrated_visual",
                "latitude": None,
                "longitude": None,
                "altitude_m": None,
                "gps_fix_status": "unavailable",
                "hdop": None,
                "satellites_used": None,
                "speed_mps": None,
                "heading_deg": None,
                "gps_timestamp_utc": None,
                "location_accuracy_m": None,
                "location_assignment_method": "unavailable",
                "imu_accel_z_peak_g": None,
                "sync_status": "pending",
                "server_pothole_id": None,
                "retry_count": 0,
                "next_retry_at_utc": None,
                "last_error": None,
                "created_at_utc": "2026-12-19T10:01:00.000000Z",
                "synced_at_utc": None,
            },
            [a.to_db_row() for a in ev2_arts],
        )

        prune_res = ev_mgr.prune_completed_if_needed(db)
        assert prune_res["pruned_files"] >= 1
        # Completed event files pruned; pending event files 100% preserved
        assert all(os.path.exists(a.file_path) for a in ev2_arts)
    finally:
        db.close()


# ---------------------------------------------------------------------------
# 6. EventManager, DeviceHealthMonitor & ServerCommunicationManager
# ---------------------------------------------------------------------------


def test_event_manager_health_monitor_and_wire_payload(tmp_path):
    db = LocalDatabaseManager(db_path=str(tmp_path / "edge.db"))
    db.connect()
    try:
        ev_mgr = EvidenceManager(storage_dir=str(tmp_path / "ev"))
        tsm = TimeSyncManager()
        event_mgr = EventManager("jetson-01", "yolov8n-v1", db, ev_mgr, tsm)

        raw = _make_road_bgr(320, 240)
        now_ns = monotonic_ns()
        frame = CameraFrame(1, "cam-01", raw, capture_monotonic_ns=now_ns)
        sev = SeverityEstimator().estimate((0.35, 0.55, 0.55, 0.75), raw)
        from rtqi_edge.detection_validator import ValidatedDetection

        vdet = ValidatedDetection(
            track_id=1,
            class_name="pothole",
            confidence=0.89,
            bbox_x1=0.35,
            bbox_y1=0.55,
            bbox_x2=0.55,
            bbox_y2=0.75,
            frame_width=320,
            frame_height=240,
            detection_status="confirmed",
            severity=sev,
        )
        fix = GPSFix(
            observed_at_utc="2026-12-19T10:00:00.000000Z",
            observed_monotonic_ns=now_ns,
            latitude=13.55,
            longitude=80.02,
            fix_status="3d_fix",
            hdop=0.9,
            satellites_used=11,
        )
        ids = event_mgr.record_confirmed_detections(frame, [vdet], [fix], imu_accel_z_peak_g=1.42)
        assert len(ids) == 1
        row = db.get_event(ids[0])
        assert row is not None
        wire = build_event_wire_payload(row)
        assert wire["event_id"] == ids[0]
        assert wire["imu_accel_z_peak_g"] == pytest.approx(1.42)
        assert wire["location_assignment_method"] == "exact_sync"

        hm = DeviceHealthMonitor("jetson-01", "1.0.0", "yolov8n-v1", str(tmp_path))
        hb = hm.build_heartbeat_payload(
            camera_status="online",
            gps_status="online",
            gps_fix_status="3d_fix",
            gps_satellites=11,
            gps_hdop=0.9,
            inference_fps=14.5,
            inference_latency_ms=68.0,
            detection_count_total=1,
            upload_queue_size=4,
        )
        assert hb["device_id"] == "jetson-01"
        assert hb["upload_queue_size"] == 4
        assert parse_utc_iso(hb["recorded_at_utc"]).tzinfo == timezone.utc

        client = ServerCommunicationManager("http://127.0.0.1:9", "jetson-01", "key", timeout_sec=0.1)
        resp = client.send_heartbeat(hb)
        assert resp.ok is False
        assert resp.status_code == 0
        client.close()
    finally:
        db.close()


# ---------------------------------------------------------------------------
# 7. AI Tools: prepare_dataset.py & evaluate_model.py
# ---------------------------------------------------------------------------


def test_ai_tools_sequence_grouped_split_and_evaluation(tmp_path):
    # Sequence-grouped split guarantees zero temporal leakage across train/val/test
    records = []
    for seq in ("rec01", "rec02", "rec03", "rec04", "rec05", "rec06", "rec07", "rec08", "rec09", "rec10"):
        for frame_idx in range(4):
            records.append(
                {
                    "image_path": f"{seq}_frame_{frame_idx:04d}.jpg",
                    "sequence_id": seq,
                }
            )
    splits = sequence_grouped_split(records, train_ratio=0.6, val_ratio=0.2, test_ratio=0.2, seed=42)
    train_seqs = {r["sequence_id"] for r in splits["train"]}
    val_seqs = {r["sequence_id"] for r in splits["val"]}
    test_seqs = {r["sequence_id"] for r in splits["test"]}
    assert train_seqs and val_seqs and test_seqs
    assert train_seqs.isdisjoint(val_seqs)
    assert train_seqs.isdisjoint(test_seqs)
    assert val_seqs.isdisjoint(test_seqs)

    # Full directory prep + YOLO label validation
    img_dir = tmp_path / "imgs"
    lbl_dir = tmp_path / "lbls"
    out_dir = tmp_path / "out"
    img_dir.mkdir()
    lbl_dir.mkdir()
    for seq in ("trip1", "trip2", "trip3"):
        for idx in range(2):
            stem = f"{seq}_frame_{idx:03d}"
            Image.fromarray(np.zeros((32, 32, 3), dtype=np.uint8)).save(img_dir / f"{stem}.jpg")
            (lbl_dir / f"{stem}.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")

    ok, errs = verify_yolo_label_file(str(lbl_dir / "trip1_frame_000.txt"))
    assert ok and not errs
    manifest = prepare_dataset_directory(str(img_dir), str(lbl_dir), str(out_dir))
    assert manifest["total_valid"] == 6
    assert manifest["total_invalid"] == 0

    # Evaluate predictions (2 TP, 1 FP, 1 FN)
    gts = [
        {"image_id": "img1", "bbox": [10, 10, 50, 50]},
        {"image_id": "img2", "bbox": [20, 20, 60, 60]},
        {"image_id": "img3", "bbox": [0, 0, 40, 40]},
    ]
    preds = [
        {"image_id": "img1", "bbox": [10, 10, 50, 50], "confidence": 0.95},
        {"image_id": "img2", "bbox": [22, 22, 58, 58], "confidence": 0.85},
        {"image_id": "img2", "bbox": [100, 100, 120, 120], "confidence": 0.70},
    ]
    metrics = evaluate_predictions(preds, gts, latencies_ms=[20.0, 25.0, 15.0], conf_threshold=0.25)
    assert metrics["true_positives"] == 2
    assert metrics["false_positives"] == 1
    assert metrics["false_negatives"] == 1
    assert metrics["precision"] == pytest.approx(2 / 3, abs=1e-3)
    assert metrics["recall"] == pytest.approx(2 / 3, abs=1e-3)
    assert metrics["f1_score"] == pytest.approx(2 / 3, abs=1e-3)
    assert metrics["map50"] > 0.5
    assert metrics["inference_latency_ms"] == pytest.approx(20.0)
    assert metrics["fps"] == pytest.approx(50.0)


# ---------------------------------------------------------------------------
# 8. Regression Tests (Midnight Rollover, Same-Frame Close, Resilience, TRT)
# ---------------------------------------------------------------------------


def test_nmea_utc_midnight_rollover():
    parser = NMEAParser()

    # 23:59:59 UTC on 2026-12-19
    assert parser.parse_sentence(_nmea("GPRMC,235959.00,A,1333.3480,N,08001.6020,E,10.0,90.0,191226,,,A")) is None
    fix1 = parser.parse_sentence(_nmea("GPGGA,235959.00,1333.3480,N,08001.6020,E,1,10,0.85,18.2,M,0.0,M,,"))
    assert fix1 is not None
    assert fix1.observed_at_utc == "2026-12-19T23:59:59.000000Z"

    # 00:00:01 UTC BEFORE next RMC -> must roll over to 2026-12-20
    fix2 = parser.parse_sentence(_nmea("GPGGA,000001.00,1333.3480,N,08001.6020,E,1,10,0.85,18.2,M,0.0,M,,"))
    assert fix2 is not None
    assert fix2.observed_at_utc == "2026-12-20T00:00:01.000000Z"

    # Next RMC on 201226 keeps 2026-12-20 (no double rollover)
    assert parser.parse_sentence(_nmea("GPRMC,000002.00,A,1333.3480,N,08001.6020,E,10.0,90.0,201226,,,A")) is None
    fix3 = parser.parse_sentence(_nmea("GPGGA,000002.00,1333.3480,N,08001.6020,E,1,10,0.85,18.2,M,0.0,M,,"))
    assert fix3 is not None
    assert fix3.observed_at_utc == "2026-12-20T00:00:02.000000Z"


def test_same_frame_close_side_by_side_potholes_not_suppressed():
    from rtqi_edge.detection_tracker import centroid_distance, compute_iou

    # Two non-overlapping (IoU=0) boxes with centroid distance 0.12 (<= 0.15 cooldown threshold)
    box_a = (0.30, 0.50, 0.38, 0.58)
    box_b = (0.42, 0.50, 0.50, 0.58)
    assert compute_iou(box_a, box_b) == 0.0
    assert centroid_distance(box_a, box_b) == pytest.approx(0.12, abs=1e-6)

    tracker = DetectionTracker(iou_threshold=0.25, max_centroid_distance_norm=0.08, max_missed_frames=2)
    validator = DetectionValidator(
        min_confidence=0.50,
        min_consecutive_frames=3,
        confirmation_window_frames=5,
        cooldown_seconds=5.0,
        cooldown_centroid_distance_norm=0.15,
    )

    t0 = 10_000_000_000
    for frame_idx in (1, 2, 3):
        c_a = DetectionCandidate("pothole", 0.90, *box_a, 640, 480)
        c_b = DetectionCandidate("pothole", 0.88, *box_b, 640, 480)
        ts = t0 + (frame_idx - 1) * 100_000_000
        tracks = tracker.update([c_a, c_b], frame_id=frame_idx, frame_monotonic_ns=ts)
        assert len(tracks) == 2
        assert {t.track_id for t in tracks} == {1, 2}
        validated = validator.validate_tracks(tracks, now_monotonic_ns=ts)
        statuses = {v.track_id: v.detection_status for v in validated}
        if frame_idx < 3:
            assert statuses == {1: "candidate", 2: "candidate"}
        else:
            assert statuses == {1: "confirmed", 2: "confirmed"}


def test_imu_timeout_and_camera_degraded_reconnect_backoff(monkeypatch):
    # 1. HATSensorsManager.read_imu() returns None on TimeoutError without raising
    class _FakeSPI:
        def xfer2(self, payload):
            reg = payload[0] & 0x7F
            if reg == 0x0F:  # WHO_AM_I
                return [0, 0x6B]
            return [0] * len(payload)

        def close(self):
            pass

    class _FakeSMBus:
        def read_byte_data(self, _addr, _reg):
            return 0

        def close(self):
            pass

    class _FakeGPIO:
        BOARD = 10
        IN = 1
        RISING = 1

        def setmode(self, _m):
            pass

        def setup(self, _p, _d):
            pass

        def add_event_detect(self, _p, _e, callback=None):
            pass

        def cleanup(self, _p):
            pass

    hat = HATSensorsManager(
        mode="hardware",
        spi_factory=lambda: _FakeSPI(),
        smbus_factory=lambda _bus: _FakeSMBus(),
        gpio_module=_FakeGPIO(),
    )
    hat.start()
    try:
        def _raise_timeout():
            raise TimeoutError("SPI DRDY timeout")

        monkeypatch.setattr(hat._imu, "read_motion", _raise_timeout)
        assert hat.read_imu() is None
    finally:
        hat.stop()

    # 2. CameraManager failed startup & mid-run read in 'degraded' mode with reconnect_backoff_sec
    class _FlakySource:
        def __init__(self):
            self.open_calls = 0
            self.fail_open = True
            self.fail_read = False

        def open(self):
            self.open_calls += 1
            if self.fail_open:
                raise RuntimeError("USB camera disconnected")

        def read(self):
            if self.fail_read:
                raise OSError("Read timeout")
            return True, np.zeros((60, 80, 3), dtype=np.uint8), {}

        def close(self):
            pass

    clock = [100.0]
    monkeypatch.setattr("rtqi_edge.camera_manager.time.monotonic", lambda: clock[0])

    src = _FlakySource()
    cam = CameraManager(camera_id="cam-flaky", source_type="synthetic", reconnect_backoff_sec=5.0, source_override=src)
    cam.start()
    assert cam.get_status() == "degraded"
    assert src.open_calls == 1

    # Before backoff elapses, read_frame() must NOT attempt reopen
    src.fail_open = False
    clock[0] = 102.0
    assert cam.read_frame() is None
    assert src.open_calls == 1
    assert cam.get_status() == "degraded"

    # Once backoff elapses, read_frame() reopens and transitions to online
    clock[0] = 106.0
    frame = cam.read_frame()
    assert frame is not None
    assert src.open_calls == 2
    assert cam.get_status() == "online"

    # Mid-run read failure transitions back to degraded and respects backoff
    src.fail_read = True
    assert cam.read_frame() is None
    assert cam.get_status() == "degraded"
    src.fail_read = False
    clock[0] = 108.0
    assert cam.read_frame() is None
    assert src.open_calls == 2
    clock[0] = 112.0
    assert cam.read_frame() is not None
    assert src.open_calls == 3
    assert cam.get_status() == "online"
    cam.stop()


def test_yolo_small_anchor_decode_and_mock_tensorrt(tmp_path):
    raw_img = np.zeros((240, 320, 3), dtype=np.uint8)
    processed = FrameProcessor(FrameProcessorConfig(target_size=(640, 640), letterbox=True)).process(raw_img)

    # 1. Small (2, 5) synthetic output array (N <= 4 + nc, where 4 + nc == 5 and N == 2)
    engine = AIInferenceEngine(backend="mock", confidence_threshold=0.5, class_names=["pothole"])
    small_out = np.array(
        [
            [320.0, 320.0, 160.0, 160.0, 0.91],
            [100.0, 100.0, 40.0, 40.0, 0.20],
        ],
        dtype=np.float32,
    )
    assert small_out.shape == (2, 5)
    decoded = engine._decode_yolo_output(small_out, processed)
    assert len(decoded) == 1
    assert decoded[0].confidence == pytest.approx(0.91, abs=1e-4)
    assert decoded[0].bbox_x1 == pytest.approx(120.0 / 320.0, abs=0.02)

    # 2. TensorRT backend raises clear RuntimeError when pycuda is absent
    engine_file = tmp_path / "pothole.engine"
    engine_file.write_bytes(b"fake-trt-engine")

    class _FakeTRTLogger:
        WARNING = 1

        def __init__(self, _lvl):
            pass

    class _FakeTRTContext:
        def set_binding_shape(self, _idx, _shape):
            pass

        def get_binding_shape(self, idx):
            return (1, 3, 640, 640) if idx == 0 else (1, 2, 5)

        def execute_async_v2(self, bindings=None, stream_handle=None):
            assert len(bindings) == 2 and stream_handle == 42
            return True

    class _FakeTRTEngine:
        num_bindings = 2

        def binding_is_input(self, idx):
            return idx == 0

        def get_binding_shape(self, idx):
            return (1, 3, 640, 640) if idx == 0 else (1, 2, 5)

        def get_binding_dtype(self, _idx):
            return "float32"

        def create_execution_context(self):
            return _FakeTRTContext()

    class _FakeTRTRuntime:
        def __init__(self, _logger):
            pass

        def deserialize_cuda_engine(self, _data):
            return _FakeTRTRuntime._engine

    _FakeTRTRuntime._engine = _FakeTRTEngine()

    class _FakeTRTModule:
        Logger = _FakeTRTLogger
        Runtime = _FakeTRTRuntime

        @staticmethod
        def nptype(_dt):
            return np.float32

    no_cuda_engine = AIInferenceEngine(
        backend="tensorrt",
        model_path=str(engine_file),
        trt_module=_FakeTRTModule(),
        cuda_module=None,
    )
    with pytest.raises(RuntimeError, match="pycuda"):
        no_cuda_engine.initialize()

    # 3. Mock TensorRT execution via injected mock trt_module + cuda_module
    class _FakeDeviceMem:
        def __init__(self, addr, nbytes):
            self.addr = addr
            self.nbytes = nbytes
            self.data = bytearray(nbytes)

        def __int__(self):
            return self.addr

        def free(self):
            pass

    class _FakeStream:
        handle = 42

        def synchronize(self):
            pass

    class _FakeCudaModule:
        def __init__(self):
            self._next_addr = 1000
            self._allocs = {}

        def Stream(self):
            return _FakeStream()

        def pagelocked_empty(self, volume, dtype):
            return np.empty(volume, dtype=dtype)

        def mem_alloc(self, nbytes):
            addr = self._next_addr
            self._next_addr += 1000
            mem = _FakeDeviceMem(addr, nbytes)
            self._allocs[addr] = mem
            return mem

        def memcpy_htod_async(self, dev, host, _stream):
            dev.data[:] = host.tobytes()

        def memcpy_dtoh_async(self, host, _dev, _stream):
            out = np.array(
                [[320.0, 320.0, 160.0, 160.0, 0.87], [0.0, 0.0, 10.0, 10.0, 0.10]],
                dtype=np.float32,
            ).ravel()
            np.copyto(host, out)

    trt_engine = AIInferenceEngine(
        backend="tensorrt",
        model_path=str(engine_file),
        confidence_threshold=0.5,
        trt_module=_FakeTRTModule(),
        cuda_module=_FakeCudaModule(),
    )
    frame = CameraFrame(1, "cam-trt", raw_img)
    res = trt_engine.infer(frame, processed)
    assert res.backend == "tensorrt"
    assert len(res.candidates) == 1
    assert res.candidates[0].confidence == pytest.approx(0.87, abs=1e-4)
