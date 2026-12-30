"""Multi-frame detection tracker using IoU and normalized centroid distance."""

from collections import deque
import math
from typing import Deque, Dict, List, Optional, Tuple

from rtqi_edge import monotonic_ns
from rtqi_edge.ai_inference import DetectionCandidate


def compute_iou(box_a, box_b):
    # type: (Tuple[float, float, float, float], Tuple[float, float, float, float]) -> float
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    ix1 = max(ax1, bx1)
    iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)
    iw = max(0.0, ix2 - ix1)
    ih = max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    return inter / union if union > 0.0 else 0.0


def centroid_distance(box_a, box_b):
    # type: (Tuple[float, float, float, float], Tuple[float, float, float, float]) -> float
    acx = (box_a[0] + box_a[2]) * 0.5
    acy = (box_a[1] + box_a[3]) * 0.5
    bcx = (box_b[0] + box_b[2]) * 0.5
    bcy = (box_b[1] + box_b[3]) * 0.5
    return math.hypot(acx - bcx, acy - bcy)


class TrackedDetection(object):
    """Lifecycle state for an object tracked across consecutive video frames."""

    def __init__(self, track_id, candidate, frame_id, window_size=10, seen_monotonic_ns=0):
        # type: (int, DetectionCandidate, int, int, int) -> None
        self.track_id = int(track_id)
        self.class_name = candidate.class_name
        self.confidence = candidate.confidence
        self.bbox_x1 = candidate.bbox_x1
        self.bbox_y1 = candidate.bbox_y1
        self.bbox_x2 = candidate.bbox_x2
        self.bbox_y2 = candidate.bbox_y2
        self.frame_width = candidate.frame_width
        self.frame_height = candidate.frame_height

        self.hits = 1
        self.consecutive_hits = 1
        self.missed_frames = 0
        self.last_frame_id = int(frame_id)
        self.hit_window = deque([True], maxlen=max(1, int(window_size)))  # type: Deque[bool]
        ts = int(seen_monotonic_ns or monotonic_ns())
        self.first_seen_monotonic_ns = ts
        self.last_seen_monotonic_ns = ts
        self.emitted_count = 0
        self.last_emitted_monotonic_ns = None  # type: Optional[int]

    @property
    def bbox(self):
        # type: () -> Tuple[float, float, float, float]
        return (self.bbox_x1, self.bbox_y1, self.bbox_x2, self.bbox_y2)

    def update_match(self, candidate, frame_id, seen_monotonic_ns=0):
        # type: (DetectionCandidate, int, int) -> None
        self.confidence = candidate.confidence
        self.bbox_x1 = candidate.bbox_x1
        self.bbox_y1 = candidate.bbox_y1
        self.bbox_x2 = candidate.bbox_x2
        self.bbox_y2 = candidate.bbox_y2
        self.frame_width = candidate.frame_width
        self.frame_height = candidate.frame_height
        self.hits += 1
        self.consecutive_hits += 1
        self.missed_frames = 0
        self.last_frame_id = int(frame_id)
        self.hit_window.append(True)
        self.last_seen_monotonic_ns = int(seen_monotonic_ns or monotonic_ns())

    def mark_missed(self):
        # type: () -> None
        self.consecutive_hits = 0
        self.missed_frames += 1
        self.hit_window.append(False)

    def hits_in_window(self, window_n):
        # type: (int) -> int
        items = list(self.hit_window)[-int(window_n):]
        return sum(1 for hit in items if hit)


class DetectionTracker(object):
    """Associates per-frame detection candidates into persistent track IDs."""

    def __init__(
        self,
        iou_threshold=0.25,
        max_centroid_distance_norm=0.25,
        max_missed_frames=5,
        window_size=10,
    ):
        # type: (float, float, int, int) -> None
        self.iou_threshold = float(iou_threshold)
        self.max_centroid_distance_norm = float(max_centroid_distance_norm)
        self.max_missed_frames = int(max_missed_frames)
        self.window_size = int(window_size)
        self._next_track_id = 1
        self._tracks = {}  # type: Dict[int, TrackedDetection]

    def update(self, candidates, frame_id, frame_monotonic_ns=0):
        # type: (List[DetectionCandidate], int, int) -> List[TrackedDetection]
        """Match candidates to active tracks, return tracks updated on this frame."""
        ts = int(frame_monotonic_ns or monotonic_ns())
        matched_track_ids = set()
        matched_cand_indices = set()
        updated_tracks = []  # type: List[TrackedDetection]

        # Build scored pairs for greedy matching
        pairs = []  # type: List[Tuple[float, int, int]]
        for track_id, track in self._tracks.items():
            for idx, cand in enumerate(candidates):
                if cand.class_name != track.class_name:
                    continue
                c_box = (cand.bbox_x1, cand.bbox_y1, cand.bbox_x2, cand.bbox_y2)
                iou = compute_iou(track.bbox, c_box)
                dist = centroid_distance(track.bbox, c_box)
                if iou >= self.iou_threshold or dist <= self.max_centroid_distance_norm:
                    score = iou + max(0.0, 1.0 - dist) * 0.5
                    pairs.append((score, track_id, idx))

        pairs.sort(key=lambda item: item[0], reverse=True)

        for _score, track_id, cand_idx in pairs:
            if track_id in matched_track_ids or cand_idx in matched_cand_indices:
                continue
            track = self._tracks[track_id]
            track.update_match(candidates[cand_idx], frame_id=frame_id, seen_monotonic_ns=ts)
            matched_track_ids.add(track_id)
            matched_cand_indices.add(cand_idx)
            updated_tracks.append(track)

        # Age unmatched tracks
        stale_ids = []
        for track_id, track in self._tracks.items():
            if track_id not in matched_track_ids:
                track.mark_missed()
                if track.missed_frames > self.max_missed_frames:
                    stale_ids.append(track_id)
        for track_id in stale_ids:
            del self._tracks[track_id]

        # Create new tracks for unmatched candidates
        for idx, cand in enumerate(candidates):
            if idx in matched_cand_indices:
                continue
            track_id = self._next_track_id
            self._next_track_id += 1
            track = TrackedDetection(
                track_id=track_id,
                candidate=cand,
                frame_id=frame_id,
                window_size=self.window_size,
                seen_monotonic_ns=ts,
            )
            self._tracks[track_id] = track
            updated_tracks.append(track)

        return updated_tracks

    def active_tracks(self):
        # type: () -> List[TrackedDetection]
        return list(self._tracks.values())
