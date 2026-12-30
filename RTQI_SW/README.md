# RTQI_SW — Real-Time Pothole Detection & Road Quality Index

This repository is organized into versioned software folders:

| Folder | Status | Summary |
| :--- | :--- | :--- |
| **[V3/](V3/README.md)** | **Active / Current** | Verified on **Raspberry Pi 5 (`aarch64`, Python `3.13.5`, Dec 29, 2026)**: exported **`yolo11n_pothole_ncnn_model` (`imgsz=416`) at `30.3 ms / 33.0 FPS` (`3.95×` faster than `.pt @ 416`)**, fused **YOLO26n** weights, one-command `./setup.sh` + 4 standalone control scripts (`start_headless.sh`, `start_gui.sh`, `restart.sh`, `stop.sh`), `23/23` pytest passing, 8 official visual artifacts (`docs/images/`), beginner setup & complete configuration guides (`docs/v3/`). |
| **[V2/](V2/README.md)** | **Previous** | Earlier `v1.0.0` snapshot with YOLO11n (`backend: "auto"`), `rtqi.sh install` CPU-only PyTorch, and 23 pytest tests. |
| **[V1/](V1/README.md)** | **Baseline / Archive** | Preserved initial `v1.0.0` snapshot. |

## Quick Links (Active `V3/`)
- **README & Quickstart:** [V3/README.md](V3/README.md)
- **Beginner Setup Guide:** [V3/docs/v3/V3_BEGINNER_SETUP_GUIDE.md](V3/docs/v3/V3_BEGINNER_SETUP_GUIDE.md)
- **Configuration & Model Guide:** [V3/docs/v3/V3_CONFIGURATION_AND_MODEL_GUIDE.md](V3/docs/v3/V3_CONFIGURATION_AND_MODEL_GUIDE.md)
- **Deployment & Benchmarks:** [V3/docs/deployment/deployment_and_testing.md](V3/docs/deployment/deployment_and_testing.md)
- **RPi 5 Headless Config:** [V3/config/settings.rpi5.yaml](V3/config/settings.rpi5.yaml)
- **Web Portal Edition:** [../RTQI_WEBSITE/sw-portal/index.html](../RTQI_WEBSITE/sw-portal/index.html)
