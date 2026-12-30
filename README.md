# RTQI_IIITS — Real-Time Quality Inspection (Pothole Detection & Road Quality Index)

End-to-end hardware, edge AI software, planning, and web documentation platform for real-time road pothole detection, GNSS geo-tagging, evidence capture, and road quality analytics.

## Approved Platform Decision (December 2026)

| Role | Platform | Status |
| :--- | :--- | :--- |
| **Primary Product Platform** | **Raspberry Pi 5 (8 GB pilot / 4 GB budget fleet, headless)** + 2-layer **`RPI5-HAT-V4`** *(or isolated `V3`)* | **Active** — recommended for POC, pilot, and v1.0 deployment |
| **Budget Hardware Baseline** | **`RTQI_HW/RPI5-HAT-V4/`** (`65 × 56 mm`, `76` items, non-isolated) | **Lowest Cost** — `₹2,760` raw LCSC BOM • **`₹16,177` landed** (JLCPCB+LCSC) |
| **Isolated Hardware Option** | **`RTQI_HW/RPI5-HAT-V3/`** (`85 × 64 mm`, `174` items, 5 kVrms isolated) | **Safety-Hardened** — `₹5,449` raw LCSC BOM • `₹28,105` landed |
| **Optional FPS Upgrade** | Raspberry Pi 5 + **Hailo-8L AI HAT+** | Planned option if highway speeds (>60 km/h) or 30+ FPS are required |
| **High-End Future SKU** | **NVIDIA Jetson Orin Nano Super (8 GB)** | Future option for multi-camera / segmentation / heavy edge AI |
| **Legacy Hardware** | NVIDIA Jetson Nano B01 (4 GB) + 4-layer **`JETSON-HAT` (`Rev2_Prod`)** | **Legacy / Reference only** (EOL hardware; JetPack 4.6 / Ubuntu 18.04 / Python 3.6–3.8 incompatible with modern `RTQI_SW`) |

### Why Raspberry Pi 5 Over Classic Jetson Nano B01
- **Software & OS lifecycle:** Runs Debian 12 Bookworm (64-bit) with Python 3.11+, supporting `ultralytics>=8.3.0`, `opencv-python>=4.9.0`, `numpy>=1.26.0`, and `PySide6>=6.7.0` natively.
- **CPU & RAM headroom:** Quad Cortex-A76 @ 2.4 GHz (~2.5–3× faster CPU than A57) with 4 GB or 8 GB LPDDR4X vs Jetson Nano's fixed 4 GB shared pool.
- **Hardware & BOM:** 2-layer `RPI5-HAT-V4` (`₹2,760` raw LCSC BOM) saves **−59.6%** vs Rev2 (`₹6,826`) and **−49.3%** vs V3 (`₹5,449`).
- **Edge AI model:** Default detector in **`RTQI_SW/V3`** is **NCNN @ `imgsz: 416`** (`30.3 ms / 33.0 FPS` measured on RPi 5 — `3.95×` faster than `.pt`). Note: `data/models/yolo11n_pothole.pt` is actually a fused **YOLO26n** architecture (`120 layers`, `2.38M` params, `2.2 GFLOPs`).
- **Deployment mode:** Run **`RTQI_SW/V3`** in **headless mode** (`./scripts/start_headless.sh` or `./rtqi.sh start` via `systemd` with `config/settings.rpi5.yaml`) to keep RAM around ~1.0–1.8 GB.

## Repository Layout (3 Git Submodules + Root Planning & Evaluation)

| Path | Repo / Role | Highlights |
| :--- | :--- | :--- |
| **[RTQI_WEBSITE/](RTQI_WEBSITE/README.md)** | Submodule: [`Charanmakkar/RTQI_WEBSITE`](https://github.com/Charanmakkar/RTQI_WEBSITE) | **Master Unified Offline Portal** ([index.html](RTQI_WEBSITE/index.html)) — **`81` HTML pages**, **`341` search entries**, **`16` 3D CAD exports**, **`12` SW V3 visuals/charts**, unified light/dark theme, expandable left nav (`nav-tree.js`), covering V4, V3, Rev2, Jetson, **SW V3**, Budget & Planning. |
| **[RTQI_HW/](RTQI_HW/README.md)** | Submodule: [`Charanmakkar/RTQI_HW`](https://github.com/Charanmakkar/RTQI_HW) | Segregated HAT designs: **[RPI5-HAT-V4/](RTQI_HW/RPI5-HAT-V4/README.md)** (100% routed low-cost), **[RPI5-HAT-V3/](RTQI_HW/RPI5-HAT-V3/README.md)** (5 kVrms isolated), **[RPI-HAT/](RTQI_HW/RPI-HAT/README.md)** (Rev2), **[JETSON-HAT/](RTQI_HW/JETSON-HAT/)** (legacy + Rev 2A BOM), plus INR cost estimates (`PCB_Manufacture_Estimate/`). |
| **[RTQI_SW/](RTQI_SW/README.md)** | Submodule: [`Charanmakkar/RTQI_SW`](https://github.com/Charanmakkar/RTQI_SW) | Organized into **[V3/](RTQI_SW/V3/README.md)** *(active: NCNN `33.0 FPS` @ 416 on RPi 5, `setup.sh` + lifecycle scripts, `backend: "auto"`, `23/23` pytest, 8 official visuals)*, **[V2/](RTQI_SW/V2/README.md)** *(previous)*, and **[V1/](RTQI_SW/V1/README.md)** *(baseline archive)*. |
| **[Planning/](Planning/)** | Root directory *(moved from `RTQI_HW/Planning/`)* | Full-stack reference implementation (`edge/`, `server/`, `dashboard/`), system docs (`SRS_HRS.md`, `SYSTEM_ARCHITECTURE.md`, `ROADMAP_AND_STATUS.md`), diagrams, DOCX/XLSX deliverables, and `54` pytest tests. |
| **[platform_evaluation/](platform_evaluation/index.html)** | Root directory | HTML/PDF-ready RPi 5 (4 / 8 GB) vs Jetson Nano B01 evaluation, standalone [RPi 5 (4 GB) execution plan](platform_evaluation/rpi5_4gb_plan.html), and INR costing references (`references/`). |

## Verification Snapshot
- **`RTQI_WEBSITE/`:** `81` HTML pages, `16` 3D CAD artifacts, **`341` search entries**, `12` SW V3 visuals/charts, `27/27` WCAG 2.1 AA contrast checks.
- **`RTQI_HW/RPI5-HAT-V4/`:** **`21 PASS · 0 WARN · 0 FAIL`**, **`100%` routed (`44/44` non-NC nets, `513` segments, `139` vias)**.
- **`RTQI_HW/RPI5-HAT-V3/`:** **`23 PASS · 0 WARN · 0 FAIL`** (`174` footprints, `60` ENIG test points).
- **`RTQI_HW/RPI-HAT/` (Rev2):** `23 PASS / 2 WARN`, `10/10` integrity checks.
- **`RTQI_SW/V3/`:** **`23/23` pytest passed (`1.78s`)** across 6 modules; **`30.3 ms / 33.0 FPS` NCNN @ 416** (`3.95×` vs `.pt @ 416` on RPi 5); `16` SQLite smoke sessions logged.
- **`Planning/`:** `54` pytest tests across edge, server, integration, frontend, hardware, and deliverables.

## Next Engineering Priorities
1. Fabricate and bench-verify **`RTQI_HW/RPI5-HAT-V4/`** (keep `JP1` OPEN first, verify `AP64501` 5.10 V / 5 A buck under load before closing `JP1` in a vehicle).
2. Port `ISM330DHCX` (SPI0) and `NEO-F10N` (`/dev/ttyAMA0` + `/dev/pps0`) drivers into **`RTQI_SW/V3/sensors/`**.
3. Run live camera + road-drive capture with **`RTQI_SW/V3/`** (`./scripts/start_headless.sh` + `config/settings.rpi5.yaml`) to populate real `pothole_events` and validate NCNN FPS under sustained thermal load.
