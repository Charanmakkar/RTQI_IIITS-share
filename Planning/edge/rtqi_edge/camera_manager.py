"""Camera acquisition manager supporting USB UVC, CSI GStreamer, image folder replay, and synthetic frames."""

import logging
import os
import time
from typing import Any, Callable, List, Optional, Tuple

import numpy as np

from rtqi_edge import format_utc_iso, monotonic_ns, utc_now

logger = logging.getLogger("rtqi_edge.camera_manager")


class CameraFrame(object):
    """Immutable container for a captured raw camera frame and timestamps."""

    def __init__(
        self,
        frame_id,
        camera_id,
        image_bgr,
        captured_at_utc=None,
        capture_monotonic_ns=0,
        metadata=None,
    ):
        # type: (int, str, np.ndarray, Optional[str], int, Optional[dict]) -> None
        self.frame_id = int(frame_id)
        self.camera_id = camera_id
        self.image_bgr = image_bgr
        self.height = int(image_bgr.shape[0])
        self.width = int(image_bgr.shape[1])
        self.captured_at_utc = captured_at_utc or format_utc_iso(utc_now())
        self.capture_monotonic_ns = int(capture_monotonic_ns or monotonic_ns())
        self.metadata = metadata or {}


def build_csi_gstreamer_pipeline(
    sensor_id=0,
    capture_width=1280,
    capture_height=720,
    display_width=1280,
    display_height=720,
    framerate=15,
    flip_method=0,
):
    # type: (int, int, int, int, int, int, int) -> str
    """Build Jetson Nano NVIDIA Argus GStreamer pipeline string for MIPI CSI-2 cameras."""
    return (
        "nvarguscamerasrc sensor-id={sensor_id} ! "
        "video/x-raw(memory:NVMM), width=(int){cw}, height=(int){ch}, "
        "format=(string)NV12, framerate=(fraction){fps}/1 ! "
        "nvvidconv flip-method={flip} ! "
        "video/x-raw, width=(int){dw}, height=(int){dh}, format=(string)BGRx ! "
        "videoconvert ! "
        "video/x-raw, format=(string)BGR ! appsink drop=1 max-buffers=1"
    ).format(
        sensor_id=int(sensor_id),
        cw=int(capture_width),
        ch=int(capture_height),
        fps=int(framerate),
        flip=int(flip_method),
        dw=int(display_width),
        dh=int(display_height),
    )


class SyntheticCameraSource(object):
    """Generates deterministic road-like synthetic BGR frames without camera hardware."""

    def __init__(self, width=640, height=480, inject_pothole=True, pothole_every_n=1):
        # type: (int, int, bool, int) -> None
        self.width = int(width)
        self.height = int(height)
        self.inject_pothole = bool(inject_pothole)
        self.pothole_every_n = max(1, int(pothole_every_n))
        self._counter = 0

    def open(self):
        # type: () -> None
        return None

    def read(self):
        # type: () -> Tuple[bool, Optional[np.ndarray], dict]
        self._counter += 1
        # Asphalt gray background with subtle gradient
        img = np.full((self.height, self.width, 3), 118, dtype=np.uint8)
        lane_x = self.width // 2
        img[:, max(0, lane_x - 3):min(self.width, lane_x + 3)] = (210, 210, 210)
        meta = {"synthetic_potholes": []}  # type: dict
        if self.inject_pothole and (self._counter % self.pothole_every_n == 0):
            # Draw a deterministic dark pothole patch in the lower half of the road
            x1 = int(self.width * 0.36)
            y1 = int(self.height * 0.56)
            x2 = int(self.width * 0.56)
            y2 = int(self.height * 0.74)
            img[y1:y2, x1:x2] = (38, 36, 34)
            img[y1 + 6:y2 - 6, x1 + 6:x2 - 6] = (20, 18, 16)
            meta["synthetic_potholes"].append(
                {
                    "class_name": "pothole",
                    "confidence": 0.91,
                    "bbox_norm": [
                        x1 / float(self.width),
                        y1 / float(self.height),
                        x2 / float(self.width),
                        y2 / float(self.height),
                    ],
                }
            )
        return True, img, meta

    def close(self):
        # type: () -> None
        return None


class ImageFolderReplaySource(object):
    """Replays JPEG/PNG images from a local directory as camera frames."""

    SUPPORTED_EXT = (".jpg", ".jpeg", ".png", ".bmp")

    def __init__(self, folder_path, loop=True):
        # type: (str, bool) -> None
        self.folder_path = folder_path
        self.loop = bool(loop)
        self._files = []  # type: List[str]
        self._index = 0

    def open(self):
        # type: () -> None
        if not self.folder_path or not os.path.isdir(self.folder_path):
            raise FileNotFoundError("Image replay folder not found: {!r}".format(self.folder_path))
        entries = sorted(os.listdir(self.folder_path))
        self._files = [
            os.path.join(self.folder_path, name)
            for name in entries
            if name.lower().endswith(self.SUPPORTED_EXT)
        ]
        if not self._files:
            raise RuntimeError("No supported images found in {}".format(self.folder_path))
        self._index = 0

    def read(self):
        # type: () -> Tuple[bool, Optional[np.ndarray], dict]
        if not self._files:
            return False, None, {}
        if self._index >= len(self._files):
            if not self.loop:
                return False, None, {}
            self._index = 0
        path = self._files[self._index]
        self._index += 1

        from PIL import Image  # Pillow is mandatory

        with Image.open(path) as pil_img:
            rgb = np.asarray(pil_img.convert("RGB"), dtype=np.uint8)
        bgr = rgb[:, :, ::-1].copy()
        return True, bgr, {"source_file": path}

    def close(self):
        # type: () -> None
        self._files = []


class OpenCVCaptureSource(object):
    """Lazy OpenCV VideoCapture wrapper for USB UVC or GStreamer CSI pipelines."""

    def __init__(self, target, width, height, fps, api_preference=None, cv2_module=None):
        # type: (Any, int, int, float, Optional[int], Any) -> None
        self.target = target
        self.width = int(width)
        self.height = int(height)
        self.fps = float(fps)
        self.api_preference = api_preference
        self._cv2 = cv2_module
        self._cap = None  # type: Any

    def open(self):
        # type: () -> None
        cv2 = self._cv2
        if cv2 is None:
            import cv2  # type: ignore
            self._cv2 = cv2
        if self.api_preference is not None:
            cap = cv2.VideoCapture(self.target, self.api_preference)
        else:
            cap = cv2.VideoCapture(self.target)
        if not cap or not cap.isOpened():
            raise RuntimeError("Failed to open camera target: {!r}".format(self.target))
        if isinstance(self.target, int) or (isinstance(self.target, str) and self.target.startswith("/dev/video")):
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            cap.set(cv2.CAP_PROP_FPS, self.fps)
        self._cap = cap

    def read(self):
        # type: () -> Tuple[bool, Optional[np.ndarray], dict]
        if self._cap is None:
            return False, None, {}
        ok, frame = self._cap.read()
        if not ok or frame is None:
            return False, None, {}
        return True, frame, {}

    def close(self):
        # type: () -> None
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
            self._cap = None


class CameraManager(object):
    """Unified camera lifecycle, capture, FPS tracking, and reconnection handler."""

    def __init__(
        self,
        camera_id="cam-front-01",
        source_type="synthetic",
        device_index=0,
        device_path=None,
        folder_path=None,
        width=640,
        height=480,
        fps=15.0,
        flip_method=0,
        loop_folder=True,
        reconnect_backoff_sec=2.0,
        source_override=None,
        cv2_module=None,
    ):
        # type: (str, str, int, Optional[str], Optional[str], int, int, float, int, bool, float, Any, Any) -> None
        self.camera_id = camera_id
        self.source_type = source_type
        self.device_index = int(device_index)
        self.device_path = device_path
        self.folder_path = folder_path
        self.width = int(width)
        self.height = int(height)
        self.fps = float(fps)
        self.flip_method = int(flip_method)
        self.loop_folder = bool(loop_folder)
        self.reconnect_backoff_sec = float(reconnect_backoff_sec)
        self._source_override = source_override
        self._cv2_module = cv2_module

        self._source = None  # type: Any
        self._frame_counter = 0
        self._status = "stopped"
        self._started = False
        self._last_capture_monotonic_ns = None  # type: Optional[int]
        self._last_reconnect_attempt_monotonic = None  # type: Optional[float]
        self._fps_ema = 0.0
        self._last_error = None  # type: Optional[str]

    def _build_source(self):
        # type: () -> Any
        if self._source_override is not None:
            return self._source_override
        if self.source_type == "synthetic":
            return SyntheticCameraSource(width=self.width, height=self.height)
        if self.source_type == "folder":
            return ImageFolderReplaySource(self.folder_path or "", loop=self.loop_folder)
        if self.source_type == "usb_uvc":
            target = self.device_path if self.device_path else self.device_index
            return OpenCVCaptureSource(
                target=target,
                width=self.width,
                height=self.height,
                fps=self.fps,
                cv2_module=self._cv2_module,
            )
        if self.source_type == "csi_gstreamer":
            cv2 = self._cv2_module
            if cv2 is None:
                import cv2  # type: ignore
                self._cv2_module = cv2
            pipeline = build_csi_gstreamer_pipeline(
                sensor_id=self.device_index,
                capture_width=self.width,
                capture_height=self.height,
                display_width=self.width,
                display_height=self.height,
                framerate=int(round(self.fps)),
                flip_method=self.flip_method,
            )
            return OpenCVCaptureSource(
                target=pipeline,
                width=self.width,
                height=self.height,
                fps=self.fps,
                api_preference=cv2.CAP_GSTREAMER,
                cv2_module=cv2,
            )
        raise ValueError("Unsupported camera source_type: {}".format(self.source_type))

    def _close_source(self):
        # type: () -> None
        if self._source is not None:
            try:
                self._source.close()
            except Exception:
                pass
            self._source = None

    def _open_source(self):
        # type: () -> bool
        self._close_source()
        self._last_reconnect_attempt_monotonic = time.monotonic()
        try:
            source = self._build_source()
            source.open()
            self._source = source
            self._status = "online"
            self._last_error = None
            return True
        except Exception as exc:
            self._source = None
            self._status = "degraded"
            self._last_error = str(exc)
            logger.error("Camera open failed (%s, source=%s): %s", self.camera_id, self.source_type, exc)
            return False

    def start(self):
        # type: () -> None
        if self._source_override is None and self.source_type not in (
            "synthetic",
            "folder",
            "usb_uvc",
            "csi_gstreamer",
        ):
            raise ValueError("Unsupported camera source_type: {}".format(self.source_type))

        if self.source_type == "folder" and self._source_override is None:
            try:
                self._source = self._build_source()
                self._source.open()
                self._status = "online"
                self._last_error = None
                self._started = True
                return
            except Exception as exc:
                self._source = None
                self._status = "offline"
                self._last_error = str(exc)
                logger.error("Camera start failed (%s): %s", self.camera_id, exc)
                raise

        self._open_source()
        self._started = True

    def read_frame(self):
        # type: () -> Optional[CameraFrame]
        if self._source is None:
            if not self._started:
                return None
            now = time.monotonic()
            if (
                self._last_reconnect_attempt_monotonic is None
                or (now - self._last_reconnect_attempt_monotonic) >= self.reconnect_backoff_sec
            ):
                self._open_source()
            if self._source is None:
                return None

        try:
            ok, image_bgr, meta = self._source.read()
        except Exception as exc:
            self._close_source()
            self._status = "degraded"
            self._last_error = str(exc)
            self._last_reconnect_attempt_monotonic = time.monotonic()
            logger.warning("Camera read error (%s): %s", self.camera_id, exc)
            return None

        if not ok or image_bgr is None:
            if self.source_type == "folder" and not self.loop_folder and self._source_override is None:
                self._status = "degraded"
                return None
            self._close_source()
            self._status = "degraded"
            self._last_error = "Camera returned empty frame"
            self._last_reconnect_attempt_monotonic = time.monotonic()
            return None

        now_ns = monotonic_ns()
        if self._last_capture_monotonic_ns is not None and now_ns > self._last_capture_monotonic_ns:
            dt_sec = (now_ns - self._last_capture_monotonic_ns) / 1000000000.0
            if dt_sec > 0:
                inst_fps = 1.0 / dt_sec
                self._fps_ema = inst_fps if self._fps_ema <= 0.0 else (0.2 * inst_fps + 0.8 * self._fps_ema)
        self._last_capture_monotonic_ns = now_ns

        self._frame_counter += 1
        self._status = "online"
        return CameraFrame(
            frame_id=self._frame_counter,
            camera_id=self.camera_id,
            image_bgr=image_bgr,
            captured_at_utc=format_utc_iso(utc_now()),
            capture_monotonic_ns=now_ns,
            metadata=meta,
        )

    def get_status(self):
        # type: () -> str
        return self._status

    def get_fps(self):
        # type: () -> float
        return round(self._fps_ema, 2)

    def stop(self):
        # type: () -> None
        self._started = False
        self._close_source()
        self._status = "stopped"
