"""OpenCV HUD overlay for bounding boxes, pothole counts, GPS, and IMU telemetry."""

from typing import List
import cv2
import numpy as np

from detection.detector import DetectionBox
from sensors.base import TelemetrySnapshot


class FrameAnnotator:
    """Draws bounding boxes, track IDs, and side-by-side GPS/IMU telemetry on frames."""

    @staticmethod
    def _fit_text(
        text: str,
        font: int,
        base_scale: float,
        thickness: int,
        max_width: int,
        min_scale: float = 0.20,
    ) -> tuple[float, int, int, int, int]:
        """Scale text down proportionally so it always fits within max_width pixels."""
        scale = base_scale
        eff_thick = thickness if scale >= 0.52 else 1
        (tw, th), baseline = cv2.getTextSize(text, font, scale, eff_thick)
        if tw > max_width and tw > 0:
            scale = max(min_scale, scale * (max_width / float(tw)))
            eff_thick = thickness if scale >= 0.52 else 1
            (tw, th), baseline = cv2.getTextSize(text, font, scale, eff_thick)
            while tw > max_width and scale > min_scale:
                scale = max(min_scale, scale - 0.01)
                eff_thick = thickness if scale >= 0.52 else 1
                (tw, th), baseline = cv2.getTextSize(text, font, scale, eff_thick)
        return scale, eff_thick, tw, th, baseline

    def annotate(
        self,
        frame: np.ndarray,
        detections: List[DetectionBox],
        total_unique: int,
        telemetry: TelemetrySnapshot,
        fps: float = 0.0,
        mock_detector: bool = False,
    ) -> np.ndarray:
        out = frame.copy()
        h, w = out.shape[:2]
        font = cv2.FONT_HERSHEY_SIMPLEX
        ref = max(0.75, min(1.25, w / 1280.0))

        # Draw bounding boxes & track IDs
        box_scale = max(0.38, min(0.72, 0.55 * ref))
        box_thick = 2 if box_scale >= 0.55 else 1
        for det in detections:
            x1, y1, x2, y2 = det.bbox
            color = (0, 60, 255)  # Red-orange highlight
            cv2.rectangle(out, (x1, y1), (x2, y2), color, 2)
            label = f"ID#{det.track_id} {det.class_name} {det.confidence:.2f}"
            (tw, th), _ = cv2.getTextSize(label, font, box_scale, box_thick)
            lx = max(0, min(x1, w - tw - 6))
            ly_top = max(0, y1 - th - 8)
            cv2.rectangle(out, (lx, ly_top), (min(w, lx + tw + 6), max(ly_top + th + 6, y1)), color, -1)
            cv2.putText(
                out,
                label,
                (lx + 3, max(th + 2, y1 - 5)),
                font,
                box_scale,
                (255, 255, 255),
                box_thick,
                cv2.LINE_AA,
            )

        gps = telemetry.gps
        imu = telemetry.imu

        line_specs = [
            (
                f"RTQI_SW | Unique Potholes: {total_unique} | Frame: {len(detections)} | "
                f"FPS: {fps:.1f}" + (" [NO WEIGHTS - DRY RUN]" if mock_detector else ""),
                0.66 * ref,
                2,
                (0, 230, 118),
            ),
            (
                f"GPS ({gps.source}): {gps.latitude:.6f}, {gps.longitude:.6f} | "
                f"Speed: {gps.speed_kmh:.1f} km/h | Sats: {gps.satellites}",
                0.54 * ref,
                1,
                (235, 240, 245),
            ),
            (
                f"IMU ({imu.source}): Ax={imu.accel_x:+.2f} Ay={imu.accel_y:+.2f} Az={imu.accel_z:+.2f} m/s^2 | "
                f"Impact: {imu.impact_g:.2f} G | UTC: {telemetry.timestamp_utc[:19]}",
                0.50 * ref,
                1,
                (180, 220, 255),
            ),
        ]

        pad_x = max(8, int(round(w * 0.014)))
        pad_y = max(5, int(round(h * 0.012)))
        line_gap = max(5, int(round(h * 0.011)))
        max_text_w = max(40, w - 2 * pad_x)

        fitted_lines = []
        max_scale = float("inf")
        for text, base_scale, base_thick, color in line_specs:
            scale, eff_thick, tw, th, baseline = self._fit_text(
                text, font, min(base_scale, max_scale), base_thick, max_text_w
            )
            if not fitted_lines:
                max_scale = scale
            fitted_lines.append((text, scale, eff_thick, color, th, baseline))

        max_bl = max(item[5] for item in fitted_lines)
        banner_h = min(
            h,
            pad_y * 2 + sum(item[4] for item in fitted_lines) + line_gap * (len(fitted_lines) - 1) + max_bl,
        )

        # Semi-transparent top telemetry banner (blend ROI slice only for RPi5 speed)
        if banner_h > 0:
            roi = out[:banner_h, :]
            bg = np.full_like(roi, (18, 22, 28), dtype=np.uint8)
            cv2.addWeighted(bg, 0.72, roi, 0.28, 0, dst=roi)

        cursor_y = pad_y
        for text, scale, eff_thick, color, th, _ in fitted_lines:
            baseline_y = cursor_y + th
            if baseline_y >= h:
                break
            cv2.putText(out, text, (pad_x, baseline_y), font, scale, color, eff_thick, cv2.LINE_AA)
            cursor_y = baseline_y + line_gap

        return out
