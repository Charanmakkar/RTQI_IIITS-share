# RTQI Edge Application (`edge/`)

Modular edge AI pothole detection, GNSS geo-tagging, evidence capture, and offline-first synchronization application originally targeting the legacy **NVIDIA Jetson Nano 4 GB B01** (JetPack 4.6.x, Python 3.6.9) paired with **`JETSON-HAT` `Rev2_Prod`**.

> **Platform Status (December 2026):** Preserved as the **reference edge-sync implementation** paired with `Planning/server/` and `Planning/dashboard/`. Active Raspberry Pi 5 edge deployment runs from the **`RTQI_SW/`** repository (`YOLO11n` → NCNN, Python 3.11+, Bookworm).

## Module Architecture (16 Modules in `rtqi_edge/`)

1. `rtqi_edge/camera_manager.py`: USB UVC, MIPI CSI-2 GStreamer pipeline builder, image-folder replay, and synthetic frame generator.
2. `rtqi_edge/frame_processor.py`: Optional `K`/`dist_coeffs` undistortion, ROI crop, letterbox resize, optional CLAHE, and Laplacian blur metric (preserves raw frame intact).
3. `rtqi_edge/ai_inference.py`: `AIInferenceEngine` supporting `mock`, `onnx`, `ultralytics`, and `tensorrt` backends.
4. `rtqi_edge/detection_tracker.py`: Multi-frame IoU + centroid tracker assigning persistent `track_id`s.
5. `rtqi_edge/detection_validator.py`: Confidence filtering, class-aware NMS, temporal N-of-M confirmation, cooldown suppression, and decoupled `SeverityEstimator`.
6. `rtqi_edge/gps_manager.py`: Checksum-verified NMEA (GGA/RMC/GSA) parser and `/dev/ttyTHS1` (38,400 8N1) UART / mock manager; never fabricates coordinates.
7. `rtqi_edge/time_sync.py`: UTC ISO-8601 + monotonic clock alignment, DS3231 RTC fallback hook, 1PPS hook, and timestamp-bounded GPS location assignment (`exact_sync`, `interpolated`, `nearest_within_window`, `unavailable`).
8. `rtqi_edge/evidence_manager.py`: Saves immutable `original` JPEG, `annotated` copy (with optional `privacy_blur_enabled` hook), `thumbnail`, SHA-256 checksum, JSON metadata sidecar, and completed-only FIFO storage pruning.
9. `rtqi_edge/event_manager.py`: Atomically coordinates validated detections, aligned GPS/IMU context, and evidence bundles into SQLite.
10. `rtqi_edge/local_db.py`: SQLite WAL outbox (`edge/sql/init_edge.sql`) with atomic transactions and startup recovery of interrupted `uploading` rows after power loss.
11. `rtqi_edge/upload_queue.py`: Persistent upload queue with exponential backoff + jitter and strict `event_synced` → `completed` transition only when all linked evidence files finish uploading.
12. `rtqi_edge/server_client.py`: HTTP/HTTPS client (`requests`) matching `SPEC.md` Section 2.6.1 wire payloads and `X-Device-ID` / `X-Device-Key` auth.
13. `rtqi_edge/health_monitor.py`: CPU, GPU, RAM, thermal, disk, and pipeline metrics builder for `/api/v1/devices/heartbeat`.
14. `rtqi_edge/logging_manager.py`: Rotating JSON file + console logger.
15. `rtqi_edge/config_manager.py`: YAML + environment variable configuration loader and validator.
16. `rtqi_edge/hat_sensors.py`: Injectable drivers for `ISM330DHCX` IMU (`0x6B`), `IIS2MDC` magnetometer (`0x1E`), `DS3231` RTC (`0x68`), and `1PPS` (pin 32), plus `MockHATProvider`.

## Quick Software-Only Smoke Run

```bash
python3 edge/main.py --mock --once --no-sync
```

## AI Model Tooling (`edge/tools/`)

- `prepare_dataset.py`: Frame extraction, YOLO label validation, and sequence-grouped leak-free train/val/test split.
- `train_model.py`: Workstation/GPU YOLOv8n/YOLO11n training wrapper.
- `export_onnx.py`: ONNX (`opset=12`) export, `trtexec` command generator, and `edge/models/model_manifest.yaml` SHA-256 updater.
- `evaluate_model.py`: Repeatable evaluation computing Precision, Recall, F1, mAP@50, mAP@50:95, confusion matrix, FPS, and latency.

## Deployment Assets
- `config/` — YAML configuration templates
- `models/` — Model manifests & target weights directory
- `sql/` — `init_edge.sql` SQLite WAL outbox schema
- `scripts/install_jetson.sh` — Legacy Jetson Nano installation script
- `systemd/` — Service unit template for auto-start on boot
