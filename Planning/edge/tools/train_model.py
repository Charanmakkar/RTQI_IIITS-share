#!/usr/bin/env python3
"""Workstation/GPU training wrapper for YOLOv8n / YOLO11n pothole detection models."""

import argparse
import sys
from typing import Dict, List, Optional


def build_train_kwargs(data_yaml, model_weights, epochs, imgsz, batch, device, project, name):
    # type: (str, str, int, int, int, str, str, str) -> Dict[str, object]
    return {
        "data": data_yaml,
        "epochs": int(epochs),
        "imgsz": int(imgsz),
        "batch": int(batch),
        "device": device,
        "project": project,
        "name": name,
        "pretrained": True,
        "patience": 20,
        "cos_lr": True,
    }


def run_training(args):
    # type: (argparse.Namespace) -> int
    from ultralytics import YOLO  # type: ignore

    model = YOLO(args.model)
    kwargs = build_train_kwargs(
        data_yaml=args.data,
        model_weights=args.model,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        project=args.project,
        name=args.name,
    )
    if args.dry_run:
        print("Dry-run training configuration:", kwargs)
        return 0
    model.train(**kwargs)
    return 0


def parse_args(argv=None):
    # type: (Optional[List[str]]) -> argparse.Namespace
    parser = argparse.ArgumentParser(description="Train YOLOv8n/YOLO11n pothole detector on GPU workstation")
    parser.add_argument("--data", required=True, help="Path to YOLO dataset.yaml")
    parser.add_argument("--model", default="yolov8n.pt", help="Base weights (e.g., yolov8n.pt, yolo11n.pt)")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--device", default="0")
    parser.add_argument("--project", default="./runs/train")
    parser.add_argument("--name", default="pothole_yolov8n")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args(argv)


def main(argv=None):
    # type: (Optional[List[str]]) -> int
    args = parse_args(argv)
    if args.dry_run:
        print(
            build_train_kwargs(
                args.data, args.model, args.epochs, args.imgsz, args.batch, args.device, args.project, args.name
            )
        )
        return 0
    return run_training(args)


if __name__ == "__main__":
    sys.exit(main())
