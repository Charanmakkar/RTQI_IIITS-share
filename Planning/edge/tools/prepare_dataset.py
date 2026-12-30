#!/usr/bin/env python3
"""Dataset preparation: frame extraction, YOLO label validation, and sequence-grouped leak-free split."""

import argparse
import hashlib
import json
import os
import random
import shutil
import sys
from typing import Any, Dict, List, Optional, Tuple


def verify_yolo_label_file(label_path, num_classes=1):
    # type: (str, int) -> Tuple[bool, List[str]]
    """Validate normalized YOLO label lines: <class_id> <cx> <cy> <w> <h>."""
    errors = []  # type: List[str]
    if not os.path.exists(label_path):
        return False, ["Missing label file: {}".format(label_path)]
    with open(label_path, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]
    for line_no, line in enumerate(lines, start=1):
        parts = line.split()
        if len(parts) != 5:
            errors.append("Line {}: expected 5 columns, got {}".format(line_no, len(parts)))
            continue
        try:
            cls_id = int(parts[0])
            cx, cy, bw, bh = [float(v) for v in parts[1:]]
        except ValueError:
            errors.append("Line {}: non-numeric token".format(line_no))
            continue
        if not (0 <= cls_id < num_classes):
            errors.append("Line {}: class_id {} out of range [0, {})".format(line_no, cls_id, num_classes))
        if not (0.0 <= cx <= 1.0 and 0.0 <= cy <= 1.0 and 0.0 < bw <= 1.0 and 0.0 < bh <= 1.0):
            errors.append("Line {}: normalized coordinates out of bounds".format(line_no))
    return len(errors) == 0, errors


def infer_sequence_id(filename, explicit_sequence=None):
    # type: (str, Optional[str]) -> str
    """Derive recording/sequence group ID so adjacent frames never split across train/val/test."""
    if explicit_sequence:
        return str(explicit_sequence)
    stem = os.path.splitext(os.path.basename(filename))[0]
    for sep in ("_frame_", "__", "-f", "_"):
        if sep in stem:
            return stem.split(sep, 1)[0]
    return stem


def sequence_grouped_split(records, train_ratio=0.7, val_ratio=0.2, test_ratio=0.1, seed=42):
    # type: (List[Dict[str, Any]], float, float, float, int) -> Dict[str, List[Dict[str, Any]]]
    """Split dataset items grouped by sequence_id to prevent temporal leakage across splits."""
    total_ratio = train_ratio + val_ratio + test_ratio
    if abs(total_ratio - 1.0) > 1e-6:
        raise ValueError("Split ratios must sum to 1.0")

    grouped = {}  # type: Dict[str, List[Dict[str, Any]]]
    for rec in records:
        seq = str(rec.get("sequence_id") or infer_sequence_id(rec.get("image_path", "")))
        grouped.setdefault(seq, []).append(rec)

    sequences = sorted(grouped.keys())
    rng = random.Random(int(seed))
    rng.shuffle(sequences)

    total_items = sum(len(grouped[s]) for s in sequences)
    target_train = total_items * train_ratio
    target_val = total_items * val_ratio

    splits = {"train": [], "val": [], "test": []}  # type: Dict[str, List[Dict[str, Any]]]
    train_count = 0
    val_count = 0

    for seq in sequences:
        items = grouped[seq]
        if train_count < target_train or not splits["train"]:
            splits["train"].extend(items)
            train_count += len(items)
        elif val_count < target_val or (len(sequences) >= 3 and not splits["val"]):
            splits["val"].extend(items)
            val_count += len(items)
        else:
            splits["test"].extend(items)

    return splits


def extract_video_frames(video_path, output_dir, sequence_id, every_n_frames=5, max_frames=None):
    # type: (str, str, str, int, Optional[int]) -> List[str]
    """Extract frames from a road recording video using lazy OpenCV import."""
    import cv2  # type: ignore

    os.makedirs(output_dir, exist_ok=True)
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError("Unable to open video: {}".format(video_path))
    saved = []  # type: List[str]
    idx = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                break
            if idx % max(1, int(every_n_frames)) == 0:
                out_name = "{}_frame_{:06d}.jpg".format(sequence_id, idx)
                out_path = os.path.join(output_dir, out_name)
                cv2.imwrite(out_path, frame)
                saved.append(out_path)
                if max_frames is not None and len(saved) >= int(max_frames):
                    break
            idx += 1
    finally:
        cap.release()
    return saved


def prepare_dataset_directory(images_dir, labels_dir, output_dir, num_classes=1, seed=42):
    # type: (str, str, str, int, int) -> Dict[str, Any]
    """Validate image/label pairs and emit leak-free sequence-grouped split manifests."""
    supported = (".jpg", ".jpeg", ".png")
    records = []  # type: List[Dict[str, Any]]
    invalid = []  # type: List[Dict[str, Any]]

    for fname in sorted(os.listdir(images_dir)):
        if not fname.lower().endswith(supported):
            continue
        stem = os.path.splitext(fname)[0]
        img_path = os.path.join(images_dir, fname)
        lbl_path = os.path.join(labels_dir, "{}.txt".format(stem))
        ok, errs = verify_yolo_label_file(lbl_path, num_classes=num_classes)
        if not ok:
            invalid.append({"image": fname, "errors": errs})
            continue
        records.append(
            {
                "image_path": img_path,
                "label_path": lbl_path,
                "sequence_id": infer_sequence_id(fname),
            }
        )

    splits = sequence_grouped_split(records, seed=seed)
    os.makedirs(output_dir, exist_ok=True)
    for split_name, items in splits.items():
        img_out = os.path.join(output_dir, split_name, "images")
        lbl_out = os.path.join(output_dir, split_name, "labels")
        os.makedirs(img_out, exist_ok=True)
        os.makedirs(lbl_out, exist_ok=True)
        for item in items:
            shutil.copy2(item["image_path"], os.path.join(img_out, os.path.basename(item["image_path"])))
            shutil.copy2(item["label_path"], os.path.join(lbl_out, os.path.basename(item["label_path"])))

    manifest = {
        "total_valid": len(records),
        "total_invalid": len(invalid),
        "invalid_details": invalid,
        "counts": {k: len(v) for k, v in splits.items()},
        "sequences": {
            k: sorted(list({item["sequence_id"] for item in v})) for k, v in splits.items()
        },
    }
    with open(os.path.join(output_dir, "split_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    return manifest


def main(argv=None):
    # type: (Optional[List[str]]) -> int
    parser = argparse.ArgumentParser(description="Prepare sequence-grouped pothole YOLO dataset")
    parser.add_argument("--images-dir", required=True)
    parser.add_argument("--labels-dir", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--num-classes", type=int, default=1)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)

    summary = prepare_dataset_directory(
        images_dir=args.images_dir,
        labels_dir=args.labels_dir,
        output_dir=args.output_dir,
        num_classes=args.num_classes,
        seed=args.seed,
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
