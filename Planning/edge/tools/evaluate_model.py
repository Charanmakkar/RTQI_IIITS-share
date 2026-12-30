#!/usr/bin/env python3
"""Repeatable AI model evaluation computing Precision, Recall, F1, mAP@50, mAP@50:95, confusion matrix, FPS, latency."""

import argparse
import json
import sys
from typing import Any, Dict, List, Optional, Tuple


def bbox_iou(box_a, box_b):
    # type: (List[float], List[float]) -> float
    ax1, ay1, ax2, ay2 = [float(v) for v in box_a]
    bx1, by1, bx2, by2 = [float(v) for v in box_b]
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


def _compute_ap(recalls, precisions):
    # type: (List[float], List[float]) -> float
    if not recalls:
        return 0.0
    mrec = [0.0] + recalls + [1.0]
    mpre = [0.0] + precisions + [0.0]
    for idx in range(len(mpre) - 2, -1, -1):
        mpre[idx] = max(mpre[idx], mpre[idx + 1])
    ap = 0.0
    for idx in range(1, len(mrec)):
        if mrec[idx] != mrec[idx - 1]:
            ap += (mrec[idx] - mrec[idx - 1]) * mpre[idx]
    return ap


def _ap_at_iou(predictions, ground_truths, iou_threshold):
    # type: (List[Dict[str, Any]], List[Dict[str, Any]], float) -> Tuple[float, int, int, int]
    gt_by_image = {}  # type: Dict[str, List[Dict[str, Any]]]
    for gt in ground_truths:
        img_id = str(gt["image_id"])
        gt_by_image.setdefault(img_id, []).append({"bbox": gt["bbox"], "matched": False})

    sorted_preds = sorted(predictions, key=lambda p: float(p["confidence"]), reverse=True)
    tp_flags = []  # type: List[int]
    fp_flags = []  # type: List[int]

    for pred in sorted_preds:
        img_id = str(pred["image_id"])
        candidates = gt_by_image.get(img_id, [])
        best_iou = 0.0
        best_gt = None
        for gt in candidates:
            if gt["matched"]:
                continue
            iou = bbox_iou(pred["bbox"], gt["bbox"])
            if iou > best_iou:
                best_iou = iou
                best_gt = gt
        if best_gt is not None and best_iou >= iou_threshold:
            best_gt["matched"] = True
            tp_flags.append(1)
            fp_flags.append(0)
        else:
            tp_flags.append(0)
            fp_flags.append(1)

    total_gt = len(ground_truths)
    tp_cum = 0
    fp_cum = 0
    recalls = []  # type: List[float]
    precisions = []  # type: List[float]
    for tp, fp in zip(tp_flags, fp_flags):
        tp_cum += tp
        fp_cum += fp
        recalls.append(tp_cum / float(total_gt) if total_gt > 0 else 0.0)
        precisions.append(tp_cum / float(tp_cum + fp_cum) if (tp_cum + fp_cum) > 0 else 0.0)

    ap = _compute_ap(recalls, precisions)
    fn_total = max(0, total_gt - tp_cum)
    return ap, tp_cum, fp_cum, fn_total


def evaluate_predictions(predictions, ground_truths, latencies_ms=None, conf_threshold=0.25):
    # type: (List[Dict[str, Any]], List[Dict[str, Any]], Optional[List[float]], float) -> Dict[str, Any]
    """Compute P, R, F1, mAP@50, mAP@50:95, confusion counts, FPS, and latency."""
    filtered_preds = [p for p in predictions if float(p.get("confidence", 0.0)) >= conf_threshold]

    ap50, tp, fp, fn = _ap_at_iou(filtered_preds, ground_truths, iou_threshold=0.50)
    iou_thresholds = [0.50 + 0.05 * i for i in range(10)]
    aps = [_ap_at_iou(filtered_preds, ground_truths, iou_threshold=t)[0] for t in iou_thresholds]
    map50_95 = sum(aps) / float(len(aps))

    precision = tp / float(tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / float(tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2.0 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    avg_latency_ms = None  # type: Optional[float]
    fps = None  # type: Optional[float]
    if latencies_ms:
        avg_latency_ms = sum(float(x) for x in latencies_ms) / float(len(latencies_ms))
        if avg_latency_ms > 0:
            fps = 1000.0 / avg_latency_ms

    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "map50": round(ap50, 4),
        "map50_95": round(map50_95, 4),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "confusion_matrix": {"tp": tp, "fp": fp, "fn": fn, "tn": 0},
        "inference_latency_ms": round(avg_latency_ms, 3) if avg_latency_ms is not None else None,
        "fps": round(fps, 2) if fps is not None else None,
    }


def main(argv=None):
    # type: (Optional[List[str]]) -> int
    parser = argparse.ArgumentParser(description="Evaluate pothole detection predictions against ground truth")
    parser.add_argument("--predictions", required=True, help="JSON list of {image_id, bbox, confidence}")
    parser.add_argument("--ground-truth", required=True, help="JSON list of {image_id, bbox}")
    parser.add_argument("--conf-threshold", type=float, default=0.25)
    parser.add_argument("--output", default=None, help="Optional path to save evaluation JSON report")
    args = parser.parse_args(argv)

    with open(args.predictions, "r", encoding="utf-8") as f:
        pred_data = json.load(f)
    with open(args.ground_truth, "r", encoding="utf-8") as f:
        gt_data = json.load(f)

    if isinstance(pred_data, dict):
        preds = pred_data.get("predictions", [])
        latencies = pred_data.get("latencies_ms", None)
    else:
        preds = pred_data
        latencies = None

    report = evaluate_predictions(preds, gt_data, latencies_ms=latencies, conf_threshold=args.conf_threshold)
    text = json.dumps(report, indent=2)
    print(text)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
