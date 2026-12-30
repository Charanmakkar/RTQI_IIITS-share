"""Evidence capture, SHA-256 verification, privacy blur hook, and completed-only FIFO pruning."""

import hashlib
import json
import logging
import os
import shutil
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from rtqi_edge import new_uuid, utc_now, utc_now_iso

logger = logging.getLogger("rtqi_edge.evidence_manager")


class EvidenceArtifact(object):
    """Metadata for a single saved evidence image variant."""

    def __init__(
        self,
        evidence_id,
        event_id,
        variant,
        file_path,
        file_name,
        mime_type,
        file_size_bytes,
        sha256_checksum,
        width_px,
        height_px,
        metadata_json,
        created_at_utc,
    ):
        # type: (str, str, str, str, str, str, int, str, int, int, str, str) -> None
        self.evidence_id = evidence_id
        self.event_id = event_id
        self.variant = variant
        self.file_path = file_path
        self.file_name = file_name
        self.mime_type = mime_type
        self.file_size_bytes = int(file_size_bytes)
        self.sha256_checksum = sha256_checksum
        self.width_px = int(width_px)
        self.height_px = int(height_px)
        self.metadata_json = metadata_json
        self.created_at_utc = created_at_utc

    def to_db_row(self):
        # type: () -> Dict[str, Any]
        return {
            "evidence_id": self.evidence_id,
            "event_id": self.event_id,
            "variant": self.variant,
            "file_path": self.file_path,
            "file_name": self.file_name,
            "mime_type": self.mime_type,
            "file_size_bytes": self.file_size_bytes,
            "sha256_checksum": self.sha256_checksum,
            "width_px": self.width_px,
            "height_px": self.height_px,
            "metadata_json": self.metadata_json,
            "upload_status": "pending",
            "retry_count": 0,
            "next_retry_at_utc": None,
            "last_error": None,
            "created_at_utc": self.created_at_utc,
            "uploaded_at_utc": None,
        }


class EvidenceManager(object):
    """Creates immutable original + derivative evidence images and enforces safe FIFO pruning."""

    def __init__(
        self,
        storage_dir="./data/evidence",
        jpeg_quality_original=95,
        jpeg_quality_annotated=85,
        jpeg_quality_thumbnail=75,
        thumbnail_size=(320, 180),
        privacy_blur_enabled=False,
        privacy_blur_top_fraction=0.30,
        privacy_blur_fn=None,
        max_storage_mb=1024.0,
        high_watermark_pct=80.0,
    ):
        # type: (str, int, int, int, Tuple[int, int], bool, float, Optional[Callable[[Image.Image], Image.Image]], float, float) -> None
        self.storage_dir = os.path.abspath(storage_dir)
        self.jpeg_quality_original = int(jpeg_quality_original)
        self.jpeg_quality_annotated = int(jpeg_quality_annotated)
        self.jpeg_quality_thumbnail = int(jpeg_quality_thumbnail)
        self.thumbnail_size = (int(thumbnail_size[0]), int(thumbnail_size[1]))
        self.privacy_blur_enabled = bool(privacy_blur_enabled)
        self.privacy_blur_top_fraction = float(privacy_blur_top_fraction)
        self._privacy_blur_fn = privacy_blur_fn
        self.max_storage_mb = float(max_storage_mb)
        self.high_watermark_pct = float(high_watermark_pct)
        os.makedirs(self.storage_dir, exist_ok=True)

    @staticmethod
    def compute_sha256(file_path):
        # type: (str) -> str
        hasher = hashlib.sha256()
        with open(file_path, "rb") as f:
            while True:
                chunk = f.read(65536)
                if not chunk:
                    break
                hasher.update(chunk)
        return hasher.hexdigest()

    def _apply_privacy_blur(self, pil_img):
        # type: (Image.Image) -> Image.Image
        if not self.privacy_blur_enabled:
            return pil_img
        if self._privacy_blur_fn is not None:
            return self._privacy_blur_fn(pil_img)
        # Default privacy blur: blur the upper horizon band (bystanders/plates ahead) while leaving road intact
        out = pil_img.copy()
        w, h = out.size
        band_h = max(1, min(h, int(round(h * max(0.05, min(0.6, self.privacy_blur_top_fraction))))))
        region = out.crop((0, 0, w, band_h)).filter(ImageFilter.GaussianBlur(radius=8))
        out.paste(region, (0, 0))
        return out

    @staticmethod
    def _draw_annotation(pil_img, bbox_norm, label_text):
        # type: (Image.Image, Tuple[float, float, float, float], str) -> Image.Image
        annotated = pil_img.copy()
        draw = ImageDraw.Draw(annotated)
        w, h = annotated.size
        x1 = max(0, min(w - 1, int(round(bbox_norm[0] * w))))
        y1 = max(0, min(h - 1, int(round(bbox_norm[1] * h))))
        x2 = max(x1 + 1, min(w - 1, int(round(bbox_norm[2] * w))))
        y2 = max(y1 + 1, min(h - 1, int(round(bbox_norm[3] * h))))
        draw.rectangle([x1, y1, x2, y2], outline=(255, 64, 32), width=3)
        text_y = max(0, y1 - 16)
        draw.rectangle([x1, text_y, min(w, x1 + max(120, len(label_text) * 7)), text_y + 15], fill=(255, 64, 32))
        draw.text((x1 + 3, text_y + 2), label_text, fill=(255, 255, 255))
        return annotated

    def capture_evidence_bundle(
        self,
        event_id,
        image_bgr,
        bbox_norm,
        label_text,
        metadata,
    ):
        # type: (str, np.ndarray, Tuple[float, float, float, float], str, Dict[str, Any]) -> List[EvidenceArtifact]
        """Save immutable original, annotated copy, thumbnail, and JSON sidecar."""
        if image_bgr is None or image_bgr.ndim != 3:
            raise ValueError("Invalid BGR frame for evidence capture")

        now_dt = utc_now()
        now_iso = utc_now_iso()
        event_dir = os.path.join(
            self.storage_dir,
            "{:04d}".format(now_dt.year),
            "{:02d}".format(now_dt.month),
            "{:02d}".format(now_dt.day),
            event_id,
        )
        os.makedirs(event_dir, exist_ok=True)

        # Convert BGR -> RGB without mutating input array
        rgb = image_bgr[:, :, ::-1].copy()
        original_pil = Image.fromarray(rgb, mode="RGB")

        annotated_base = self._apply_privacy_blur(original_pil)
        annotated_pil = self._draw_annotation(annotated_base, bbox_norm, label_text)

        thumb_pil = annotated_pil.copy()
        thumb_pil.thumbnail(self.thumbnail_size, Image.BILINEAR)

        variants = (
            ("original", original_pil, self.jpeg_quality_original),
            ("annotated", annotated_pil, self.jpeg_quality_annotated),
            ("thumbnail", thumb_pil, self.jpeg_quality_thumbnail),
        )

        # Write sidecar JSON metadata
        sidecar_path = os.path.join(event_dir, "{}_metadata.json".format(event_id))
        sidecar_payload = dict(metadata)
        sidecar_payload["event_id"] = event_id
        sidecar_payload["captured_evidence_at_utc"] = now_iso
        sidecar_payload["privacy_blur_applied_to_derivatives"] = self.privacy_blur_enabled
        with open(sidecar_path, "w", encoding="utf-8") as sf:
            json.dump(sidecar_payload, sf, indent=2, sort_keys=True)

        artifacts = []  # type: List[EvidenceArtifact]
        for variant_name, pil_obj, quality in variants:
            ev_id = new_uuid()
            file_name = "{}_{}.jpg".format(ev_id, variant_name)
            file_path = os.path.join(event_dir, file_name)
            pil_obj.save(file_path, format="JPEG", quality=quality, optimize=True)
            checksum = self.compute_sha256(file_path)
            size_bytes = os.path.getsize(file_path)
            w_px, h_px = pil_obj.size

            var_meta = dict(sidecar_payload)
            var_meta["evidence_id"] = ev_id
            var_meta["variant"] = variant_name
            var_meta["sha256_checksum"] = checksum
            var_meta["is_immutable"] = (variant_name == "original")

            artifacts.append(
                EvidenceArtifact(
                    evidence_id=ev_id,
                    event_id=event_id,
                    variant=variant_name,
                    file_path=file_path,
                    file_name=file_name,
                    mime_type="image/jpeg",
                    file_size_bytes=size_bytes,
                    sha256_checksum=checksum,
                    width_px=w_px,
                    height_px=h_px,
                    metadata_json=json.dumps(var_meta, sort_keys=True),
                    created_at_utc=now_iso,
                )
            )

        return artifacts

    def get_storage_usage_bytes(self):
        # type: () -> int
        total = 0
        if not os.path.exists(self.storage_dir):
            return 0
        for root, _dirs, files in os.walk(self.storage_dir):
            for fname in files:
                fpath = os.path.join(root, fname)
                try:
                    total += os.path.getsize(fpath)
                except OSError:
                    pass
        return total

    def prune_completed_if_needed(self, db_manager):
        # type: (Any) -> Dict[str, int]
        """Prune ONLY completed evidence files belonging to completed events in FIFO order."""
        max_bytes = int(self.max_storage_mb * 1024 * 1024)
        threshold_bytes = int(max_bytes * (self.high_watermark_pct / 100.0))
        current_bytes = self.get_storage_usage_bytes()

        disk_total_bytes = 0
        disk_used_bytes = 0
        disk_pct = 0.0
        try:
            usage = shutil.disk_usage(self.storage_dir)
            disk_total_bytes = int(usage.total)
            disk_used_bytes = int(usage.used)
            if disk_total_bytes > 0:
                disk_pct = (float(disk_used_bytes) / float(disk_total_bytes)) * 100.0
        except OSError:
            pass

        if current_bytes <= threshold_bytes and disk_pct < self.high_watermark_pct:
            return {"pruned_files": 0, "freed_bytes": 0}

        prunable = db_manager.get_prunable_completed_evidence()
        pruned_files = 0
        freed_bytes = 0
        target_bytes = int(max_bytes * max(0.5, (self.high_watermark_pct - 10.0) / 100.0))

        for row in prunable:
            if current_bytes <= target_bytes and disk_pct < self.high_watermark_pct:
                break
            fpath = row.get("file_path")
            if fpath and os.path.exists(fpath):
                try:
                    fsize = os.path.getsize(fpath)
                    os.remove(fpath)
                    current_bytes = max(0, current_bytes - fsize)
                    if disk_total_bytes > 0:
                        disk_used_bytes = max(0, disk_used_bytes - fsize)
                        disk_pct = (float(disk_used_bytes) / float(disk_total_bytes)) * 100.0
                    freed_bytes += fsize
                    pruned_files += 1

                    # Clean up sidecar metadata and empty event directory once all images are pruned
                    parent = os.path.dirname(fpath)
                    if os.path.isdir(parent):
                        remaining = os.listdir(parent)
                        event_id = row.get("event_id")
                        sidecar_name = "{}_metadata.json".format(event_id) if event_id else None
                        if sidecar_name and remaining == [sidecar_name]:
                            sidecar_path = os.path.join(parent, sidecar_name)
                            try:
                                ssize = os.path.getsize(sidecar_path)
                            except OSError:
                                ssize = 0
                            os.remove(sidecar_path)
                            current_bytes = max(0, current_bytes - ssize)
                            if disk_total_bytes > 0:
                                disk_used_bytes = max(0, disk_used_bytes - ssize)
                                disk_pct = (float(disk_used_bytes) / float(disk_total_bytes)) * 100.0
                            freed_bytes += ssize
                            remaining = os.listdir(parent)
                        if not remaining:
                            os.rmdir(parent)
                except OSError as exc:
                    logger.warning("Failed pruning completed evidence %s: %s", fpath, exc)

        if pruned_files:
            logger.info("FIFO pruned %d completed evidence files (%d bytes)", pruned_files, freed_bytes)
        return {"pruned_files": pruned_files, "freed_bytes": freed_bytes}
