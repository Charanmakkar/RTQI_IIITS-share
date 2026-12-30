# RTQI_IIITS — Execution Plan: Raspberry Pi 5 (4 GB) + `RPi5_HAT` + `RTQI_SW` (No AI HAT)

**Date:** December 25, 2026  
**Target Build:** **Raspberry Pi 5 (4 GB)** + **Active Cooler** + **2-Layer `RPi5_HAT` (`Rev1_2Layer`)** + **Headless `RTQI_SW`**  
**AI Accelerator:** **None** (100% ARM Cortex-A76 CPU inference via **NCNN**)  
**Currency:** All figures in **Indian Rupees (INR `₹`)** (`₹92.90 / USD` reference basis from `COST_ESTIMATE_REPORT.md`)

---

## 1. Is This Configuration Viable as a Real Product?

> **YES — for urban, campus, and municipal road surveys at 15–45 km/h.**  
> Running **headless** (`--headless` via `systemd`) with **NCNN** (`YOLO11n` or `YOLOv8n` @ `imgsz=320` or `416`), the RPi 5 (4 GB) + `RPi5_HAT` + `RTQI_SW` delivers a **cost-optimized, clean, self-contained, single-board product** with zero extra AI HAT cost, zero PCIe ribbon clutter, and simple 2-layer PCB manufacturing.

### What It Handles Well vs. Its Hard Limits

| Capability | Expected Result (RPi 5 4 GB, No AI HAT) | Status |
| :--- | :--- | :--- |
| **Urban / Campus speed (15–45 km/h)** | 8–18 FPS gives **10–25 tracked frames per pothole** (comfortably passes `min_confirm_frames: 3`) | **Great fit** |
| **Single 720p Camera + 10 Hz GNSS/IMU** | Stable parallel producer-consumer pipeline (`maxsize=2` drop-oldest) | **Great fit** |
| **Multi-pothole deduplication + JPEG + SQLite WAL** | Zero-duplicate counting, detection-only disk writes | **Great fit** |
| **4 GB RAM Budget (Headless)** | **~1.1–1.8 GB used → ~2.2–2.9 GB free** | **Comfortable** |
| **Highway speed (>60 km/h)** | Needs faster FPS + global-shutter camera to prevent motion blur & missed frames | **Limit** |
| **Multi-camera / Segmentation / VLM** | CPU will saturate; requires Hailo-8L AI HAT+ or Orin Nano Super | **Out of scope** |
| **On-vehicle PySide6 GUI + Browser** | Tight RAM (~2.5–3.2 GB) & steals 10–15% CPU from inference | **Avoid in vehicle** |

---

## 2. Exact Bill of Materials & Costing (INR `₹`)

### A. Single Vehicle Edge Unit (Excluding Camera & Enclosure)

| Item | Specification | Prototype / 1-Unit (INR `₹`) | Pilot Volume 10–50 pcs (INR `₹`) |
| :--- | :--- | :---: | :---: |
| **Compute Board** | Raspberry Pi 5 (**4 GB**) | ₹5,800 – ₹7,000 | ₹5,500 – ₹6,500 |
| **Cooling** | Official RPi 5 Active Cooler (PWM fan + heatsink) | ₹500 – ₹650 | ₹450 – ₹550 |
| **Storage** | 64–128 GB High-Endurance / Industrial microSD | ₹1,000 – ₹1,850 | ₹900 – ₹1,500 |
| **Custom PCB (`RPi5_HAT`)** | 2-layer FR-4 (`65 × 56 mm`, `Rev1_2Layer`) — see Section B | ₹27,734 *(5-pc MOQ all-in)* | **₹7,500 – ₹9,500** *(generic `J6` header)* |
| **Total (Ex-Camera / Enclosure / GST)** | **Complete Compute + HAT Stack** | *Prototype batch covers 5 bare PCBs* | **~₹14,350 – ₹18,050 / unit** |

*Note: Adding a typical CSI camera (e.g., IMX219 / Camera Module 3) adds ~₹1,500 – ₹3,000; an IP54 ventilated vehicle enclosure + mount adds ~₹1,200 – ₹2,500.*

### B. `RPi5_HAT` Prototype Cost Reference & Savings (INR `₹`)

From [COST_ESTIMATE_REPORT.md](references/COST_ESTIMATE_REPORT.md):
- **Raw BOM (LCSC):** `₹6,826` *(1× board, ex-fab/shipping/tax)*
- **Raw BOM (India Domestic):** `₹10,524`
- **All-In Prototype (JLCPCB + LCSC, 5-pc MOQ):** `₹27,734` *(includes 45 W+ PD PSU)*
- **All-In Prototype (India Domestic — LionCircuits):** `₹30,274` *(zero customs hassle)*
- **Immediate BOM Savings:**
  - Replace Samtec `J6` (`ESQ-120-44-G-D`, `₹1,254–₹1,375`) with a **generic 15 mm stacking header (`~₹111`)** → saves **`~₹1,200 / board`**.
  - Top 5 remaining cost drivers (~75% of BOM): `NEO-F10N-01B` GNSS (`₹1,291–₹1,507`), `DS3231SN#` RTC (`₹910–₹1,389`), `ISM330DHCXTR` IMU (`₹799–₹1,003`), `LM76005RNPR` 5 A buck (`₹567–₹657`).

---

## 3. 4 GB RAM Budget (Headless Production Mode)

Why **4 GB is enough** when you disable the desktop GUI and tune `RTQI_SW`:

| Process / Component | Estimated RAM | Notes |
| :--- | :---: | :--- |
| **Debian 12 Bookworm Lite (64-bit, no desktop)** | ~250 – 350 MB | Do **not** boot into Wayland/X11 desktop |
| **Python 3.11 + NumPy + OpenCV + Picamera2** | ~350 – 500 MB | `queue_max_frames: 2` caps frame buffer memory tightly |
| **NCNN Inference Engine + `YOLO11n`/`v8n` @ 416** | ~300 – 550 MB | Much leaner than full PyTorch + CUDA |
| **ByteTrack + Dedup Cache (`dedup_cache_size: 5000`)** | ~20 – 40 MB | Negligible footprint |
| **SQLite WAL + `StorageWorker` Queue (`maxsize=128`)** | ~50 – 150 MB | Buffers confirmed pothole frames only |
| **Sensors (`NEO-F10N`, `ISM330DHCX`, `IIS2MDC`, `DS3231`) + Watchdog** | ~30 – 60 MB | Lightweight I/O threads |
| **OS Page Cache / Headroom** | **~2,200 – 2,900 MB FREE** | Leaves generous margin for spikes & SSH/OTA |
| **Total Active Footprint** | **~1.0 – 1.65 GB** | **~30% – 41% of 4 GB** |

> **Rule:** Flash **Raspberry Pi OS Lite (64-bit Bookworm)** — NOT the Desktop edition. Keep `PySide6` installed only on your dev laptop for viewing synced SQLite DBs and PDF/CSV reports.

---

## 4. Software Tuning for Maximum Speed Without an AI HAT

### 4.1 Recommended YOLO Version & Why NCNN Over `.pt` (Critical!)
**Final Pick: `YOLO11n` (Nano) → NCNN (`imgsz=416`, or `320` if >40 km/h)** — drop-in compatible with `ultralytics>=8.3.0` and `RTQI_SW/detection/detector.py`. It beats both `YOLOv8s` (too heavy for real-time CPU) and `YOLOv8n` (fewer params/FLOPs with slightly better mAP per FLOP), and avoids `YOLOv12n`'s slower Area Attention (`A2C2f`) blocks on ARM CPUs. For single-class `pothole` detection on RPi 5 CPU, **keep Nano (`n`) only** and invest effort in Indian-road training data (wet surfaces, shadows, tar patches, speed breakers as hard negatives).

| Model (NCNN Export) | Params / GFLOPs (@640) | `imgsz` | Expected FPS (RPi 5 CPU) | Recommendation |
| :--- | :---: | :---: | :---: | :--- |
| **`YOLO11n`** | **~2.6 M / ~6.5** | `416` | **~8 – 12 FPS** | **#1 Final Choice (15–45 km/h)** |
| **`YOLO11n`** | **~2.6 M / ~6.5** | `320` | **~12 – 18 FPS** | **Best for speed (40–55 km/h)** |
| **`YOLOv8n`** | ~3.2 M / ~8.7 | `416` | ~8 – 12 FPS | **#2 Safe Fallback** (if NCNN quirk / existing ckpt) |
| **`YOLOv12n`** *(legacy default)* | — | `416` | ~4 – 7 FPS | Benchmark only (`A2C2f` slow on ARM CPU) |
| **`YOLOv8s` / `YOLO11s`+** | ~11.2 M / ~28.6 | `416` | ~2 – 4 FPS | **Avoid** without an AI HAT (too slow & hot) |

**Why Export to NCNN (Never Run `.pt` in Production):**
- `.pt` (PyTorch) is a **training format** with Python dispatcher overhead, generic CPU kernels, and a heavy runtime — typically **2–4× slower (~3–5 FPS)** and much higher RAM/heat on RPi 5 (4 GB).
- **NCNN** (`.param` + `.bin`) is a lightweight **C++ inference engine** tuned for **ARM NEON SIMD & FP16** with **operator fusion** (Conv + BatchNorm + SiLU merged) → faster FPS, lower RAM headroom usage, cooler SoC, faster `systemd` cold boot, and virtually identical mAP with `half=True`.
- Keep `.pt` **only** on your Windows PC/GPU for training, validation, and re-exporting. If an op ever fails to export to NCNN, fall back to `onnx` (`onnxruntime`).

Export commands (train on Windows PC/GPU, copy only `*_ncnn_model` to RPi 5):
```bash
yolo export model=data/models/yolo11n_pothole.pt format=ncnn imgsz=416 half=True
yolo export model=data/models/yolo11n_pothole.pt format=ncnn imgsz=320 half=True
```

### 4.2 Recommended Production `config/settings.yaml` Overrides
```yaml
app:
  device_name: "rpi5-4gb-unit-01"
  headless: true

camera:
  source: "picamera2"      # 1280x720 CSI camera
  width: 1280
  height: 720
  target_fps: 20           # Matches realistic CPU inference ceiling cleanly

detector:
  model_path: "data/models/yolo11n_pothole_ncnn_model"
  backend: "ncnn"
  device: "cpu"
  imgsz: 416               # Drop to 320 if FPS < 8
  conf_threshold: 0.40
  iou_threshold: 0.45

tracker:
  min_confirm_frames: 3    # Drop to 2 only if vehicle speed > 45 km/h

storage:
  jpeg_quality: 85         # Saves disk space & encode time
  save_raw_alongside: false
  hud_overlay_on_saved_image: true

safety:
  queue_max_frames: 2      # Drop-oldest bounded queue keeps RAM flat
  storage_queue_max: 64    # Smaller queue for 4 GB safety margin
  min_free_disk_mb: 500
  rpi_temp_warn_c: 75.0
  rpi_temp_throttle_c: 80.0
  throttle_frame_skip: 2
```

### 4.3 Extra OS-Level Optimizations (RPi 5 4 GB)
1. **Use Raspberry Pi OS Lite (64-bit Bookworm)** — frees ~400–600 MB RAM and background CPU cycles immediately.
2. **Disable unused services:** `sudo systemctl disable --now bluetooth avahi-daemon triggerhappy` (keep Wi-Fi/SSH only if needed for field sync).
3. **Verify `HAT+` ID EEPROM (`CAT24C32`)** auto-loads UART0 (`/dev/ttyAMA0`), SPI0 (`/dev/spidev0.0`), I²C1 (`/dev/i2c-1`), and `pps-gpio` (`/dev/pps0`).
4. **Minimize SD card wear:** Keep SQLite in `WAL` mode (already enabled), rotate logs (`max_bytes: 5242880`), and consider enabling `overlayfs` for the OS root partition with a dedicated `/data` partition for `rtqi.db` and `results/images/`.

---

## 5. Step-by-Step Build & Execution Checklist

### Step 1: Hardware Fabrication & Safe Bench Bring-Up
- [ ] Order `RPi5_HAT` (`Rev1_2Layer`) — swap `J6` to generic 15 mm stacking header (`~₹1,200` saved/board).
- [ ] Keep **`J5` jumper OPEN** initially; power RPi 5 (4 GB) via official USB-C PD PSU.
- [ ] Test `V_BUS` (15 V PD via `CH224K` and 3S/12 V XT30) and confirm regulated buck output is **5.10 V ±1%**.
- [ ] Load-test `LM76005RNPR` at 3–4 A electronic load and verify ripple/thermals **before closing `J5`** on the RPi 5.
- [ ] Confirm all 4 HAT devices enumerate:
  - GNSS: `/dev/ttyAMA0` + `/dev/pps0` (1PPS tick every 1.000 s)
  - IMU: `/dev/spidev0.0` (`ISM330DHCX` WHO_AM_I)
  - Magnetometer: `IIS2MDC` via IMU sensor hub
  - RTC: `/dev/i2c-1` (`DS3231` at `0x68`) + EEPROM (`CAT24C32` at `0x50`)

### Step 2: Close the `RTQI_SW` Driver Gap
- [ ] Port `ISM330DHCX` (SPI0), `IIS2MDC` (sensor hub), `DS3231` (RTC), and `NEO-F10N` (`pps-gpio` timestamping) from `RTQI_HW/RPi5_HAT/POC/rtqi_rpi5_hat_poc.py` into `RTQI_SW/sensors/`.
- [ ] Add new config modes in `config/settings.yaml` (e.g., `imu.mode: "spi_ism330dhcx"`).
- [ ] Verify 10 Hz lock-protected telemetry snapshot updates under full inference load.

### Step 3: Software Deploy & Benchmark
- [ ] Flash **Raspberry Pi OS Lite (64-bit Bookworm)** onto a high-endurance microSD card.
- [ ] Install dependencies (`python3-picamera2`, `onnxruntime`, `pyserial`, `pynmea2`, `smbus2`) and `RTQI_SW`.
- [ ] Benchmark `YOLOv12n` vs `YOLO11n` vs `YOLOv8n` NCNN at `imgsz=416` and `imgsz=320`.
- [ ] Run a **60-minute continuous soak test** in a warm room and log FPS, CPU %, RAM MB, SoC °C, and dropped frames.
- [ ] Enable `systemd` auto-start (`rtqi.service` running `main.py --headless`).

### Step 4: Road Trial Acceptance Criteria (Go / No-Go)
| Criterion | Target (Pass) | Action if Failed |
| :--- | :--- | :--- |
| **Sustained FPS (15–45 km/h)** | **≥ 8 FPS** (ideally 10–15 FPS) | Drop `imgsz` to `320`, switch to `YOLO11n`/`YOLOv8n` |
| **Peak RAM Usage (60 min)** | **< 2.2 GB** (no growth / leak) | Verify `queue_max_frames: 2`, check dedup cache TTL |
| **Max SoC Temp (Active Cooler)** | **< 75°C** sustained | Improve enclosure airflow / ducting |
| **GNSS + 1PPS Sync** | Valid 3D fix + PPS lock < 60 s outdoors | Check L1/L5 antenna placement & CPWG cable |
| **Power-Loss Recovery** | Clean reboot & intact `rtqi.db` after 5 hard power cuts | Verify SQLite WAL + industrial SD / `overlayfs` |

---

## 6. Clean Escape Hatch (If Requirements Grow Later)
Because you kept **Raspberry Pi 5** + **`RPi5_HAT`**, you are **never locked in**:
- Need more RAM for Docker/web UI? Drop the exact same SD card & `RPi5_HAT` onto an **RPi 5 (8 GB)** (`+~₹2,000–₹2,500`).
- Need 30+ FPS for highway surveys? Add a **Hailo-8L AI HAT+** (`+~₹6,500–₹8,000`) with zero OS/HAT redesign (just verify mechanical standoff height).
