# Deployment & Testing Guide (V3)

![RTQI_SW V3 Architecture](../images/v3_architecture_flowchart.png)

This page documents the verified **RTQI_SW V3** deployment workflow (`.pt` → `NCNN`/`ONNX`), independent setup/control scripts, runtime logging, measured Raspberry Pi 5 benchmarks, and `pytest` verification.

---

## 1. Model Deployment Strategy (Master `.pt` → Exported Artifacts)

**Recommended rule:** Always keep `data/models/yolo11n_pothole.pt` as your master weights backup. Export to **NCNN** for Raspberry Pi 5 production (3.95× faster than PyTorch `.pt`).

![RTQI_SW V3 Model Replacement & Auto-Resolution Flow](../images/v3_model_switch_workflow.png)

### Verified V3 Model Files in `data/models/`
| Artifact | Size | Details |
|---|---:|---|
| `yolo11n_pothole.pt` | `5.2 MB` | Master PyTorch weights (`task: detect`, `names: {0: 'pothole'}`, fused **YOLO26n** architecture, `2,375,031` params, `2.2 GFLOPs`) |
| `yolo11n_pothole_ncnn_model/` | `9.2 MB` | Exported NCNN artifact at `imgsz=416` (`model.ncnn.param`, `model.ncnn.bin`, `metadata.yaml`, `model_ncnn.py`) |

### Smart Auto-Resolution (`backend: "auto"`)
`detection/detector.py` (`resolve_model_path()`) selects the fastest available artifact:
- **ARM / Raspberry Pi 5 (`aarch64` CPU)**: `_ncnn_model/` → `.onnx` → `.pt`
- **x86 / Windows CPU**: `.onnx` → `.pt` → `_ncnn_model/`
- **CUDA GPU**: `.pt` → `.onnx` → `_ncnn_model/`

### Exporting from Master `.pt`
```bash
# Raspberry Pi 5 (ARM Cortex-A76)
.venv/bin/python scripts/export_model.py --format ncnn --imgsz 416

# Windows / x86 CPU
python scripts/export_model.py --format onnx --imgsz 416

# Custom model or imgsz=320
.venv/bin/python scripts/export_model.py --model data/models/my_model.pt --format ncnn --imgsz 320
```

> [!IMPORTANT]
> NCNN/ONNX exports bake in the static `imgsz`. Always keep `detector.imgsz` in YAML equal to the `--imgsz` passed to `export_model.py`.

---

## 2. Measured Raspberry Pi 5 Benchmark (`aarch64` CPU)

![RTQI_SW V3 Raspberry Pi 5 Benchmark](../images/v3_rpi5_benchmark.png)

Measured on **2026-12-29** (`Raspberry Pi 5 aarch64`, `Python 3.13.5`, `torch 2.16.0+cpu`, `ultralytics 8.4.260`, `ncnn 1.0.20261020`, `640×480` BGR synthetic frame, 8 timed runs after warmup):

| Backend & `imgsz` | Avg Latency | Min / Max | Throughput | Speedup vs `.pt @ 416` |
|---|---:|---:|---:|---:|
| **`NCNN @ 416` (V3 default)** | **30.3 ms** | 26.9 / 37.4 ms | **33.0 FPS** | **3.95× faster** |
| `PyTorch .pt @ 320` | 79.4 ms | 78.4 / 82.7 ms | 12.6 FPS | 1.51× faster |
| `PyTorch .pt @ 416` | 119.7 ms | 119.0 / 121.9 ms | 8.4 FPS | 1.00× (baseline) |
| `PyTorch .pt @ 640` | 266.1 ms | 263.5 / 269.3 ms | 3.8 FPS | 0.45× |

---

## 3. Setup & Independent Control Scripts

![RTQI_SW V3 Lifecycle Scripts](../images/v3_lifecycle_scripts.png)

### Linux / Raspberry Pi 5
```bash
chmod +x *.sh
./setup.sh            # One-command install (.venv + requirements-rpi5.txt + NCNN export + pytest)
./start_headless.sh   # Start headless mode (default: config/settings.rpi5.yaml)
./start_gui.sh        # Start GUI mode (default: config/settings.yaml)
./restart.sh          # Stop & restart in last mode (or pass: headless | gui)
./stop.sh             # Graceful SIGTERM stop (5s drain + SIGKILL fallback)
```
The combined launcher `./rtqi.sh [install|start|stop|restart|status] [headless|gui] [config_path]` is also available.

### Windows (`rtqi.bat`)
```bat
rtqi.bat start              :: Starts GUI mode using config\settings.yaml
rtqi.bat start headless     :: Starts headless CLI mode
rtqi.bat status             :: Shows running PID + log path
rtqi.bat restart            :: Stops, waits 2s, starts again
rtqi.bat stop               :: Gracefully stops tracked process
```

### Runtime Logs & State Files
- `results/logs/runtime.log` — `START` / `STOP` / `RESTART` events + stdout/stderr (Linux/RPi5).
- `results/logs/rtqi.log` — Structured rotating application log (`5 MB × 5`).
- `results/logs/rtqi.pid` — Active PID tracked by `stop.sh` / `restart.sh` / `rtqi.sh`.
- `results/logs/rtqi.mode` — Last launched mode & config path (used by `./restart.sh`).

---

## 4. Verification Results (V3 on Raspberry Pi 5 — 2026-12-29)

- **Automated tests**: `.venv/bin/python -m pytest tests/ -q` → **`23 passed in 1.78s`** (0 failed).
  - `test_deduplication.py` (5), `test_detector_resolution.py` (6), `test_pipeline_perf.py` (3), `test_sensors.py` (3), `test_storage.py` (3), `test_version.py` (3).
- **Pip dependency check**: `.venv/bin/pip check` clean for all `.venv` packages (`ncnn` + `portalocker` + `reportlab` + `pypdf` installed).
- **Headless startup smoke test (`./rtqi.sh start headless`)**:
  - Connected to GPS serial port `/dev/ttyAMA0`.
  - Loaded `data/models/yolo11n_pothole_ncnn_model (backend=ncnn, imgsz=416)` (non-mock mode).
  - Created session `session_id=11` and shut down cleanly on stop.
  - Hardware note: no USB/CSI camera was attached during smoke test (`CaptureWorker` retries every `3.0s`), and `/dev/i2c-1` IMU returned `Errno 11` fallback.

---

## 5. Pre-Deployment Checklist

1. [ ] Run `./setup.sh` and confirm `23 passed`.
2. [ ] Confirm `data/models/yolo11n_pothole.pt` and `data/models/yolo11n_pothole_ncnn_model/` exist.
3. [ ] Verify `config/settings.rpi5.yaml` (`camera.source`, `sensors.gps.mode`, `sensors.imu.mode`, `detector.imgsz`).
4. [ ] Attach camera (USB `/dev/video0` or CSI `"picamera2"`), GPS, and IMU, then run `./start_headless.sh`.
5. [ ] Verify `results/logs/rtqi.log` shows `backend=ncnn`, active camera frames, and no dry-run warnings.
6. [ ] Confirm active cooler is running on RPi5 and free disk > `500 MB`.
