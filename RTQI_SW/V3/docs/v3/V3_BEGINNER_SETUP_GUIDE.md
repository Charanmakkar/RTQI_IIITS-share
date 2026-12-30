# RTQI_SW V3 — Step-by-Step Beginner Setup & Run Guide

> **Who is this for?** Anyone cloning this repository for the first time who wants to go from a fresh Raspberry Pi 5 (or Linux/Windows PC) to a working pothole-detection system in one go — no prior experience assumed.

![RTQI_SW V3 Lifecycle Scripts](../images/v3_lifecycle_scripts.png)

---

## 1. What RTQI_SW V3 Does

**RTQI_SW V3** watches a camera or video feed, detects road potholes in real time using a YOLO object detector accelerated with **NCNN** on Raspberry Pi 5, tracks each pothole with **ByteTrack** so it is **counted only once**, attaches **GPS** and **IMU (accelerometer/gyro)** readings, saves annotated JPEG evidence to `results/images/YYYY-MM-DD/`, and logs everything into a local SQLite database (`data/rtqi.db`).

![RTQI_SW V3 Multi-Threaded Architecture](../images/v3_architecture_flowchart.png)

### How V3 looks when running
````carousel
![RTQI_SW V3 Live Detection GUI](../images/v3_gui_live_screenshot.png)
<!-- slide -->
![RTQI_SW V3 Analytics & Reports Dashboard](../images/v3_gui_dashboard_screenshot.png)
<!-- slide -->
![RTQI_SW V3 Real FrameAnnotator HUD Output](../images/v3_hud_preview.png)
````

> **Note:** The GUI screenshots and road preview above are generated directly by V3's real PySide6 `MainWindow` and `FrameAnnotator` (`detection/annotator.py`) using illustrative sample data.

---

## 2. What You Need Before Starting

| Item | Minimum / Recommended |
|---|---|
| **Computer** | **Raspberry Pi 5** (4 GB or 8 GB, active cooler recommended) running **Raspberry Pi OS 64-bit (Bookworm/Trixie)** — *or* Windows 10/11 / Ubuntu Linux PC for dev |
| **Python** | Python `3.10+` (verified on RPi5 with Python `3.13.5`) |
| **Storage** | At least 3–5 GB free disk space (high-endurance microSD or NVMe for vehicle use) |
| **Internet** | Needed once during `./setup.sh` to download Python packages |
| **Camera** *(for live mode)* | USB webcam (`/dev/video0`), Raspberry Pi CSI Camera (`picamera2`), RTSP IP camera, or a local `.mp4` video placed in `sample_inputs/` |
| **Sensors** *(optional)* | Serial NMEA GPS (`/dev/ttyAMA0` or `/dev/ttyUSB0`) and I²C IMU MPU6050/MPU9250 (`/dev/i2c-1`). Without hardware, switch modes to `static` or `mock_route` / `mock_vibration`. |

---

## 3. One-Command Setup (Recommended for Linux / Raspberry Pi 5)

Copy/clone the repo, enter `V3`, and run **`./setup.sh`**:

```bash
cd /home/pi/RTQI_SW/V3
chmod +x *.sh
./setup.sh
```

### What `./setup.sh` does automatically (6 steps)
1. **Checks OS packages (`apt`)**: Installs `python3-full`, `python3-venv`, and (on ARM/RPi5) `python3-picamera2` if missing.
2. **Creates `.venv`**: Runs `python3 -m venv --system-site-packages .venv` so apt-installed `picamera2` is accessible inside the isolated virtual environment.
3. **Installs all Python libraries**:
   - On **ARM64 / RPi5**: installs [`requirements-rpi5.txt`](../../requirements-rpi5.txt) (CPU-only PyTorch `2.16.0+cpu`, OpenCV, Ultralytics, PySide6, Matplotlib, PyYAML, Pytest, ONNX Runtime, **NCNN**, `portalocker`, `pyserial`, `pynmea2`, `smbus2`, `psutil`, `reportlab`, `pypdf`).
   - On **x86 Linux**: installs [`requirements.txt`](../../requirements.txt) plus `reportlab`, `psutil`, `pypdf`, and `onnxruntime`.
4. **Prepares directories & permissions**: Ensures `data/models/`, `results/images/`, `results/reports/`, `results/logs/`, and `sample_inputs/` exist and marks all `*.sh` scripts executable.
5. **Exports the model (if needed)**: If `data/models/yolo11n_pothole.pt` exists and the exported NCNN folder (on ARM) or `.onnx` file (on x86) is missing, automatically runs `scripts/export_model.py` at `imgsz=416`.
6. **Verifies everything**: Imports every required library and runs the full automated test suite (`python -m pytest tests -q` — expected: **`23 passed`**).

### Useful `./setup.sh` flags
```bash
./setup.sh --skip-apt       # Skip sudo apt package checks
./setup.sh --skip-export    # Skip automatic .pt -> NCNN/ONNX export
./setup.sh --skip-test      # Skip pytest verification
./setup.sh --imgsz 320      # Export NCNN/ONNX at 320 instead of 416 (higher FPS)
./setup.sh --help           # Show usage summary
```

> **Windows 10/11 Setup:**
> ```bat
> python -m venv .venv
> .venv\Scripts\activate
> pip install -r requirements.txt reportlab psutil pypdf onnxruntime
> python scripts\export_model.py --format onnx --imgsz 416
> python -m pytest tests -q
> ```

---

## 4. Check Your Model Weights

Look inside `data/models/`:
```bash
ls -lh data/models/
```
You should see:
- `yolo11n_pothole.pt` — master PyTorch weights (`5.2 MB`, single class `0: pothole`).
- `yolo11n_pothole_ncnn_model/` — exported **NCNN** artifact for Raspberry Pi 5 (`9.2 MB`, `imgsz=416`), containing:
  - `model.ncnn.param`
  - `model.ncnn.bin`
  - `metadata.yaml`
  - `model_ncnn.py`

> **Already included?** In this V3 workspace, both `yolo11n_pothole.pt` and `yolo11n_pothole_ncnn_model/` are already built and verified. If you want to swap in a different `.pt` file, see [V3 Configuration & Model Guide](V3_CONFIGURATION_AND_MODEL_GUIDE.md#6-how-to-change-or-replace-the-pt-model-file).

---

## 5. Independent Control Scripts (Start / Restart / Stop)

V3 ships **4 independent control scripts** (plus the original all-in-one [`rtqi.sh`](../../rtqi.sh) and Windows [`rtqi.bat`](../../rtqi.bat)):

| Action | Command | Default Config | What It Does |
|---|---|---|---|
| **Setup (once)** | `./setup.sh` | — | Creates `.venv`, installs all libs, exports NCNN, runs `pytest` |
| **Start Headless** | `./start_headless.sh` | `config/settings.rpi5.yaml` | Starts background CLI detection (`--headless`), writes `rtqi.pid` & `rtqi.mode` |
| **Start GUI** | `./start_gui.sh` | `config/settings.yaml` | Starts PySide6 desktop GUI (Live Monitor + Dashboard), checks `DISPLAY`/`WAYLAND_DISPLAY` |
| **Restart** | `./restart.sh` | *Last used mode & config* | Stops cleanly, waits 1s, restarts in last mode (or pass `headless` / `gui`) |
| **Stop** | `./stop.sh` | — | Sends `SIGTERM`, waits up to 5s to flush DB/images, `SIGKILL` fallback if hung |

### Examples
```bash
# 1. Start headless (recommended for Raspberry Pi 5 on a vehicle)
./start_headless.sh

# 2. Start headless with a custom YAML config
./start_headless.sh config/settings.yaml

# 3. Start GUI on a monitor / VNC desktop
./start_gui.sh

# 4. Restart in the SAME mode you started previously (great after editing YAML)
./restart.sh

# 5. Switch from headless to GUI (or vice versa)
./restart.sh gui
./restart.sh headless

# 6. Stop cleanly
./stop.sh
```

> **Windows (`rtqi.bat`) equivalents:**
> `rtqi.bat start` (GUI) • `rtqi.bat start headless` • `rtqi.bat status` • `rtqi.bat restart` • `rtqi.bat stop`

---

## 6. How to Verify It Is Actually Detecting & Working

### Step A — Check live logs
```bash
# Lifecycle events (START / STOP / RESTART) + stdout/stderr
tail -n 30 results/logs/runtime.log

# Structured Python application log (follow live with -f)
tail -f results/logs/rtqi.log
```
**Good signs in `results/logs/rtqi.log`:**
- `Loading YOLO11n model from data/models/yolo11n_pothole_ncnn_model (backend=ncnn, imgsz=416)`
- `RTQIPipeline started (session_id=...)`
- **NO** warning saying `Model weights not found ... Running in dry-run mode`

### Step B — Check process status
```bash
./rtqi.sh status
# Output: [RUNNING] RTQI_SW PID=... | Log: /home/pi/RTQI_SW/V3/results/logs/runtime.log
```

### Step C — Run the automated test suite
```bash
.venv/bin/python -m pytest tests/ -v
```
Expected result: **`23 passed`** (0 failed).

### Step D — Test without a physical camera (offline video)
1. Copy any pothole road video to `sample_inputs/road_test.mp4`.
2. In `config/settings.yaml` (or `config/settings.rpi5.yaml`), set:
   ```yaml
   camera:
     source: "sample_inputs/road_test.mp4"
     loop_video_file: true
   sensors:
     gps:
       mode: "mock_route"
     imu:
       mode: "mock_vibration"
   ```
3. Run `./restart.sh gui` (or `./restart.sh headless`).
4. Check `results/images/<today>/` for annotated JPEGs and open the **Analytics & Reports Dashboard** tab in GUI mode to see the table, GPS scatter plot, and **Export CSV / Export PDF** buttons.

---

## 7. Quick Troubleshooting (Beginner FAQ)

| Problem | Cause | Exact Fix |
|---|---|---|
| `Permission denied: ./setup.sh` | Missing execute bit | Run `chmod +x *.sh` |
| `externally-managed-environment` error | Running system `pip3` instead of `.venv` | Always use `./setup.sh` or `.venv/bin/python -m pip ...` |
| `Model weights not found ... dry-run mode` | Missing `.pt` or `_ncnn_model` | Place `.pt` in `data/models/` and run `.venv/bin/python scripts/export_model.py --format ncnn --imgsz 416` |
| `Camera unavailable; retrying in 3.0s...` | No USB webcam at `/dev/video0` or CSI camera not selected | Check `ls /dev/video0` (USB) or set `camera.source: "picamera2"` (CSI) |
| `Neither DISPLAY nor WAYLAND_DISPLAY is set` | Running `./start_gui.sh` over plain SSH | Use `./start_headless.sh`, VNC desktop, or `DISPLAY=:0 ./start_gui.sh` |
| `I2C IMU unavailable ([Errno 2] or [Errno 11])` | IMU not wired, wrong address, or I²C disabled | Enable I²C in `sudo raspi-config`, check `i2cdetect -y 1`, or set `imu.mode: "static"` / `"mock_vibration"` |
| `GPS serial unavailable` | GPS module unplugged or wrong port | Check `ls /dev/ttyAMA* /dev/ttyUSB*`, or set `gps.mode: "static"` / `"mock_route"` |
| `.venv/bin/pip: bad interpreter` | `.venv` was copied from another folder path | Re-run `rm -rf .venv && ./setup.sh` (or use `.venv/bin/python -m pip`) |
| `.venv/bin/pytest` shows `ModuleNotFoundError: core` | Direct `pytest` omits cwd from `sys.path` | Always run `.venv/bin/python -m pytest tests/ -v` |
| Thermal warning / throttling (`[THROTTLE]`) | RPi5 SoC ≥ `80°C` | Check active cooler fan & airflow; or export & switch to `imgsz: 320` |

---

## 8. Optional: Auto-Start Headless on Boot (`systemd`)

```bash
sudo tee /etc/systemd/system/rtqi-sw.service > /dev/null <<'EOF'
[Unit]
Description=RTQI_SW V3 Headless Pothole Detection
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/RTQI_SW/V3
ExecStart=/home/pi/RTQI_SW/V3/.venv/bin/python -u /home/pi/RTQI_SW/V3/main.py --headless --config config/settings.rpi5.yaml
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now rtqi-sw.service
sudo systemctl status rtqi-sw.service
```

> **Next Step:** Read the complete [V3 Configuration & Model Switching Guide](V3_CONFIGURATION_AND_MODEL_GUIDE.md) to learn every single YAML setting, threshold, mode recipe, and how to swap `.pt` models.
