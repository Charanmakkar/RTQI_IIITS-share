# Configuration & Usage Guide (V3)

> For **every single YAML key, threshold, mode recipe, and step-by-step `.pt` model switching**, see the dedicated **[V3 Configuration & Model Switching Guide](../v3/V3_CONFIGURATION_AND_MODEL_GUIDE.md)** and **[V3 Beginner Setup Guide](../v3/V3_BEGINNER_SETUP_GUIDE.md)**.

![RTQI_SW V3 Configuration Map](../images/v3_config_map.png)

## 1. Running RTQI_SW V3

### Independent Control Scripts (Linux / Raspberry Pi 5)
```bash
./setup.sh            # One-command setup: apt, .venv, deps, NCNN export, pytest
./start_headless.sh   # Headless production mode (default: config/settings.rpi5.yaml)
./start_gui.sh        # PySide6 GUI mode (default: config/settings.yaml)
./restart.sh          # Restart using last mode & config (or pass 'headless' / 'gui')
./stop.sh             # Graceful stop (SIGTERM + 5s drain + SIGKILL fallback)
```

### Direct Python Commands
```bash
# GUI Mode (Dev / Desktop)
.venv/bin/python main.py --config config/settings.yaml

# Headless Mode (RPi5 Production)
.venv/bin/python main.py --headless --config config/settings.rpi5.yaml
```
Handles `SIGINT` / `SIGTERM` cleanly, flushing queued evidence to disk and SQLite before exiting.

- **Live Detection Tab**: Click **Start Live Detection** to begin streaming, tracking, and saving confirmed pothole evidence. Click **Stop** to end the session cleanly.
- **Analytics & Reports Dashboard Tab**: Filter stored potholes by **Min/Max Latitude**, **Min/Max Longitude**, **Min Confidence**, and **Min Impact G**. Click any row to inspect the saved evidence JPEG and full GPS/IMU telemetry side-by-side, or click **Export CSV** / **Export PDF**.

````carousel
![Live Detection Tab](../images/v3_gui_live_screenshot.png)
<!-- slide -->
![Analytics & Reports Dashboard Tab](../images/v3_gui_dashboard_screenshot.png)
````

---

## 2. Verified Current Defaults (`settings.yaml` vs `settings.rpi5.yaml`)

| Section / Key | `config/settings.yaml` | `config/settings.rpi5.yaml` | Description |
|---|---|---|---|
| `app.device_name` | `"win10-dev"` | `"rpi5-unit-01"` | Identifier recorded in `sessions` table |
| `app.headless` | `false` | `true` | Force CLI headless mode |
| `camera.source` | `0` | `0` | `0`/`1` (USB), `"picamera2"` (CSI), video path, or `"rtsp://..."` |
| `camera.width × height` | `1280 × 720` | `640 × 480` | Capture resolution (`MJPG`, `CAP_BUFFERSIZE=1`) |
| `camera.target_fps` | `30` | `30` | Target capture FPS |
| `detector.model_path` | `"data/models/yolo11n_pothole.pt"` | `"data/models/yolo11n_pothole_ncnn_model"` | Weights path (`.pt`, `.onnx`, or `*_ncnn_model`) |
| `detector.backend` | `"auto"` | `"ncnn"` | `"auto"` (ARM: `ncnn>onnx>pt`), `"pytorch"`, `"onnx"`, `"ncnn"` |
| `detector.device` | `"auto"` | `"cpu"` | `"auto"`, `"cpu"`, or `"cuda:0"` |
| `detector.imgsz` | `416` | `416` | Must match NCNN/ONNX export size |
| `detector.conf_threshold` | `0.35` | `0.35` | Minimum detection confidence |
| `detector.iou_threshold` | `0.45` | `0.45` | NMS IoU threshold |
| `detector.target_classes` | `["pothole"]` | `["pothole"]` | Empty list `[]` = accept all model classes |
| `tracker.min_confirm_frames` | `3` | `3` | Frames a `track_id` must persist before counting |
| `sensors.gps.mode` | `"static"` | `"serial_nmea"` | `"static"`, `"mock_route"`, or `"serial_nmea"` |
| `sensors.gps.serial_port` | `"COM3"` | `"/dev/ttyAMA0"` | Serial device path |
| `sensors.imu.mode` | `"static"` | `"i2c_mpu6050"` | `"static"`, `"mock_vibration"`, `"i2c_mpu6050"`, `"i2c_mpu9250"` |
| `storage.db_path` | `"data/rtqi.db"` | `"data/rtqi.db"` | SQLite WAL database |
| `storage.jpeg_quality` | `88` | `88` | JPEG quality (`1–100`) |
| `safety.queue_max_frames` | `2` | `2` | Drop-oldest capture queue size |
| `safety.min_free_disk_mb` | `500` | `500` | Disk-space guard threshold |
| `safety.rpi_temp_warn_c / throttle_c` | `75.0 / 80.0` | `75.0 / 80.0` | Thermal warning & throttling thresholds (°C) |

### Measured Raspberry Pi 5 Benchmark (`aarch64`, CPU)

| Backend / `imgsz` | Avg Latency | FPS | Speedup vs `.pt @ 416` |
|---|---:|---:|---:|
| **`NCNN @ 416` (V3 default)** | **30.3 ms** | **33.0 FPS** | **3.95× faster** |
| `PyTorch .pt @ 320` | 79.4 ms | 12.6 FPS | 1.51× faster |
| `PyTorch .pt @ 416` | 119.7 ms | 8.4 FPS | 1.00× (baseline) |
| `PyTorch .pt @ 640` | 266.1 ms | 3.8 FPS | 0.45× |

Export weights with:
```bash
.venv/bin/python scripts/export_model.py --format ncnn --imgsz 416
```

---

## 3. Troubleshooting
- **`[NO WEIGHTS - DRY RUN]` shown in HUD**: Place trained weights at `data/models/yolo11n_pothole.pt` and run `scripts/export_model.py --format ncnn --imgsz 416`.
- **Camera unavailable**: Verify `camera.source` (`0` for USB, `"picamera2"` for RPi5 CSI, or a valid video path). `CaptureWorker` retries every `reconnect_delay_sec`.
- **Dashboard shows 0 rows**: Ensure a detection session ran and confirmed potholes, then click **Apply / Refresh** or **Reset**.
- **More fixes**: See [V3 Beginner Setup Guide — Troubleshooting](../v3/V3_BEGINNER_SETUP_GUIDE.md#7-quick-troubleshooting-beginner-faq).
