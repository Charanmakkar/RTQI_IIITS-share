"""Frame preprocessing pipeline: optional undistortion, ROI crop, letterbox resize, CLAHE, blur metric."""

import logging
from typing import Any, List, Optional, Tuple

import numpy as np
from PIL import Image

logger = logging.getLogger("rtqi_edge.frame_processor")


class FrameProcessorConfig(object):
    """Configuration for FrameProcessor matching SPEC.md Section 2.7."""

    def __init__(
        self,
        camera_matrix_k=None,
        dist_coeffs=None,
        roi_normalized=None,
        target_size=(640, 640),
        letterbox=True,
        enable_clahe=False,
        blur_laplacian_threshold=50.0,
    ):
        # type: (Optional[List[List[float]]], Optional[List[float]], Optional[List[float]], Tuple[int, int], bool, bool, float) -> None
        self.camera_matrix_k = camera_matrix_k
        self.dist_coeffs = dist_coeffs
        self.roi_normalized = roi_normalized
        self.target_size = (int(target_size[0]), int(target_size[1]))
        self.letterbox = bool(letterbox)
        self.enable_clahe = bool(enable_clahe)
        self.blur_laplacian_threshold = float(blur_laplacian_threshold)


class ProcessedFrame(object):
    """Output of FrameProcessor preserving mapping coordinates back to original frame."""

    def __init__(
        self,
        image,
        tensor_nchw,
        scale_ratio,
        pad_xy,
        roi_offset,
        roi_size,
        original_width,
        original_height,
        blur_score,
        is_blurry,
        low_light_applied,
        undistorted,
    ):
        # type: (np.ndarray, np.ndarray, Tuple[float, float], Tuple[int, int], Tuple[int, int], Tuple[int, int], int, int, float, bool, bool, bool) -> None
        self.image = image
        self.tensor_nchw = tensor_nchw
        self.scale_ratio = scale_ratio
        self.pad_xy = pad_xy
        self.roi_offset = roi_offset
        self.roi_size = roi_size
        self.original_width = original_width
        self.original_height = original_height
        self.blur_score = blur_score
        self.is_blurry = is_blurry
        self.low_light_applied = low_light_applied
        self.undistorted = undistorted


class FrameProcessor(object):
    """Deterministic frame preprocessor that never mutates the raw input frame."""

    def __init__(self, config=None, cv2_module=None):
        # type: (Optional[FrameProcessorConfig], Any) -> None
        self.config = config or FrameProcessorConfig()
        self._cv2 = cv2_module

    def _get_cv2(self):
        # type: () -> Any
        if self._cv2 is not None:
            return self._cv2
        try:
            import cv2  # type: ignore
            self._cv2 = cv2
            return cv2
        except ImportError:
            return None

    @staticmethod
    def compute_laplacian_variance(image_bgr, cv2_module=None):
        # type: (np.ndarray, Any) -> float
        """Compute variance of 2D Laplacian on grayscale frame for motion-blur assessment."""
        if cv2_module is not None:
            gray = cv2_module.cvtColor(image_bgr, cv2_module.COLOR_BGR2GRAY)
            return float(cv2_module.Laplacian(gray, cv2_module.CV_64F).var())

        # Pure NumPy fallback (3x3 4-neighbor Laplacian kernel)
        b = image_bgr[:, :, 0].astype(np.float64)
        g = image_bgr[:, :, 1].astype(np.float64)
        r = image_bgr[:, :, 2].astype(np.float64)
        gray = 0.114 * b + 0.587 * g + 0.299 * r
        if gray.shape[0] < 3 or gray.shape[1] < 3:
            return 0.0
        lap = (
            gray[:-2, 1:-1]
            + gray[2:, 1:-1]
            + gray[1:-1, :-2]
            + gray[1:-1, 2:]
            - 4.0 * gray[1:-1, 1:-1]
        )
        return float(np.var(lap))

    @staticmethod
    def _resize_image(image_bgr, new_w, new_h, cv2_module=None):
        # type: (np.ndarray, int, int, Any) -> np.ndarray
        if cv2_module is not None:
            return cv2_module.resize(image_bgr, (new_w, new_h), interpolation=cv2_module.INTER_LINEAR)
        rgb = image_bgr[:, :, ::-1]
        pil = Image.fromarray(rgb)
        resized = pil.resize((new_w, new_h), Image.BILINEAR)
        return np.asarray(resized, dtype=np.uint8)[:, :, ::-1].copy()

    @staticmethod
    def _apply_clahe_or_contrast(image_bgr, cv2_module=None):
        # type: (np.ndarray, Any) -> np.ndarray
        if cv2_module is not None:
            lab = cv2_module.cvtColor(image_bgr, cv2_module.COLOR_BGR2LAB)
            l_chan, a_chan, b_chan = cv2_module.split(lab)
            clahe = cv2_module.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            l_eq = clahe.apply(l_chan)
            merged = cv2_module.merge((l_eq, a_chan, b_chan))
            return cv2_module.cvtColor(merged, cv2_module.COLOR_LAB2BGR)
        # Pure NumPy percentile contrast stretch fallback when cv2 is absent
        arr = image_bgr.astype(np.float32)
        low = np.percentile(arr, 2.0)
        high = np.percentile(arr, 98.0)
        if high > low:
            arr = np.clip((arr - low) * (255.0 / (high - low)), 0.0, 255.0)
        return arr.astype(np.uint8)

    def process(self, image_bgr):
        # type: (np.ndarray) -> ProcessedFrame
        """Preprocess a raw BGR frame without modifying the input array."""
        if image_bgr is None or image_bgr.ndim != 3 or image_bgr.shape[2] != 3:
            raise ValueError("Expected HxWx3 BGR uint8 image")

        cv2 = self._get_cv2()
        orig_h, orig_w = int(image_bgr.shape[0]), int(image_bgr.shape[1])
        working = image_bgr.copy()
        undistorted = False

        if self.config.camera_matrix_k is not None and self.config.dist_coeffs is not None and cv2 is not None:
            k_mat = np.asarray(self.config.camera_matrix_k, dtype=np.float64)
            dist = np.asarray(self.config.dist_coeffs, dtype=np.float64)
            working = cv2.undistort(working, k_mat, dist)
            undistorted = True

        # Optional ROI crop
        roi_x1, roi_y1 = 0, 0
        roi_x2, roi_y2 = orig_w, orig_h
        if self.config.roi_normalized is not None and len(self.config.roi_normalized) == 4:
            nx1, ny1, nx2, ny2 = [float(v) for v in self.config.roi_normalized]
            roi_x1 = max(0, min(orig_w - 1, int(round(nx1 * orig_w))))
            roi_y1 = max(0, min(orig_h - 1, int(round(ny1 * orig_h))))
            roi_x2 = max(roi_x1 + 1, min(orig_w, int(round(nx2 * orig_w))))
            roi_y2 = max(roi_y1 + 1, min(orig_h, int(round(ny2 * orig_h))))
            working = working[roi_y1:roi_y2, roi_x1:roi_x2].copy()

        roi_h, roi_w = int(working.shape[0]), int(working.shape[1])

        # Compute blur on the active ROI before resizing
        blur_score = self.compute_laplacian_variance(working, cv2_module=cv2)
        is_blurry = blur_score < self.config.blur_laplacian_threshold

        low_light_applied = False
        if self.config.enable_clahe:
            working = self._apply_clahe_or_contrast(working, cv2_module=cv2)
            low_light_applied = True

        target_w, target_h = self.config.target_size
        if self.config.letterbox:
            scale = min(float(target_w) / float(roi_w), float(target_h) / float(roi_h))
            new_w = max(1, int(round(roi_w * scale)))
            new_h = max(1, int(round(roi_h * scale)))
            resized = self._resize_image(working, new_w, new_h, cv2_module=cv2)
            canvas = np.full((target_h, target_w, 3), 114, dtype=np.uint8)
            pad_x = (target_w - new_w) // 2
            pad_y = (target_h - new_h) // 2
            canvas[pad_y:pad_y + new_h, pad_x:pad_x + new_w] = resized
            out_img = canvas
            scale_ratio = (scale, scale)
            pad_xy = (pad_x, pad_y)
        else:
            out_img = self._resize_image(working, target_w, target_h, cv2_module=cv2)
            scale_ratio = (float(target_w) / float(roi_w), float(target_h) / float(roi_h))
            pad_xy = (0, 0)

        # Convert BGR HWC uint8 -> RGB NCHW float32 [0..1]
        rgb = out_img[:, :, ::-1].astype(np.float32) / 255.0
        chw = np.transpose(rgb, (2, 0, 1))
        tensor_nchw = np.expand_dims(chw, axis=0)

        return ProcessedFrame(
            image=out_img,
            tensor_nchw=tensor_nchw,
            scale_ratio=scale_ratio,
            pad_xy=pad_xy,
            roi_offset=(roi_x1, roi_y1),
            roi_size=(roi_w, roi_h),
            original_width=orig_w,
            original_height=orig_h,
            blur_score=round(blur_score, 3),
            is_blurry=is_blurry,
            low_light_applied=low_light_applied,
            undistorted=undistorted,
        )
