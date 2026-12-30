# RTQI_SW V3 — Real-Time Pothole Detection & Road Quality Index

**RTQI_SW** (`v1.0.0`, **V3**) is a real-time road pothole detection, geo-tagging, and analytics system built with **Python**, **OpenCV**, **Ultralytics YOLO** (exported to **NCNN** on RPi5 / **ONNX** on x86), **ByteTrack**, **SQLite (WAL)**, and **PySide6**. It runs on **Raspberry Pi 5 (4 / 8 GB, headless production)** and **Windows 10/11 / Linux desktop (GUI dev & analytics)**.

![RTQI_SW V3 Multi-Threaded Pipeline Architecture](docs/images/v3_architecture_flowchart.png)

> **Verified on Raspberry Pi 5 (`aarch64`, Python `3.13.5`, Dec 2026):** `data/models/yolo11n_pothole_ncnn_model` (`imgsz=416`) achieves **30.3 ms/frame (~33.0 FPS)** — **3.95× faster** than PyTorch `.pt @ 416` (`119.7 ms / 8.4 FPS`), with **`23/23` pytest tests passing**.
>
> **Note on Weights:** The included `data/models/yolo11n_pothole.pt` file (`5.2 MB`, single class `{0: 'pothole'}`) contains a fused **YOLO26n** architecture (`2,375,031` params, `2.2 GFLOPs`), exported to `data/models/yolo11n_pothole_ncnn_model/` (`9.2 MB`, `imgsz=416`).

---

## Key Features
- **Zero-Delay Parallel Pipeline**: Decoupled threads (`CaptureWorker`, `SensorWorker`, `InferenceWorker`, `StorageWorker`) with drop-oldest bounded queues (`queue_max_frames: 2`, `CAP_PROP_BUFFERSIZE=1`).
- **Zero-Duplicate Multi-Pothole Counting**: ByteTrack (`config/bytetrack.yaml`) + confirmation gate (`min_confirm_frames: 3`) + rolling LRU `OrderedDict` cache (`dedup_cache_size: 5000`, `dedup_ttl_sec: 300.0`).
- **Smart Auto-Backend (`backend: "auto"`)**: `detection/detector.py` (`resolve_model_path`) automatically selects `_ncnn_model/` on ARM (RPi5), `.onnx` on x86 CPU, and `.pt` on CUDA.
- **One-Command Setup & Independent Control Scripts**: `./setup.sh`, `./start_headless.sh`, `./start_gui.sh`, `./restart.sh`, `./stop.sh` (plus legacy `./rtqi.sh` and Windows `rtqi.bat`).
- **Detection-Only Evidence Storage**: Annotated JPEGs (with bounding boxes, track IDs, GPS/IMU HUD banner) in `results/images/YYYY-MM-DD/` and metadata in local SQLite WAL (`data/rtqi.db`).
- **Phase 1 & Phase 2 Sensors**: Seamless YAML switching between `static`, `mock_route` / `mock_vibration`, `serial_nmea` GPS (`/dev/ttyAMA0` / `COM3`), and `i2c_mpu6050`/`i2c_mpu9250` (`/dev/i2c-1`).
  - *Known integration gap:* Custom `RPI-HAT` (`Rev2_RPi5_2Layer`) SPI `ISM330DHCX` / `IIS2MDC` / `DS3231` drivers are not yet integrated in `sensors/`.
- **PySide6 GUI & Reports**: Zero-copy `Format_BGR888` Live Monitor + GPS Area-Filtered Analytics Dashboard with CSV and multi-page PDF export (`reportlab`).
- **RPi5 Safety Watchdog**: Monitors CPU/RAM (`psutil`), SoC temperature (`warn: 75°C`, `throttle: 80°C`), free disk (`min_free_disk_mb: 500`), and auto-reconnects dropped cameras.

---

## One-Command Quickstart (Raspberry Pi 5 / Linux)

```bash
chmod +x *.sh
./setup.sh            # Installs apt pkgs, .venv, all libs, exports NCNN, runs pytest
./start_headless.sh   # Starts headless production mode (config/settings.rpi5.yaml)
```

### Independent Control Scripts
| Script | Action | Default Config |
|---|---|---|
| `./setup.sh` | Create `.venv`, install all libs, export `.pt → NCNN`, run tests | — |
| `./start_headless.sh` | Start background headless mode | `config/settings.rpi5.yaml` |
| `./start_gui.sh` | Start PySide6 GUI (Live Monitor + Dashboard) | `config/settings.yaml` |
| `./restart.sh` | Stop & restart in last mode (or pass `headless` / `gui`) | Last used |
| `./stop.sh` | Graceful `SIGTERM` shutdown (5s drain + `SIGKILL` fallback) | — |
| `./rtqi.sh` | Combined launcher (`install\|start\|stop\|restart\|status`) | Profile-dependent |

### Windows 10/11 Quickstart
```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt reportlab psutil pypdf onnxruntime
python scripts\export_model.py --format onnx --imgsz 416
rtqi.bat start
```

---

## Measured Raspberry Pi 5 Benchmark (`aarch64` CPU)

![RTQI_SW V3 Raspberry Pi 5 Benchmark](docs/images/v3_rpi5_benchmark.png)

| Backend / `imgsz` | Avg Latency | Throughput | Speedup vs `.pt @ 416` |
|---|---:|---:|---:|
| **`NCNN @ 416` (default)** | **30.3 ms** | **33.0 FPS** | **3.95× faster** |
| `PyTorch .pt @ 320` | 79.4 ms | 12.6 FPS | 1.51× faster |
| `PyTorch .pt @ 416` | 119.7 ms | 8.4 FPS | 1.00× (baseline) |
| `PyTorch .pt @ 640` | 266.1 ms | 3.8 FPS | 0.45× |

---

## Project Structure (V3)
```text
V3/
├── main.py                  # Entry point (GUI & --headless CLI)
├── setup.sh                 # One-command .venv + deps + NCNN export + verify
├── start_headless.sh        # Standalone headless launcher
├── start_gui.sh             # Standalone PySide6 GUI launcher
├── restart.sh / stop.sh     # Standalone restart & graceful stop scripts
├── rtqi.sh / rtqi.bat       # Combined launchers (Linux / Windows)
├── VERSION / CHANGELOG.md   # SemVer (1.0.0) & release notes
├── requirements.txt         # Core / desktop dependencies
├── requirements-rpi5.txt    # RPi5 dependencies (incl. ncnn, portalocker, reportlab, pypdf)
├── config/                  # settings.yaml, settings.rpi5.yaml, bytetrack.yaml
├── core/                    # config_loader, logger, watchdog, pipeline, version
├── detection/               # detector (auto-backend), tracker (dedup), annotator (HUD)
├── scripts/                 # export_model.py (.pt -> NCNN / ONNX)
├── sensors/                 # base, mock_sensors, gps_nmea, imu_i2c
├── storage/                 # SQLite WAL database & JPEG image writer
├── gui/                     # MainWindow, LiveMonitor, Dashboard, ReportGenerator
├── data/models/             # yolo11n_pothole.pt + yolo11n_pothole_ncnn_model/
├── sample_inputs/           # Place offline test videos (.mp4) here
├── results/                 # images/, reports/, logs/ (runtime.log, rtqi.log, rtqi.pid)
├── docs/                    # V3 guides, images/, architecture, sensors, testing
├── html-doc/                # Offline interactive HTML documentation portal
└── tests/                   # 6 pytest modules (23/23 passing)
```

---

## Running Tests
```bash
.venv/bin/python -m pytest tests/ -v
```

---

## Documentation Hub
- **Beginner Step-by-Step Setup Guide (V3)**: [docs/v3/V3_BEGINNER_SETUP_GUIDE.md](docs/v3/V3_BEGINNER_SETUP_GUIDE.md)
- **Complete Configuration, Modes & Model Switching Guide (V3)**: [docs/v3/V3_CONFIGURATION_AND_MODEL_GUIDE.md](docs/v3/V3_CONFIGURATION_AND_MODEL_GUIDE.md)
- **Documentation Index**: [docs/README.md](docs/README.md)
- **User & Config Guide**: [docs/user_guide/usage_and_config.md](docs/user_guide/usage_and_config.md)
- **Deployment & Testing Guide**: [docs/deployment/deployment_and_testing.md](docs/deployment/deployment_and_testing.md)
- **Architecture & Database**: [docs/architecture/pipeline_and_db.md](docs/architecture/pipeline_and_db.md)
- **Module & API Reference**: [docs/api_and_modules/module_reference.md](docs/api_and_modules/module_reference.md)
- **RPi5 Hardware & Tuning**: [docs/hardware_rpi5/rpi5_setup_and_tuning.md](docs/hardware_rpi5/rpi5_setup_and_tuning.md)
- **GPS & IMU Wiring**: [docs/sensors/gps_imu_wiring.md](docs/sensors/gps_imu_wiring.md)
- **Interactive HTML Portal**: [html-doc/index.html](html-doc/index.html)
