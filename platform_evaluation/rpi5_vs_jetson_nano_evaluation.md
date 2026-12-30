# Product-Level Evaluation: Raspberry Pi 5 vs. NVIDIA Jetson Nano B01 for RTQI_IIITS

**Date:** December 25, 2026  
**Scope:** End-to-end product evaluation grounded directly in the existing `RTQI_IIITS` workspace:
- **Hardware:** [RTQI_HW/README.md](file:///c:/Users/dell/Downloads/PersonalDriveFolder/IIITS-Project/RTQI_IIITS/RTQI_HW/README.md), [Jetson_HAT](file:///c:/Users/dell/Downloads/PersonalDriveFolder/IIITS-Project/RTQI_IIITS/RTQI_HW/Jetson_HAT), [RPi5_HAT/README.md](file:///c:/Users/dell/Downloads/PersonalDriveFolder/IIITS-Project/RTQI_IIITS/RTQI_HW/RPi5_HAT/README.md), [jetson-to-rpi5-migration.md](file:///c:/Users/dell/Downloads/PersonalDriveFolder/IIITS-Project/RTQI_IIITS/RTQI_HW/RPi5_HAT/Docs/jetson-to-rpi5-migration.md)
- **Costing:** [COST_ESTIMATE_REPORT.md](file:///c:/Users/dell/Downloads/PersonalDriveFolder/IIITS-Project/RTQI_IIITS/RTQI_HW/PCB_Manufacture_Estimate/COST_ESTIMATE_REPORT.md) (basis: `₹92.90 / USD`)
- **Software:** [RTQI_SW/README.md](file:///c:/Users/dell/Downloads/PersonalDriveFolder/IIITS-Project/RTQI_IIITS/RTQI_SW/README.md), [settings.yaml](file:///c:/Users/dell/Downloads/PersonalDriveFolder/IIITS-Project/RTQI_IIITS/RTQI_SW/config/settings.yaml), [detector.py](file:///c:/Users/dell/Downloads/PersonalDriveFolder/IIITS-Project/RTQI_IIITS/RTQI_SW/detection/detector.py), [pipeline_and_db.md](file:///c:/Users/dell/Downloads/PersonalDriveFolder/IIITS-Project/RTQI_IIITS/RTQI_SW/docs/architecture/pipeline_and_db.md), [rpi5_setup_and_tuning.md](file:///c:/Users/dell/Downloads/PersonalDriveFolder/IIITS-Project/RTQI_IIITS/RTQI_SW/docs/hardware_rpi5/rpi5_setup_and_tuning.md)

---

## 1. Executive Verdict (TL;DR)

> [!IMPORTANT]
> **Clear Winner as of December 2026: Raspberry Pi 5 (8 GB) — Headless Production Mode**  
> Between **Raspberry Pi 5** and the **legacy Jetson Nano B01 (4 GB)** that your `Jetson_HAT` targets, **RPi 5 wins decisively as a product** on software compatibility (`YOLOv12` + modern Python), OS security/lifecycle, RAM headroom, CPU efficiency, PCB cost/complexity (2-layer vs 4-layer), supply chain availability, and total cost of ownership.

However, **neither** classic Jetson Nano B01 nor bare CPU-only RPi 5 is ideal for high-speed multi-camera/high-resolution (`640×640` @ 30 FPS) AI vision. The table below summarizes the three real-world options:

| Option | Verdict for `RTQI_IIITS` | Primary Reason |
| :--- | :--- | :--- |
| **Raspberry Pi 5 (8 GB)** *(+ optional AI HAT+ / Hailo-8L later)* | **RECOMMENDED NOW (Dev / Pilot / Primary)** | Best headroom for `RTQI_SW`, dev tools, GUI debugging, future OTA/Docker/multi-model; 2-layer `RPi5_HAT` verified (`18/18` circuit, `11/11` integrity). |
| **Raspberry Pi 5 (4 GB)** *(Headless Fleet Budget SKU)* | **VIABLE BUDGET / VOLUME OPTION** | Same CPU, I/O, power, and `RPi5_HAT` as 8 GB; saves **~₹2,000–₹2,500/unit**. Headless `RTQI_SW` uses ~1.1–1.8 GB (~36% of 4 GB), leaving comfortable headroom if no desktop/GUI is run. |
| **Jetson Nano B01 (4 GB)** *(Legacy, EOL)* | **DO NOT USE FOR A NEW PRODUCT** | End-of-life hardware; stuck on **JetPack 4.6.x / Ubuntu 18.04 / Python 3.6–3.8 / CUDA 10.2**. Cannot natively run modern `ultralytics>=8.3.0`, `PySide6>=6.7.0`, `numpy>=1.26.0`, or `YOLOv12`. |
| **Jetson Orin Nano Super (8 GB)** *(Modern alternative)* | **Optional High-Performance Upgrade (Tier 2)** | If a future requirement demands **30–60+ FPS @ 640×640**, dual cameras, or on-device VLM/segmentation, Orin Nano Super is the modern NVIDIA replacement (67 TOPS INT8), though it requires a **new/modified carrier/HAT mechanical & power design** and costs more. |

---

## 2. Project-Specific Context (What Actually Runs on the Device)

From the repo, `RTQI_IIITS` is **not** a generic edge box — it has specific, already-defined workloads:

1. **Sensors & Custom HAT:**
   - `u-blox NEO-F10N` dual-band L1/L5 GNSS (UART + 1PPS kernel timestamping)
   - `ISM330DHCX` 6-axis IMU (SPI0) + `IIS2MDC` 3-axis magnetometer (sensor hub I²C)
   - `DS3231` battery-backed RTC (I²C1)
   - Dual-input ideal-diode power (15 V USB-C PD via `CH224K` + 3S XT30) → `LM76005RNPR` 5 A buck
2. **Software Pipeline (`RTQI_SW`):**
   - Multi-threaded producer-consumer: `CaptureWorker` (drop-oldest `maxsize=2`), `SensorWorker` (10 Hz), `InferenceWorker` (**YOLOv12n + ByteTrack** + ROI HUD overlay), `StorageWorker` (async JPEG quality 88 + SQLite WAL), `SystemWatchdog` (CPU/RAM/disk/SoC temp).
   - Requirements already specify: `ultralytics>=8.3.0`, `opencv-python>=4.9.0`, `numpy>=1.26.0`, `PySide6>=6.7.0`, `matplotlib>=3.8.0`, `onnxruntime>=1.18.0`.
   - Note: `RTQI_SW/sensors/imu_i2c.py` currently targets MPU6050/MPU9250 over I²C, whereas both custom HATs use **ISM330DHCX (SPI0) + IIS2MDC (sensor hub I²C)** — this driver gap applies to both platforms and must be closed using the `rtqi_hat.py` / `rtqi_rpi5_hat_poc.py` logic.

---

## 3. Comprehensive Side-by-Side Evaluation

### 3.1 Hardware Architecture & I/O

| Parameter | Raspberry Pi 5 (8 GB) | Jetson Nano B01 (4 GB) | Product Impact |
| :--- | :--- | :--- | :--- |
| **Lifecycle / Availability** | Active production (long-term commitment into 2030s) | **EOL / Discontinued** (secondary/refurb stock only) | **Critical:** Cannot build a commercial roadmap around EOL silicon. |
| **CPU** | Quad-core Arm Cortex-A76 @ 2.4 GHz (ARMv8.2-A) | Quad-core Arm Cortex-A57 @ 1.43 GHz (ARMv8.0-A) | RPi 5 CPU is **~2.5–3× faster** single-core and multi-core for Python, OpenCV, ByteTrack, SQLite, HUD drawing, and HTTP sync. |
| **GPU / AI Accelerator** | VideoCore VII (no CUDA/TensorRT) — **PCIe Gen 2/3 ×1 FPC** for Hailo-8L / Hailo-8 AI HAT+ (13 / 26 TOPS) | Maxwell 128-core GPU (**~0.47 TFLOPS FP16**, no INT8 Tensor Cores) | Out of the box, Nano's Maxwell GPU beats RPi 5 CPU *only* on raw FP16 Conv inference — **if** you can even compile `YOLOv12` for TensorRT 8.2. With an optional AI HAT+, RPi 5 crushes Nano. |
| **RAM** | **4 GB / 8 GB / 16 GB** LPDDR4X-4267 (17 GB/s+) | **4 GB** LPDDR4-1600 (25.6 GB/s, **shared CPU+GPU**) | **Huge win for RPi 5 (8 GB).** Jetson Nano's 4 GB shared pool leaves tight headroom after OS + CUDA context + Python + PyTorch/TRT + PySide6. |
| **Storage** | microSD + **PCIe M.2 NVMe** (via HAT/bottom board) | microSD only (B01 DevKit has no eMMC/NVMe) | Vehicle vibration + continuous JPEG/SQLite WAL writes kill SD cards; RPi 5 allows easy NVMe upgrade (when not using the PCIe slot for AI HAT+). |
| **Custom HAT PCB** | **2-Layer FR-4 (`65 × 56 mm`)**, `RPi5_HAT` (`Rev1_2Layer`) | **4-Layer FR-4 (`100 × 79 mm`)**, `Jetson_HAT` (`Rev2_Prod`) | 2-layer RPi5 HAT+ is smaller, cheaper to fab in volume, easier to debug, and includes **HAT+ ID EEPROM (`CAT24C32`)** for plug-and-play DT overlay auto-load. |
| **GNSS / IMU / PPS Mapping** | `/dev/ttyAMA0` (UART0), `/dev/spidev0.0` (SPI0), `/dev/i2c-1`, `/dev/pps0` (kernel `pps-gpio` on GPIO12) | `/dev/ttyTHS1`, `/dev/spidev0.0` (requires Jetson-IO pinmux), `/dev/i2c-1`, userspace `Jetson.GPIO` | RPi 5 gives cleaner **kernel-timestamped PPS** (`pps-gpio`) and zero-friction boot-time overlay via `CAT24C32`. |
| **RF / GNSS Feedline** | 2-layer CPWG (`W = 0.71 mm, S = 0.20 mm` → `50.09 Ω`) | 4-layer 13 mil microstrip (`≈50 Ω`) | Both designs are properly impedance-matched; RPi 5 design achieves it in 2 layers. |
| **Camera Interfaces** | Dual 4-lane MIPI CSI/DSI + USB 3.0 | Dual 2-lane MIPI CSI + USB 3.0 | RPi 5 supports higher-bandwidth CSI cameras and `picamera2` / `libcamera` out of the box. |
| **Active Cooling** | Low-profile Active Cooler (~₹500), quiet PWM fan | Large passive heatsink; fan is extra, high heat in vehicle enclosure | RPi 5 thermal management is well-documented and already integrated with `SystemWatchdog`. |

---

### 3.2 Software, OS & Codebase Compatibility

This is the **single biggest blocker** against the Jetson Nano B01 for `RTQI_SW`.

| Layer | Raspberry Pi 5 (8 GB) | Jetson Nano B01 (4 GB) | Impact on `RTQI_SW` |
| :--- | :--- | :--- | :--- |
| **OS & Kernel** | **Raspberry Pi OS 64-bit (Debian 12 Bookworm)**, Linux 6.6 LTS, security patches active | **L4T R32.7.x (Ubuntu 18.04 Bionic)**, Linux 4.9 — **Standard & ESM EOL** | Ubuntu 18.04 is a major security, TLS/OpenSSL, and driver liability for any commercial/field deployment. |
| **Python Version** | **Python 3.11+** natively | **Python 3.6** natively (3.8 max via manual PPA/build) | Modern `RTQI_SW` typing, `ultralytics>=8.3.0`, `PySide6>=6.7.0`, `numpy>=1.26.0`, `pytest>=8.0.0` **will not pip-install** cleanly on Jetson Nano B01. |
| **AI Framework & Model** | `ultralytics` + **NCNN** (`yolov12n_pothole_ncnn_model`) or **ONNX Runtime** (native ARM NEON/FP16) | **TensorRT 8.2.1** max (JetPack 4.6) / CUDA 10.2 | `YOLOv12` uses newer operators/attention blocks; getting it cleanly exported and running on TensorRT 8.2 / CUDA 10.2 requires major workarounds or downgrading to `YOLOv5`/`YOLOv7-tiny`/`YOLOv8n`. |
| **GUI (`PySide6`)** | Works natively via pip/apt (though **headless** recommended on-vehicle) | `PySide6>=6.7.0` wheels unavailable for Python 3.6/3.8 + old glibc | On RPi 5 you get full compatibility; on Nano you must drop PySide6 entirely. |
| **Camera Stack** | `python3-picamera2` + `libcamera` (modern, maintained) | `nvarguscamerasrc` GStreamer pipeline (older) | `RTQI_SW` already targets `picamera2` directly. |
| **Existing Repo Readiness** | `RPi5_HAT` (KiCad, 18/18 circuit pass, 11/11 integrity pass) + `RTQI_SW` tuned for RPi 5 | `Jetson_HAT` (Altium binary only) + `RTQI_SW` **not compatible** without major rewrite | Massive engineering-time advantage for RPi 5. |

> [!WARNING]
> **Critical Note on `YOLOv12`:**  
> `YOLOv12n` uses Area Attention (`A2C2f`), which is heavier on CPU/older GPUs than pure CNN architectures like `YOLOv8n` or `YOLO11n`. On **both** platforms, you should benchmark `YOLOv12n` against **`YOLO11n` / `YOLOv8n`** (exported to NCNN @ `imgsz=416` or `320` on RPi 5). If you need to hit ≥10–15 FPS on RPi 5 CPU alone, `YOLO11n`/`YOLOv8n` NCNN will typically run **~1.4–2× faster** than `YOLOv12n` with comparable pothole mAP.

---

### 3.3 Expected Performance, CPU Load, RAM & Thermals

All figures below are realistic engineering estimates for a **single 720p camera stream** running the `RTQI_SW` pipeline (`Capture` + `Sensor @ 10 Hz` + `Detection + ByteTrack` + `Async JPEG/SQLite`), with the caveat that exact numbers **must** be bench-verified with your trained pothole weights on target hardware.

| Metric | RPi 5 (4 GB) — Headless (`NCNN`, `imgsz=416`) | RPi 5 (8 GB) — CPU (`NCNN`, `imgsz=416`) | RPi 5 (8 GB) — CPU (`NCNN`, `imgsz=320`) | RPi 5 (8 GB) + Hailo-8L AI HAT+ (Optional) | Jetson Nano B01 (4 GB) — TRT FP16 (`YOLOv8n`/`v5n`, `imgsz=416`)* |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Expected FPS (`YOLOv12n`)** | ~4 – 7 FPS *(same CPU)* | ~4 – 7 FPS | ~7 – 11 FPS | Check op support (`YOLO11n/v8n`: **25–30 FPS**) | Likely fails/slow on `YOLOv12` A2C2f ops |
| **Expected FPS (`YOLOv8n` / `YOLO11n`)** | ~8 – 12 FPS *(same CPU)* | ~8 – 12 FPS | ~12 – 18 FPS | **25 – 30+ FPS** (camera-limited) | ~12 – 20 FPS (if TensorRT 8.2 engine builds) |
| **CPU Load (4 cores, headless)** | **75% – 95%** (sustained) | **75% – 95%** (sustained) | **65% – 85%** (sustained) | **20% – 35%** (capture + tracking + DB only) | **40% – 60%** (CPU pre/post + Python + ByteTrack) |
| **CPU Load (with PySide6 GUI)** | **85% – 100%** *(do not use w/ GUI)* | **85% – 100%** *(avoid in vehicle)* | **75% – 95%** *(avoid in vehicle)* | **35% – 50%** | Likely OOM / severe frame drop |
| **RAM Required (Headless)** | **~1.1 – 1.8 GB** *(~2.2–2.9 GB free)* | **~1.1 – 1.8 GB** | **~1.0 – 1.6 GB** | **~1.2 – 1.9 GB** | **~2.3 – 3.1 GB** (incl. CUDA/TRT runtime) |
| **RAM Required (With PySide6 GUI)** | **~1.8 – 2.7 GB** *(tight if browser/VNC open)* | **~1.8 – 2.7 GB** | **~1.7 – 2.5 GB** | **~1.9 – 2.8 GB** | **~3.2 – 3.8 GB** *(swap thrashing risk)* |
| **Recommended Min RAM** | **4 GB OK (headless only)** | **8 GB (ideal dev + prod)** | **8 GB** (4 GB viable headless) | **8 GB** | 4 GB (hard ceiling, cannot upgrade) |
| **SoC Temp (Active Cooler, 30°C amb.)** | ~55 – 68°C (safe below 75°C warn) | ~55 – 68°C (safe below 75°C warn) | ~52 – 64°C | ~50 – 62°C | ~55 – 75°C (heatsink-dependent) |
| **Vehicle Hot-Cabin Risk (45°C amb.)** | Needs active fan + airflow; watchdog @ 80°C | Needs active fan + airflow; watchdog kicks in @ 80°C | Moderate | Low | High (passive stock heatsink throttles fast) |

*\*Jetson Nano B01 figure assumes downgrading from `YOLOv12n` to a CNN-only model compatible with TensorRT 8.2.*

**Is 8–15 FPS enough for pothole detection in a moving vehicle?**
- At **40 km/h (11.1 m/s)**, a forward-looking road camera typically keeps a pothole in the usable FOV for **~1.0 to 1.5 seconds**.
- At **10 FPS**, ByteTrack sees the pothole **10–15 times** — plenty to pass `min_confirm_frames: 3` cleanly and capture a sharp evidence frame.
- Above **60 km/h (16.7 m/s)**, you either want **15–30 FPS** (via `imgsz=320` + `YOLO11n`, or an AI HAT+ / Orin Nano Super) and fast shutter speed to prevent motion blur.

---

### 3.4 Power Consumption & Vehicle Electrical Design

| Parameter | Raspberry Pi 5 (8 GB) | Jetson Nano B01 (4 GB) | Notes |
| :--- | :--- | :--- | :--- |
| **Idle Power** | **~2.7 – 3.2 W** | **~2.0 – 3.0 W** (5 W mode) | Similar at idle. |
| **Typical RTQI Workload** | **~6 – 9 W** (CPU inference + camera + GNSS/IMU) | **~7 – 10 W** (10 W mode, MAXN) | Very comparable; RPi 5 delivers much more CPU throughput per watt. |
| **Peak Power (Boot / Burst / USB Load)** | **~12 – 15 W** *(up to 25 W w/ full 5 V/5 A PD + NVMe + USB)* | **~10 – 12 W** (barrel jack 5 V/4 A recommended) | RPi 5 prefers **5.10 V / 5 A** (handled by your `RPi5_HAT` `R14 = 97.6 kΩ`). |
| **USB-C / Supply Pitfall** | Without 5 A PD negotiation, RPi 5 limits USB peripheral current (600 mA), though headless CSI + HAT works well. | Micro-USB 5 V/2 A causes **brownouts** under AI load; requires barrel jack 5 V/4 A. | Your `Rev2_Prod` / `Rev1_2Layer` buck (`LM76005RNPR`, startup ~11.4 V on `V_BUS`) solves vehicle **12 V / 3S** supply on both — **bench verification under full peak load is mandatory**. |
| **Powering Host via HAT (`J5`)** | Keep `J5` **OPEN** during bench dev w/ official RPi5 PD PSU; verify transient droop before closing `J5` in vehicle. | Same rule on `J5` (`5V_JETSON_HDR`). | Both HATs share the ideal-diode architecture (`J3` XT30 + `J4` USB-C PD). |
| **Car Battery Drain (60 Ah 12 V)** | ~0.7 A @ 12 V (~8.5 W avg) → ~80+ hrs theoretical | ~0.8 A @ 12 V (~9.5 W avg) → ~75 hrs theoretical | For production, add ignition-switched ACC sense + clean shutdown so parked vehicles never drain the battery. |

---

### 3.5 Costing Comparison (All Figures in INR ₹)

From [COST_ESTIMATE_REPORT.md](file:///c:/Users/dell/Downloads/PersonalDriveFolder/IIITS-Project/RTQI_IIITS/RTQI_HW/PCB_Manufacture_Estimate/COST_ESTIMATE_REPORT.md) (`₹92.90 / USD`):

#### A. Custom HAT Manufacturing (1× Populated Board, Existing Repo Estimates)

| Scenario | Jetson HAT (4-Layer, `100×79 mm`) | RPi5 HAT+ (2-Layer, `65×56 mm`) | Delta (RPi5 vs Jetson) |
| :--- | :---: | :---: | :--- |
| **Raw BOM Only (LCSC)** | ₹6,753 | ₹6,826 | +₹73 (adds `CAT24C32` EEPROM) |
| **Raw BOM Only (India Domestic)** | ₹10,342 | ₹10,524 | +₹182 |
| **All-In Prototype (JLCPCB + LCSC, 5-pc MOQ)** | **₹27,100** | **₹27,734** | +₹634 *(includes 45W+ PD PSU for RPi5)* |
| **All-In Prototype (India Domestic — LionCircuits)** | **₹33,399** | **₹30,274** | **−₹3,125 cheaper on RPi5** |

> [!TIP]
> **Immediate Cost-Down Lever (Both Designs):**  
> Replacing Samtec `J6` `ESQ-120-44-G-D` (~₹1,254–₹1,375) with a generic 15 mm stacking header (~₹111) saves **~₹1,200/board** immediately. At pilot volume (10–100 units), the **2-layer smaller `RPi5_HAT` (`65×56 mm`)** scales significantly cheaper than the 4-layer `Jetson_HAT` (`100×79 mm`).

#### B. Complete Edge Unit Estimate (Compute + Accessories + HAT, Excluding Camera/Enclosure)

*Note: SBC street prices in India fluctuate with stock/import duties; treat SBC lines as planning estimates.*

| Component | RPi 5 (4 GB) *(Budget Fleet)* | RPi 5 (8 GB) *(Recommended)* | RPi 5 (8 GB) + Hailo-8L *(Optional Tier 1.5)* | Jetson Nano B01 (4 GB) *(Legacy)* | Jetson Orin Nano Super (8 GB) *(Tier 2 Alt)* |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **SBC / Compute Module** | **~₹5,800 – ₹7,000** | ~₹8,000 – ₹9,500 | ~₹8,000 – ₹9,500 | ~₹14,000 – ₹22,000 *(scarce/markup)* | ~₹24,000 – ₹30,000 |
| **AI Accelerator** | ₹0 (CPU NCNN) | ₹0 (CPU NCNN) | ~₹6,500 – ₹8,000 | ₹0 | Included (67 TOPS) |
| **Active Cooler + 64–128 GB Industrial SD** | ~₹1,500 – ₹2,500 | ~₹1,500 – ₹2,500 | ~₹1,500 – ₹2,500 | ~₹1,500 – ₹2,500 | ~₹1,500 – ₹2,500 |
| **Custom RTQI HAT (Volume est. ~10–50 pcs)** | **~₹7,500 – ₹9,500** *(2-layer, generic header)* | **~₹7,500 – ₹9,500** *(2-layer, generic header)* | **~₹7,500 – ₹9,500** | **~₹9,500 – ₹12,500** *(4-layer, generic header)* | *Requires HAT redesign / carrier adapter* |
| **Estimated Unit Total (Ex-Cam/Enclosure/GST)** | **~₹14,800 – ₹19,000** | **~₹17,000 – ₹21,500** | **~₹23,500 – ₹29,500** | **~₹25,000 – ₹37,000** | **~₹35,000 – ₹45,000+** |

> [!TIP]
> **RPi 5 (4 GB) vs (8 GB) Decision Rule:** Use **8 GB** for development and initial field pilots (extra headroom for debugging, Docker, OTA, and future features). Once the software image is locked to **headless-only** for a fleet rollout, **4 GB** cuts **~₹2,000 – ₹2,500 per unit** (₹2,00,000 – ₹2,50,000 saved per 100 vehicles) with **identical CPU, FPS, power, and `RPi5_HAT`**.

---

## 4. Product Architecture Recommendation

```mermaid
flowchart TD
    A["Phase 1 — NOW (Proof of Concept & Field Pilot)"] --> B["Raspberry Pi 5 (8 GB) + Active Cooler"]
    B --> C["RPi5_HAT (Rev1_2Layer, 2-Layer FR-4)"]
    C --> D["Headless RTQI_SW (systemd)<br/>NCNN @ imgsz=416 / 320"]
    D --> E{"Field Benchmark<br/>Meets Speed & FPS Target?"}
    E -- "Yes (Urban/Campus 15-45 km/h)" --> F["Freeze v1.0 BOM & Deploy Pilot<br/>Replace Samtec J6 (~₹1,200 saved)"]
    E -- "Need 30 FPS / Highway / Multi-Cam" --> G["Phase 2A: Add Hailo-8L AI HAT+<br/>(Keeps RPi5 + RPi5_HAT intact!)"]
    E -- "Need VLM / Segmentation / Heavy AI" --> H["Phase 2B: Migrate Next-Gen SKU<br/>to Jetson Orin Nano Super (8 GB)"]
```

### Concrete "Best Approach as of Now" (Actionable Plan)

1. **Commit to Raspberry Pi 5 (8 GB) as the v1.0 Product Platform.**  
   Freeze `Jetson_HAT` (`Jetson Nano B01`) as reference/legacy only — do **not** order new PCBs or spend engineering hours backporting `RTQI_SW` to Ubuntu 18.04 / Python 3.6 / JetPack 4.6.
2. **Fabricate `RPi5_HAT` (`Rev1_2Layer`) first** — take the India Domestic (LionCircuits) or JLCPCB+LCSC route, and **swap `J6` to the generic 15 mm stacking header** (~₹1,200/board savings) unless high-cycle mating is required.
3. **Run `RTQI_SW` in Headless Mode (`--headless` via `systemd`) on the vehicle.**  
   Do **not** run the PySide6 GUI inside the moving vehicle; offload the dashboard/report viewer to a laptop/web server consuming the synced SQLite/REST API. This saves ~0.7–1.0 GB RAM and ~10–15% CPU immediately.
4. **Benchmark `YOLO11n` / `YOLOv8n` NCNN vs `YOLOv12n` NCNN on RPi 5.**  
   Export both at `imgsz=416` and `imgsz=320`. Pick the fastest model that meets your precision/recall target on your actual pothole dataset.
5. **Close the 3 known integration gaps before road testing:**
   - **Sensor Driver Gap:** Port the `ISM330DHCX` (SPI0) + `IIS2MDC` (sensor hub I²C) + `DS3231` (RTC) + `NEO-F10N` (`pps-gpio` `/dev/pps0`) code from `RPi5_HAT/POC/rtqi_rpi5_hat_poc.py` into `RTQI_SW/sensors/`.
   - **Power Bench Test:** Load-test the `LM76005RNPR` 5.10 V buck with RPi 5 under full CPU + camera + GNSS load before closing `J5` in a vehicle.
   - **SD Card Reliability:** Use **High-Endurance / Industrial microSD** cards (or enable read-only overlayfs + dedicated data partition / NVMe) to prevent corruption on sudden vehicle power loss.
6. **Keep a clean upgrade path:**  
   - **Tier 1 (Now):** RPi 5 (8 GB) + `RPi5_HAT` → covers campus, municipal, and city-speed road surveys (~₹17,000–₹21,500 pilot unit cost).
   - **Tier 1.5 (If FPS bottlenecked):** Add **Hailo-8L AI HAT+** — zero software OS change, keeps `RPi5_HAT` concept (verify mechanical stacking clearance with FPC slot/standoffs).
   - **Tier 2 (Future Enterprise SKU):** Skip classic Jetson Nano entirely and jump straight to **Jetson Orin Nano Super (8 GB)** if you ever need multi-camera, semantic segmentation, or depth-based severity estimation on-device.

---

## 5. Key Risks & Mitigations

| Risk | Likelihood | Mitigation |
| :--- | :---: | :--- |
| **`YOLOv12n` CPU latency too slow on RPi 5** | High | Benchmark `YOLO11n` / `YOLOv8n` NCNN @ `imgsz=320/416`; keep `PotholeDetector` backend-agnostic. |
| **Motion blur & rolling shutter at >40 km/h** | Medium-High | Use fast fixed shutter exposure (outdoor), rigid windshield/roof mount, and consider global shutter camera (`IMX296`/GS) if highway speeds are required. |
| **Sudden vehicle power-off corrupts SQLite / SD card** | Medium | Already using SQLite `WAL` mode; add ACC ignition sense + brief supercap/UPS hold-up or read-only rootfs. |
| **`RPi5_HAT` 2-layer buck thermal/EMI under 5 A peak** | Medium | Complete bench load/ripple/thermal test on `LM76005RNPR` with `J5` open first, then closed under RPi 5 load. |
| **Thermal throttling in parked/hot Indian summer cabin** | Medium | Mandatory active PWM cooler + ventilated enclosure + `SystemWatchdog` adaptive `throttle_frame_skip`. |
