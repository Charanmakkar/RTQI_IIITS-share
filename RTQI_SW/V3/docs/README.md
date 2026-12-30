# RTQI_SW V3 Documentation Hub

Welcome to the official documentation for **RTQI_SW V3** (`v1.0.0` — Real-Time Road Quality Index Software).

> **Interactive Web Edition:** Open [../html-doc/index.html](../html-doc/index.html) for the offline dark/light documentation portal.

## Featured V3 Guides (Start Here!)

| Guide | Description |
|---|---|
| **[V3 Beginner Setup & Run Guide](v3/V3_BEGINNER_SETUP_GUIDE.md)** | Zero-to-running step-by-step instructions, `./setup.sh` one-command installer, independent `.sh` control scripts, verification, troubleshooting & `systemd`. |
| **[V3 Configuration & Model Switching Guide](v3/V3_CONFIGURATION_AND_MODEL_GUIDE.md)** | Every single key in `settings.yaml`, `settings.rpi5.yaml`, `bytetrack.yaml`, CLI flags, mode recipes, replacing `.pt` models, and measured RPi5 NCNN benchmarks. |

## Core Documentation Categories

| Category | Document | Description |
|---|---|---|
| **Architecture** | [Pipeline, Deduplication & Database](architecture/pipeline_and_db.md) | Multi-threaded zero-delay pipeline, ByteTrack deduplication, severity scoring, and SQLite WAL schema. |
| **Developer Reference** | [Module & API Reference](api_and_modules/module_reference.md) | Detailed reference for `core/`, `detection/`, `sensors/`, `storage/`, `gui/`, and extension patterns. |
| **User Guide** | [Configuration & Usage Guide](user_guide/usage_and_config.md) | Quick reference for running V3, key config defaults, GUI screenshots, and troubleshooting. |
| **Raspberry Pi 5** | [RPi5 Setup & Performance Tuning](hardware_rpi5/rpi5_setup_and_tuning.md) | OS setup, Picamera2, NCNN/ONNX export, thermal watchdog tuning, and `systemd` headless service. |
| **Sensors (Phase 1 & 2)** | [GPS & 6/9-Axis IMU Guide](sensors/gps_imu_wiring.md) | Static/mock modes, RPi5 pinouts, I2C/UART setup, and driver internals. |
| **Deployment & Testing** | [Deployment & Testing Guide](deployment/deployment_and_testing.md) | Master `.pt` → NCNN/ONNX export, `backend: "auto"`, verified RPi5 benchmarks, scripts, logs & checklist. |
| **Testing & QA** | [Testing & Verification Guide](testing/testing_and_verification.md) | Automated `pytest` suite (`23/23` passing across 6 modules), sample video testing, and verification guide. |

## V3 Visual Artifacts Gallery (`docs/images/`)

| Visual | What It Shows |
|---|---|
| [v3_architecture_flowchart.png](images/v3_architecture_flowchart.png) | Full multi-threaded V3 pipeline, bounded queues, watchdog, SQLite WAL & outputs |
| [v3_rpi5_benchmark.png](images/v3_rpi5_benchmark.png) | Measured RPi5 latency & FPS (`NCNN 416` vs `PyTorch 320 / 416 / 640`) |
| [v3_model_switch_workflow.png](images/v3_model_switch_workflow.png) | Replacing `.pt`, exporting to NCNN/ONNX, and `resolve_model_path()` priority |
| [v3_config_map.png](images/v3_config_map.png) | All 8 YAML sections + `bytetrack.yaml` overview map |
| [v3_lifecycle_scripts.png](images/v3_lifecycle_scripts.png) | `setup.sh`, `start_headless.sh`, `start_gui.sh`, `restart.sh`, `stop.sh` flow |
| [v3_hud_preview.png](images/v3_hud_preview.png) | Sample frame rendered via real `FrameAnnotator` (`detection/annotator.py`) |
| [v3_gui_live_screenshot.png](images/v3_gui_live_screenshot.png) | Offscreen screenshot of real PySide6 `MainWindow` Live Detection tab |
| [v3_gui_dashboard_screenshot.png](images/v3_gui_dashboard_screenshot.png) | Offscreen screenshot of real PySide6 Analytics & Reports Dashboard tab |

## Related Planning Documents
- [System Architecture Overview](../planning/architecture.md)
- [Phased Implementation Roadmap](../planning/roadmap.md)
- [Changelog](../CHANGELOG.md)
