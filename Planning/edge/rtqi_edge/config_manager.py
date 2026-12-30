"""Configuration management for RTQI Edge (YAML + environment overrides)."""

import os
from typing import Any, Dict, List, Optional, Tuple
import yaml


class ConfigValidationError(ValueError):
    """Raised when edge configuration fails validation."""


def _as_bool(value, default=False):
    # type: (Any, bool) -> bool
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in ("1", "true", "yes", "on"):
        return True
    if text in ("0", "false", "no", "off"):
        return False
    raise ConfigValidationError("Invalid boolean configuration value: {!r}".format(value))


class CameraConfig(object):
    def __init__(self, data=None):
        # type: (Optional[Dict[str, Any]]) -> None
        d = data or {}
        self.camera_id = str(d.get("camera_id", "cam-front-01"))
        self.source_type = str(d.get("source_type", "synthetic"))  # synthetic, folder, usb_uvc, csi_gstreamer
        self.device_index = int(d.get("device_index", 0))
        self.device_path = d.get("device_path", None)
        self.folder_path = d.get("folder_path", None)
        self.width = int(d.get("width", 1280))
        self.height = int(d.get("height", 720))
        self.fps = float(d.get("fps", 15.0))
        self.flip_method = int(d.get("flip_method", 0))
        self.loop_folder = _as_bool(d.get("loop_folder", True), True)
        self.reconnect_backoff_sec = float(d.get("reconnect_backoff_sec", 2.0))


class PreprocessConfig(object):
    def __init__(self, data=None):
        # type: (Optional[Dict[str, Any]]) -> None
        d = data or {}
        self.camera_matrix_k = d.get("camera_matrix_k", None)
        self.dist_coeffs = d.get("dist_coeffs", None)
        self.roi_normalized = d.get("roi_normalized", None)
        target = d.get("target_size", [640, 640])
        self.target_size = (int(target[0]), int(target[1]))  # type: Tuple[int, int]
        self.letterbox = _as_bool(d.get("letterbox", True), True)
        self.enable_clahe = _as_bool(d.get("enable_clahe", False), False)
        self.blur_laplacian_threshold = float(d.get("blur_laplacian_threshold", 50.0))


class InferenceConfig(object):
    def __init__(self, data=None):
        # type: (Optional[Dict[str, Any]]) -> None
        d = data or {}
        self.backend = str(d.get("backend", "mock"))  # mock, onnx, ultralytics, tensorrt
        self.model_path = d.get("model_path", None)
        self.model_version = str(d.get("model_version", "yolov8n-pothole-v1.0.0"))
        self.confidence_threshold = float(d.get("confidence_threshold", 0.35))
        self.input_width = int(d.get("input_width", 640))
        self.input_height = int(d.get("input_height", 640))
        self.class_names = list(d.get("class_names", ["pothole"]))  # type: List[str]


class TrackerConfig(object):
    def __init__(self, data=None):
        # type: (Optional[Dict[str, Any]]) -> None
        d = data or {}
        self.iou_threshold = float(d.get("iou_threshold", 0.25))
        self.max_centroid_distance_norm = float(d.get("max_centroid_distance_norm", 0.25))
        self.max_missed_frames = int(d.get("max_missed_frames", 5))


class ValidatorConfig(object):
    def __init__(self, data=None):
        # type: (Optional[Dict[str, Any]]) -> None
        d = data or {}
        self.min_confidence = float(d.get("min_confidence", 0.45))
        self.nms_iou_threshold = float(d.get("nms_iou_threshold", 0.45))
        self.min_consecutive_frames = int(d.get("min_consecutive_frames", 3))
        self.confirmation_window_frames = int(d.get("confirmation_window_frames", 5))
        self.cooldown_seconds = float(d.get("cooldown_seconds", 5.0))
        self.cooldown_iou_threshold = float(d.get("cooldown_iou_threshold", 0.3))
        self.cooldown_centroid_distance_norm = float(d.get("cooldown_centroid_distance_norm", 0.15))
        self.reject_blurry_frames = _as_bool(d.get("reject_blurry_frames", False), False)
        self.h_road_plane = d.get("h_road_plane", None)


class GPSConfig(object):
    def __init__(self, data=None):
        # type: (Optional[Dict[str, Any]]) -> None
        d = data or {}
        self.enabled = _as_bool(d.get("enabled", True), True)
        self.mode = str(d.get("mode", "mock"))  # uart, mock, disabled
        self.port = str(d.get("port", "/dev/ttyTHS1"))
        self.baudrate = int(d.get("baudrate", 38400))
        self.read_timeout_sec = float(d.get("read_timeout_sec", 0.25))
        self.max_sync_age_sec = float(d.get("max_sync_age_sec", 5.0))
        self.exact_sync_tolerance_sec = float(d.get("exact_sync_tolerance_sec", 0.25))
        self.buffer_size = int(d.get("buffer_size", 300))
        self.persist_interval_sec = float(d.get("persist_interval_sec", 5.0))


class HATConfig(object):
    def __init__(self, data=None):
        # type: (Optional[Dict[str, Any]]) -> None
        d = data or {}
        self.enabled = _as_bool(d.get("enabled", False), False)
        self.mode = str(d.get("mode", "mock"))  # hardware, mock, disabled
        self.spi_bus = int(d.get("spi_bus", 0))
        self.spi_chip_select = int(d.get("spi_chip_select", 0))
        self.i2c_bus = int(d.get("i2c_bus", 1))
        self.pps_pin = int(d.get("pps_pin", 32))
        self.enable_magnetometer = _as_bool(d.get("enable_magnetometer", False), False)
        self.rtc_fallback_enabled = _as_bool(d.get("rtc_fallback_enabled", True), True)


class EvidenceConfig(object):
    def __init__(self, data=None):
        # type: (Optional[Dict[str, Any]]) -> None
        d = data or {}
        self.storage_dir = str(d.get("storage_dir", "./data/evidence"))
        self.jpeg_quality_original = int(d.get("jpeg_quality_original", 95))
        self.jpeg_quality_annotated = int(d.get("jpeg_quality_annotated", 85))
        self.jpeg_quality_thumbnail = int(d.get("jpeg_quality_thumbnail", 75))
        thumbnail_size = d.get("thumbnail_size", [320, 180])
        self.thumbnail_size = (int(thumbnail_size[0]), int(thumbnail_size[1]))  # type: Tuple[int, int]
        self.privacy_blur_enabled = _as_bool(d.get("privacy_blur_enabled", False), False)
        self.privacy_blur_top_fraction = float(d.get("privacy_blur_top_fraction", 0.30))
        self.max_storage_mb = float(d.get("max_storage_mb", 1024.0))
        self.high_watermark_pct = float(d.get("high_watermark_pct", 80.0))


class StorageConfig(object):
    def __init__(self, data=None):
        # type: (Optional[Dict[str, Any]]) -> None
        d = data or {}
        self.db_path = str(d.get("db_path", "./data/rtqi_edge.db"))
        self.init_sql_path = d.get("init_sql_path", None)


class SyncConfig(object):
    def __init__(self, data=None):
        # type: (Optional[Dict[str, Any]]) -> None
        d = data or {}
        self.enabled = _as_bool(d.get("enabled", True), True)
        self.batch_size = int(d.get("batch_size", 20))
        self.gps_batch_size = int(d.get("gps_batch_size", 50))
        self.base_backoff_sec = float(d.get("base_backoff_sec", 2.0))
        self.max_backoff_sec = float(d.get("max_backoff_sec", 300.0))
        self.max_retries = int(d.get("max_retries", 20))
        self.sync_interval_sec = float(d.get("sync_interval_sec", 5.0))
        self.heartbeat_interval_sec = float(d.get("heartbeat_interval_sec", 30.0))


class ServerConfig(object):
    def __init__(self, data=None):
        # type: (Optional[Dict[str, Any]]) -> None
        d = data or {}
        self.base_url = str(d.get("base_url", "http://127.0.0.1:8000/api/v1")).rstrip("/")
        self.device_api_key = str(d.get("device_api_key", ""))
        self.timeout_sec = float(d.get("timeout_sec", 10.0))
        self.verify_tls = _as_bool(d.get("verify_tls", True), True)


class LoggingConfig(object):
    def __init__(self, data=None):
        # type: (Optional[Dict[str, Any]]) -> None
        d = data or {}
        self.log_dir = str(d.get("log_dir", "./logs"))
        self.log_file = str(d.get("log_file", "rtqi_edge.log"))
        self.level = str(d.get("level", "INFO"))
        self.max_bytes = int(d.get("max_bytes", 10485760))
        self.backup_count = int(d.get("backup_count", 5))
        self.json_format = _as_bool(d.get("json_format", True), True)
        self.enable_console = _as_bool(d.get("enable_console", True), True)


class EdgeConfig(object):
    """Top-level configuration container for the RTQI Edge application."""

    def __init__(self, data=None):
        # type: (Optional[Dict[str, Any]]) -> None
        d = data or {}
        self.device_id = str(d.get("device_id", "jetson-nano-01"))
        self.software_version = str(d.get("software_version", "1.0.0"))
        self.loop_sleep_sec = float(d.get("loop_sleep_sec", 0.01))
        self.camera = CameraConfig(d.get("camera"))
        self.preprocess = PreprocessConfig(d.get("preprocess"))
        self.inference = InferenceConfig(d.get("inference"))
        self.tracker = TrackerConfig(d.get("tracker"))
        self.validator = ValidatorConfig(d.get("validator"))
        self.gps = GPSConfig(d.get("gps"))
        self.hat = HATConfig(d.get("hat"))
        self.evidence = EvidenceConfig(d.get("evidence"))
        self.storage = StorageConfig(d.get("storage"))
        self.sync = SyncConfig(d.get("sync"))
        self.server = ServerConfig(d.get("server"))
        self.logging = LoggingConfig(d.get("logging"))


class ConfigManager(object):
    """Loads, overrides via environment variables, and validates EdgeConfig."""

    ENV_MAP = {
        "RTQI_DEVICE_ID": ("device_id", str),
        "RTQI_SOFTWARE_VERSION": ("software_version", str),
        "RTQI_SERVER_BASE_URL": ("server.base_url", str),
        "RTQI_DEVICE_API_KEY": ("server.device_api_key", str),
        "RTQI_SERVER_VERIFY_TLS": ("server.verify_tls", _as_bool),
        "RTQI_CAMERA_SOURCE": ("camera.source_type", str),
        "RTQI_CAMERA_ID": ("camera.camera_id", str),
        "RTQI_CAMERA_DEVICE": ("camera.device_path", str),
        "RTQI_INFERENCE_BACKEND": ("inference.backend", str),
        "RTQI_MODEL_PATH": ("inference.model_path", str),
        "RTQI_MODEL_VERSION": ("inference.model_version", str),
        "RTQI_GPS_MODE": ("gps.mode", str),
        "RTQI_GPS_PORT": ("gps.port", str),
        "RTQI_GPS_BAUDRATE": ("gps.baudrate", int),
        "RTQI_DB_PATH": ("storage.db_path", str),
        "RTQI_EVIDENCE_DIR": ("evidence.storage_dir", str),
        "RTQI_LOG_DIR": ("logging.log_dir", str),
        "RTQI_LOG_LEVEL": ("logging.level", str),
    }

    @classmethod
    def load(cls, config_path=None, env=None):
        # type: (Optional[str], Optional[Dict[str, str]]) -> EdgeConfig
        raw = {}  # type: Dict[str, Any]
        if config_path:
            if not os.path.exists(config_path):
                raise FileNotFoundError("Configuration file not found: {}".format(config_path))
            with open(config_path, "r", encoding="utf-8") as handle:
                loaded = yaml.safe_load(handle)
                if loaded is not None:
                    if not isinstance(loaded, dict):
                        raise ConfigValidationError("YAML root must be a mapping")
                    raw = loaded

        env_source = env if env is not None else os.environ
        cls._apply_env_overrides(raw, env_source)
        cfg = EdgeConfig(raw)
        cls.validate(cfg)
        return cfg

    @classmethod
    def _apply_env_overrides(cls, raw, env_source):
        # type: (Dict[str, Any], Dict[str, str]) -> None
        for env_key, (dotted_path, caster) in cls.ENV_MAP.items():
            if env_key in env_source and env_source[env_key] != "":
                value = caster(env_source[env_key])
                parts = dotted_path.split(".")
                target = raw
                for part in parts[:-1]:
                    if part not in target or not isinstance(target[part], dict):
                        target[part] = {}
                    target = target[part]
                target[parts[-1]] = value

    @staticmethod
    def validate(cfg):
        # type: (EdgeConfig) -> None
        if not cfg.device_id or len(cfg.device_id) > 64:
            raise ConfigValidationError("device_id must be 1..64 characters")
        if cfg.camera.source_type not in ("synthetic", "folder", "usb_uvc", "csi_gstreamer"):
            raise ConfigValidationError("Unsupported camera.source_type: {}".format(cfg.camera.source_type))
        if cfg.camera.width <= 0 or cfg.camera.height <= 0 or cfg.camera.fps <= 0:
            raise ConfigValidationError("Camera width, height, and fps must be positive")
        if cfg.inference.backend not in ("mock", "onnx", "ultralytics", "tensorrt"):
            raise ConfigValidationError("Unsupported inference.backend: {}".format(cfg.inference.backend))
        if not 0.0 <= cfg.inference.confidence_threshold <= 1.0:
            raise ConfigValidationError("inference.confidence_threshold must be in [0, 1]")
        if not 0.0 <= cfg.validator.min_confidence <= 1.0:
            raise ConfigValidationError("validator.min_confidence must be in [0, 1]")
        if cfg.validator.min_consecutive_frames < 1:
            raise ConfigValidationError("validator.min_consecutive_frames must be >= 1")
        if cfg.validator.confirmation_window_frames < cfg.validator.min_consecutive_frames:
            raise ConfigValidationError("confirmation_window_frames must be >= min_consecutive_frames")
        if cfg.validator.cooldown_seconds < 0:
            raise ConfigValidationError("validator.cooldown_seconds must be >= 0")
        if cfg.gps.mode not in ("uart", "mock", "disabled"):
            raise ConfigValidationError("Unsupported gps.mode: {}".format(cfg.gps.mode))
        if cfg.gps.baudrate <= 0:
            raise ConfigValidationError("gps.baudrate must be positive")
        if not 10.0 <= cfg.evidence.high_watermark_pct <= 99.0:
            raise ConfigValidationError("evidence.high_watermark_pct must be in [10, 99]")
        if cfg.evidence.max_storage_mb <= 0:
            raise ConfigValidationError("evidence.max_storage_mb must be positive")
        if cfg.sync.batch_size < 1 or cfg.sync.base_backoff_sec <= 0:
            raise ConfigValidationError("Invalid sync batch_size or base_backoff_sec")
