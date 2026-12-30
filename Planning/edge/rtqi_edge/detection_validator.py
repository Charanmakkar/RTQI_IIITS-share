"""Detection validation, NMS, temporal N-of-M confirmation, cooldown suppression, and decoupled SeverityEstimator."""

import math
from typing import Dict, List, Optional, Tuple

import numpy as np

from rtqi_edge import monotonic_ns
from rtqi_edge.ai_inference import DetectionCandidate
from rtqi_edge.detection_tracker import TrackedDetection, centroid_distance, compute_iou


class SeverityEstimate(object):
    """Decoupled visual/calibrated/sensor-fused severity estimation output."""

    def __init__(self, estimated_visual_severity, severity_score, severity_basis, area_m2=None):
        # type: (str, Optional[float], str, Optional[float]) -> None
        self.estimated_visual_severity = estimated_visual_severity
        self.severity_score = severity_score
        self.severity_basis = severity_basis
        self.area_m2 = area_m2


class SeverityEstimator(object):
    """Estimates pothole severity strictly decoupled from raw model confidence and raw bbox size.

    Implements SPEC.md Section 2.7 / plan-prompt.md Section 9.5:
    - When road-plane homography H_road_plane (3x3) is provided, projects normalized bbox
      footprint onto metric road-plane area (m^2). If IMU vertical peak acceleration is also
      supplied, combines physical shock with metric area (`severity_basis = "sensor_fused"`),
      otherwise `"calibrated_area"`.
    - Otherwise (default, since camera calibration is UNVERIFIED/MISSING), uses perspective-
      weighted ROI footprint combined with internal road-patch contrast/darkness texture
      (`severity_basis = "uncalibrated_visual"`), never using `confidence`.
    """

    def __init__(self, h_road_plane=None):
        # type: (Optional[List[List[float]]]) -> None
        self.h_road_plane = None  # type: Optional[np.ndarray]
        if h_road_plane is not None:
            mat = np.asarray(h_road_plane, dtype=np.float64)
            if mat.shape != (3, 3):
                raise ValueError("h_road_plane must be a 3x3 matrix")
            self.h_road_plane = mat

    @staticmethod
    def _score_to_level(score):
        # type: (float) -> str
        if score < 0.25:
            return "low"
        if score < 0.50:
            return "medium"
        if score < 0.75:
            return "high"
        return "critical"

    @staticmethod
    def _project_point(h_mat, x, y):
        # type: (np.ndarray, float, float) -> Tuple[float, float]
        vec = np.array([x, y, 1.0], dtype=np.float64)
        proj = h_mat.dot(vec)
        w = proj[2] if abs(proj[2]) > 1e-9 else 1e-9
        return float(proj[0] / w), float(proj[1] / w)

    @staticmethod
    def _polygon_area(pts):
        # type: (List[Tuple[float, float]]) -> float
        area = 0.0
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            area += (x1 * y2) - (x2 * y1)
        return abs(area) * 0.5

    @staticmethod
    def _visual_texture_factor(image_bgr, bbox):
        # type: (Optional[np.ndarray], Tuple[float, float, float, float]) -> float
        if image_bgr is None or image_bgr.ndim != 3:
            return 0.5
        h, w = image_bgr.shape[0], image_bgr.shape[1]
        x1 = max(0, min(w - 1, int(bbox[0] * w)))
        y1 = max(0, min(h - 1, int(bbox[1] * h)))
        x2 = max(x1 + 1, min(w, int(bbox[2] * w)))
        y2 = max(y1 + 1, min(h, int(bbox[3] * h)))
        crop = image_bgr[y1:y2, x1:x2]
        if crop.size == 0:
            return 0.5
        gray = 0.114 * crop[:, :, 0] + 0.587 * crop[:, :, 1] + 0.299 * crop[:, :, 2]
        # Internal darkness + standard deviation (roughness/shadow depth indicator)
        darkness = max(0.0, min(1.0, (140.0 - float(np.mean(gray))) / 120.0))
        contrast = max(0.0, min(1.0, float(np.std(gray)) / 64.0))
        return 0.6 * darkness + 0.4 * contrast

    def estimate(self, bbox, image_bgr=None, imu_accel_z_peak_g=None):
        # type: (Tuple[float, float, float, float], Optional[np.ndarray], Optional[float]) -> SeverityEstimate
        x1, y1, x2, y2 = [float(v) for v in bbox]
        bw = max(0.0, x2 - x1)
        bh = max(0.0, y2 - y1)
        if bw <= 0.0 or bh <= 0.0:
            return SeverityEstimate("unknown", None, "uncalibrated_visual")

        if self.h_road_plane is not None:
            corners = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
            world_pts = [self._project_point(self.h_road_plane, px, py) for px, py in corners]
            area_m2 = self._polygon_area(world_pts)
            # Normalize ~0.5 m^2 -> ~0.75 score
            area_score = max(0.0, min(1.0, area_m2 / 0.65))
            if imu_accel_z_peak_g is not None:
                shock_delta = abs(float(imu_accel_z_peak_g) - 1.0)
                shock_score = max(0.0, min(1.0, shock_delta / 1.5))
                fused = max(0.0, min(1.0, 0.65 * area_score + 0.35 * shock_score))
                return SeverityEstimate(
                    estimated_visual_severity=self._score_to_level(fused),
                    severity_score=round(fused, 4),
                    severity_basis="sensor_fused",
                    area_m2=round(area_m2, 4),
                )
            return SeverityEstimate(
                estimated_visual_severity=self._score_to_level(area_score),
                severity_score=round(area_score, 4),
                severity_basis="calibrated_area",
                area_m2=round(area_m2, 4),
            )

        # Uncalibrated visual heuristic: perspective-adjusted footprint + internal patch texture
        area_norm = bw * bh
        # Objects higher in image (smaller y_bottom) are farther away; adjust perspective weight gently
        y_bottom = max(0.15, min(1.0, y2))
        perspective_weight = min(2.5, 0.7 / y_bottom)
        perspective_area = min(1.0, (area_norm * perspective_weight) / 0.08)
        texture = self._visual_texture_factor(image_bgr, (x1, y1, x2, y2))
        score = max(0.0, min(1.0, 0.55 * perspective_area + 0.45 * texture))
        return SeverityEstimate(
            estimated_visual_severity=self._score_to_level(score),
            severity_score=round(score, 4),
            severity_basis="uncalibrated_visual",
            area_m2=None,
        )


class ValidatedDetection(object):
    """Validation outcome for a tracked detection."""

    def __init__(
        self,
        track_id,
        class_name,
        confidence,
        bbox_x1,
        bbox_y1,
        bbox_x2,
        bbox_y2,
        frame_width,
        frame_height,
        detection_status,
        severity,
        reason="",
    ):
        # type: (int, str, float, float, float, float, float, int, int, str, SeverityEstimate, str) -> None
        self.track_id = track_id
        self.class_name = class_name
        self.confidence = confidence
        self.bbox_x1 = bbox_x1
        self.bbox_y1 = bbox_y1
        self.bbox_x2 = bbox_x2
        self.bbox_y2 = bbox_y2
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.detection_status = detection_status
        self.severity = severity
        self.reason = reason


class _CooldownRecord(object):
    def __init__(self, track_id, class_name, bbox, emitted_monotonic_ns):
        # type: (int, str, Tuple[float, float, float, float], int) -> None
        self.track_id = track_id
        self.class_name = class_name
        self.bbox = bbox
        self.emitted_monotonic_ns = emitted_monotonic_ns


class DetectionValidator(object):
    """Filters, deduplicates (NMS + temporal N-of-M + cooldown), and scores severity."""

    def __init__(
        self,
        min_confidence=0.45,
        nms_iou_threshold=0.45,
        min_consecutive_frames=3,
        confirmation_window_frames=5,
        cooldown_seconds=5.0,
        cooldown_iou_threshold=0.30,
        cooldown_centroid_distance_norm=0.15,
        reject_blurry_frames=False,
        severity_estimator=None,
    ):
        # type: (float, float, int, int, float, float, float, bool, Optional[SeverityEstimator]) -> None
        self.min_confidence = float(min_confidence)
        self.nms_iou_threshold = float(nms_iou_threshold)
        self.min_consecutive_frames = int(min_consecutive_frames)
        self.confirmation_window_frames = int(confirmation_window_frames)
        self.cooldown_ns = int(float(cooldown_seconds) * 1000000000)
        self.cooldown_iou_threshold = float(cooldown_iou_threshold)
        self.cooldown_centroid_distance_norm = float(cooldown_centroid_distance_norm)
        self.reject_blurry_frames = bool(reject_blurry_frames)
        self.severity_estimator = severity_estimator or SeverityEstimator()
        self._recent_emissions = []  # type: List[_CooldownRecord]

    def apply_nms(self, candidates):
        # type: (List[DetectionCandidate]) -> List[DetectionCandidate]
        """Confidence filter + class-aware Non-Maximum Suppression."""
        filtered = [c for c in candidates if c.confidence >= self.min_confidence]
        filtered.sort(key=lambda c: c.confidence, reverse=True)
        kept = []  # type: List[DetectionCandidate]
        for cand in filtered:
            c_box = (cand.bbox_x1, cand.bbox_y1, cand.bbox_x2, cand.bbox_y2)
            suppress = False
            for prev in kept:
                if prev.class_name != cand.class_name:
                    continue
                p_box = (prev.bbox_x1, prev.bbox_y1, prev.bbox_x2, prev.bbox_y2)
                if compute_iou(c_box, p_box) >= self.nms_iou_threshold:
                    suppress = True
                    break
            if not suppress:
                kept.append(cand)
        return kept

    def _prune_cooldowns(self, now_ns):
        # type: (int) -> None
        if self.cooldown_ns <= 0:
            self._recent_emissions = []
            return
        self._recent_emissions = [
            rec for rec in self._recent_emissions if (now_ns - rec.emitted_monotonic_ns) <= self.cooldown_ns
        ]

    def _is_in_cooldown(self, track, now_ns):
        # type: (TrackedDetection, int) -> bool
        if self.cooldown_ns <= 0:
            return False
        if track.last_emitted_monotonic_ns is not None:
            if (now_ns - track.last_emitted_monotonic_ns) <= self.cooldown_ns:
                return True
        for rec in self._recent_emissions:
            if rec.class_name != track.class_name:
                continue
            if rec.track_id == track.track_id:
                return True
            if compute_iou(rec.bbox, track.bbox) >= self.cooldown_iou_threshold:
                return True
            if rec.emitted_monotonic_ns == now_ns:
                continue
            if centroid_distance(rec.bbox, track.bbox) <= self.cooldown_centroid_distance_norm:
                return True
        return False

    def validate_tracks(
        self,
        tracks,
        image_bgr=None,
        is_blurry=False,
        imu_accel_z_peak_g=None,
        now_monotonic_ns=0,
    ):
        # type: (List[TrackedDetection], Optional[np.ndarray], bool, Optional[float], int) -> List[ValidatedDetection]
        """Evaluate tracked detections for confirmation vs suppression vs rejection."""
        now_ns = int(now_monotonic_ns or monotonic_ns())
        self._prune_cooldowns(now_ns)
        results = []  # type: List[ValidatedDetection]

        for track in tracks:
            severity = self.severity_estimator.estimate(
                bbox=track.bbox,
                image_bgr=image_bgr,
                imu_accel_z_peak_g=imu_accel_z_peak_g,
            )

            if self.reject_blurry_frames and is_blurry:
                results.append(
                    ValidatedDetection(
                        track_id=track.track_id,
                        class_name=track.class_name,
                        confidence=track.confidence,
                        bbox_x1=track.bbox_x1,
                        bbox_y1=track.bbox_y1,
                        bbox_x2=track.bbox_x2,
                        bbox_y2=track.bbox_y2,
                        frame_width=track.frame_width,
                        frame_height=track.frame_height,
                        detection_status="rejected",
                        severity=severity,
                        reason="frame_blurry",
                    )
                )
                continue

            if track.confidence < self.min_confidence:
                results.append(
                    ValidatedDetection(
                        track_id=track.track_id,
                        class_name=track.class_name,
                        confidence=track.confidence,
                        bbox_x1=track.bbox_x1,
                        bbox_y1=track.bbox_y1,
                        bbox_x2=track.bbox_x2,
                        bbox_y2=track.bbox_y2,
                        frame_width=track.frame_width,
                        frame_height=track.frame_height,
                        detection_status="rejected",
                        severity=severity,
                        reason="below_min_confidence",
                    )
                )
                continue

            hits_in_win = track.hits_in_window(self.confirmation_window_frames)
            if hits_in_win < self.min_consecutive_frames:
                results.append(
                    ValidatedDetection(
                        track_id=track.track_id,
                        class_name=track.class_name,
                        confidence=track.confidence,
                        bbox_x1=track.bbox_x1,
                        bbox_y1=track.bbox_y1,
                        bbox_x2=track.bbox_x2,
                        bbox_y2=track.bbox_y2,
                        frame_width=track.frame_width,
                        frame_height=track.frame_height,
                        detection_status="candidate",
                        severity=severity,
                        reason="awaiting_temporal_confirmation",
                    )
                )
                continue

            if self._is_in_cooldown(track, now_ns):
                results.append(
                    ValidatedDetection(
                        track_id=track.track_id,
                        class_name=track.class_name,
                        confidence=track.confidence,
                        bbox_x1=track.bbox_x1,
                        bbox_y1=track.bbox_y1,
                        bbox_x2=track.bbox_x2,
                        bbox_y2=track.bbox_y2,
                        frame_width=track.frame_width,
                        frame_height=track.frame_height,
                        detection_status="duplicate_suppressed",
                        severity=severity,
                        reason="cooldown_active",
                    )
                )
                continue

            track.emitted_count += 1
            track.last_emitted_monotonic_ns = now_ns
            self._recent_emissions.append(
                _CooldownRecord(
                    track_id=track.track_id,
                    class_name=track.class_name,
                    bbox=track.bbox,
                    emitted_monotonic_ns=now_ns,
                )
            )
            results.append(
                ValidatedDetection(
                    track_id=track.track_id,
                    class_name=track.class_name,
                    confidence=track.confidence,
                    bbox_x1=track.bbox_x1,
                    bbox_y1=track.bbox_y1,
                    bbox_x2=track.bbox_x2,
                    bbox_y2=track.bbox_y2,
                    frame_width=track.frame_width,
                    frame_height=track.frame_height,
                    detection_status="confirmed",
                    severity=severity,
                    reason="confirmed",
                )
            )

        return results
