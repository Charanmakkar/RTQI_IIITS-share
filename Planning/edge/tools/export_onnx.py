#!/usr/bin/env python3
"""ONNX export (opset=12), Jetson TensorRT trtexec command generator, and manifest checksum updater."""

import argparse
import hashlib
import os
import sys
from typing import List, Optional
import yaml


def compute_file_sha256(file_path):
    # type: (str) -> str
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def build_trtexec_command(onnx_path, engine_path, fp16=True, workspace_mb=512):
    # type: (str, str, bool, int) -> str
    """Generate the Jetson Nano TensorRT engine build command to execute on target hardware."""
    cmd = [
        "/usr/src/tensorrt/bin/trtexec",
        "--onnx={}".format(onnx_path),
        "--saveEngine={}".format(engine_path),
        "--workspace={}".format(int(workspace_mb)),
    ]
    if fp16:
        cmd.append("--fp16")
    return " ".join(cmd)


def update_manifest_checksum(manifest_path, artifact_path, version_tag=None):
    # type: (str, str, Optional[str]) -> str
    checksum = compute_file_sha256(artifact_path)
    data = {}
    if os.path.exists(manifest_path):
        with open(manifest_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    if version_tag:
        data["version_tag"] = version_tag
    data["sha256"] = checksum
    data["artifact_path"] = artifact_path
    with open(manifest_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, default_flow_style=False, sort_keys=False)
    return checksum


def export_to_onnx(weights_path, imgsz=640, opset=12, simplify=True):
    # type: (str, int, int, bool) -> str
    from ultralytics import YOLO  # type: ignore

    model = YOLO(weights_path)
    exported = model.export(format="onnx", imgsz=int(imgsz), opset=int(opset), simplify=bool(simplify))
    return str(exported)


def main(argv=None):
    # type: (Optional[List[str]]) -> int
    parser = argparse.ArgumentParser(description="Export YOLO weights to ONNX opset=12 and update manifest")
    parser.add_argument("--weights", default=None, help="Path to trained .pt weights")
    parser.add_argument("--onnx-path", default=None, help="Existing ONNX file path (skips ultralytics export)")
    parser.add_argument("--engine-path", default="./edge/models/yolov8n-pothole-fp16.engine")
    parser.add_argument("--manifest", default="./edge/models/model_manifest.yaml")
    parser.add_argument("--version-tag", default=None)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--opset", type=int, default=12)
    args = parser.parse_args(argv)

    onnx_path = args.onnx_path
    if args.weights and not onnx_path:
        onnx_path = export_to_onnx(args.weights, imgsz=args.imgsz, opset=args.opset)

    if onnx_path and os.path.exists(onnx_path):
        checksum = update_manifest_checksum(args.manifest, onnx_path, version_tag=args.version_tag)
        print("Updated manifest {} with SHA-256: {}".format(args.manifest, checksum))
        print("Jetson trtexec command:")
        print(build_trtexec_command(onnx_path, args.engine_path))
    else:
        print("Jetson trtexec template command:")
        print(build_trtexec_command(onnx_path or "model.onnx", args.engine_path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
