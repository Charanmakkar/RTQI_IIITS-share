# RTQI_SW V3 — Complete Configuration, Modes & Model Switching Guide

This guide documents **every single configuration key, default value, threshold, CLI flag, operating mode, and model replacement workflow** in **RTQI_SW V3** — verified directly against [`core/config_loader.py`](../../core/config_loader.py), [`config/settings.yaml`](../../config/settings.yaml), [`config/settings.rpi5.yaml`](../../config/settings.rpi5.yaml), [`config/bytetrack.yaml`](../../config/bytetrack.yaml), and [`detection/detector.py`](../../detection/detector.py).

![RTQI_SW V3 Complete Configuration Map](../images/v3_config_map.png)

---

## 1. Configuration Files Overview

| File | Default Used By | Purpose |
|---|---|---|
| [`config/settings.yaml`](../../config/settings.yaml) | `./start_gui.sh`, `python main.py` | Development / GUI profile (`1280×720`, `backend: "auto"`, static sensors) |
| [`config/settings.rpi5.yaml`](../../config/settings.rpi5.yaml) | `./start_headless.sh`, `./rtqi.sh start` | Raspberry Pi 5 headless production profile (`640×480`, `backend: "ncnn"`, live GPS/IMU) |
| [`config/bytetrack.yaml`](../../config/bytetrack.yaml) | Referenced by `tracker.tracker_config` | ByteTrack multi-object tracking & association thresholds |

> **Rule of thumb:** After editing any `.yaml` file, apply changes immediately by running `./restart.sh`.

---

## 2. CLI Flags Reference

### `main.py`
| Flag | Default | Description |
|---|---|---|
| `--config <path>` | `config/settings.yaml` | Path to any YAML profile file |
| `--headless` | `false` | Forces headless CLI mode (no PySide6 window); also enabled if `app.headless: true` |
| `-V`, `--version` | — | Prints `RTQI_SW v1.0.0 (Phase-1) [<git_hash>]` and exits |

### `scripts/export_model.py`
| Flag | Default | Description |
|---|---|---|
| `--model <path>` | `settings.detector.model_path` | Path to master `.pt` PyTorch weights |
| `--format <fmt>` | `ncnn` | Target format: `ncnn` (ARM / RPi5) or `onnx` (x86 CPU) |
| `--imgsz <int>` | `settings.detector.imgsz` (`416`) | Static square input size baked into the exported model |
| `--half` | `false` | Export with FP16 half precision where supported *(Ultralytics 8.4 warns `half` is deprecated in favor of `quantize`)* |

---

## 3. Complete Key-by-Key Reference (Every Single YAML Setting)

### 3.1 `app` — Application Identity & Mode
| Key | Type | `settings.yaml` | `settings.rpi5.yaml` | Allowed Values & Effect |
|---|---|---|---|---|
| `app.name` | `str` | `"RTQI_SW"` | `"RTQI_SW"` | Displayed in window title and logs. |
| `app.version` | `str` | `"1.0.0"` | `"1.0.0"` | Recorded in `sessions.app_version` and GUI title. |
| `app.device_name` | `str` | `"win10-dev"` | `"rpi5-unit-01"` | Unique unit label stored in SQLite `sessions.device_name` (change per vehicle/unit). |
| `app.headless` | `bool` | `false` | `true` | If `true`, skips GUI even without `--headless`. |

---

### 3.2 `camera` — Video Capture Source & Buffering
| Key | Type | `settings.yaml` | `settings.rpi5.yaml` | Allowed Values & Effect |
|---|---|---|---|---|
| `camera.source` | `int \| str` | `0` | `0` | • `0`, `1`, ... → USB/built-in webcam index (`MJPG`, `CAP_PROP_BUFFERSIZE=1`, Windows tries `CAP_DSHOW` first)<br>• `"picamera2"` → Raspberry Pi CSI Camera Module (RGB→BGR)<br>• `"sample_inputs/road.mp4"` → Local video file<br>• `"rtsp://user:pass@ip:port/stream"` → IP camera stream |
| `camera.width` | `int` | `1280` | `640` | Capture frame width in pixels. `640×480` reduces CPU resize overhead on RPi5; `1280×720` gives sharper wide-screen GUI/evidence JPEGs. |
| `camera.height` | `int` | `720` | `480` | Capture frame height in pixels. |
| `camera.target_fps` | `int` | `30` | `30` | Requested camera FPS (also controls playback pacing for local video files: `sleep(1/target_fps)`). |
| `camera.reconnect_delay_sec` | `float` | `3.0` | `3.0` | Seconds to wait before retrying an unavailable/disconnected camera. |
| `camera.loop_video_file` | `bool` | `true` | `true` | When `source` is a local video file, rewind to frame 0 when reaching EOF. |

---

### 3.3 `detector` — YOLO Model, Backend & Thresholds
| Key | Type | `settings.yaml` | `settings.rpi5.yaml` | Allowed Values & Effect |
|---|---|---|---|---|
| `detector.model_path` | `str` | `"data/models/yolo11n_pothole.pt"` | `"data/models/yolo11n_pothole_ncnn_model"` | Path to `.pt`, `.onnx`, or `*_ncnn_model` directory. With `backend: "auto"`, stem is used to find sibling artifacts. |
| `detector.backend` | `str` | `"auto"` | `"ncnn"` | • `"auto"` → ARM: `ncnn > onnx > pt`; x86 CPU: `onnx > pt > ncnn`; CUDA: `pt > onnx > ncnn`<br>• `"ncnn"` → Force NCNN directory<br>• `"onnx"` → Force ONNX file<br>• `"pytorch"` → Force `.pt` weights |
| `detector.device` | `str` | `"auto"` | `"cpu"` | `"auto"`, `"cpu"`, or `"cuda:0"`. Passed to `model.track(device=...)` when not `"auto"`. |
| `detector.imgsz` | `int` | `416` | `416` | Inference resolution. **MUST match export size** for NCNN/ONNX! Lower (`320`) = faster; higher (`640`) = slower, more small-object detail. |
| `detector.conf_threshold` | `float` | `0.35` | `0.35` | Minimum detection confidence (`0.0–1.0`). Lower → more detections (higher recall, more false positives). Raise (e.g. `0.45–0.55`) to suppress false positives. |
| `detector.iou_threshold` | `float` | `0.45` | `0.45` | Non-Maximum Suppression (NMS) IoU overlap threshold (`0.0–1.0`). Lower suppresses overlapping boxes more aggressively. |
| `detector.target_classes` | `list[str]` | `["pothole"]` | `["pothole"]` | Case-insensitive class filter. **Empty list `[]` accepts ALL classes** defined in the model. Must match `model.names`! |
| `detector.fallback_to_mock_if_missing` | `bool` | `true` | `true` | If `true`, missing weights log a warning and run in dry-run mode (0 detections). If `false`, raises `FileNotFoundError` at startup. |

> **Severity Score Formula** (computed in [`core/pipeline.py`](../../core/pipeline.py)):
> ```python
> bump_bonus = max(0.0, imu.impact_g - 1.0) * 0.5
> severity_score = round(min(1.0, det.confidence * 0.7 + bump_bonus), 3)
> ```

---

### 3.4 `tracker` — Deduplication & Confirmation Gate
| Key | Type | `settings.yaml` | `settings.rpi5.yaml` | Allowed Values & Effect |
|---|---|---|---|---|
| `tracker.tracker_config` | `str` | `"config/bytetrack.yaml"` | `"config/bytetrack.yaml"` | Path to Ultralytics tracker YAML passed to `model.track(tracker=...)`. |
| `tracker.min_confirm_frames` | `int` | `3` | `3` | Number of frames a `track_id` must appear before counting as a unique pothole and saving evidence. Increase (`4–5`) to eliminate flicker; decrease (`1–2`) for very fast vehicles. |
| `tracker.dedup_cache_size` | `int` | `5000` | `5000` | Max number of counted `track_id` entries kept in the rolling LRU `OrderedDict`. Prevents unbounded memory growth on long drives. |
| `tracker.dedup_ttl_sec` | `float` | `300.0` | `300.0` | Seconds before an unseen `track_id` expires from the deduplication cache. Unconfirmed flicker IDs expire at `min(ttl, 30.0)` seconds. |

---

### 3.5 `sensors` — Polling, GPS & IMU Telemetry

#### Top-level `sensors`
| Key | Type | Both Profiles | Effect |
|---|---|---|---|
| `sensors.poll_rate_hz` | `float` | `10.0` | Background `SensorWorker` polling rate (`interval = 1.0 / max(1.0, poll_rate_hz)`). |

#### `sensors.gps`
| Key | Type | `settings.yaml` | `settings.rpi5.yaml` | Allowed Values & Effect |
|---|---|---|---|---|
| `gps.mode` | `str` | `"static"` | `"serial_nmea"` | • `"static"` → Fixed lat/lon/speed from config<br>• `"mock_route"` → Simulated ~500 m driving loop around `static_lat/lon`<br>• `"serial_nmea"` → Live UART/USB NMEA GPS (`$GPRMC`/`$GNRMC`/`$GPGGA`/`$GNGGA`) |
| `gps.static_lat` | `float` | `13.5556` | `13.5556` | Fallback / static latitude (and center of `mock_route`). |
| `gps.static_lon` | `float` | `80.0267` | `80.0267` | Fallback / static longitude (and center of `mock_route`). |
| `gps.static_speed_kmh` | `float` | `35.0` | `35.0` | Fixed speed (or baseline speed ±5 km/h for `mock_route`). |
| `gps.serial_port` | `str` | `"COM3"` | `"/dev/ttyAMA0"` | Windows: `"COM3"`, RPi5 UART: `"/dev/ttyAMA0"`, USB GPS: `"/dev/ttyUSB0"`. |
| `gps.baud_rate` | `int` | `9600` | `9600` | Serial baud rate (`9600` typical for NEO-6M/8M; check datasheet for `38400`/`115200`). |

#### `sensors.imu`
| Key | Type | `settings.yaml` | `settings.rpi5.yaml` | Allowed Values & Effect |
|---|---|---|---|---|
| `imu.mode` | `str` | `"static"` | `"i2c_mpu6050"` | • `"static"` → Fixed accel/gyro/mag values<br>• `"mock_vibration"` → Random road vibration with 8% bump spikes<br>• `"i2c_mpu6050"` / `"i2c_mpu9250"` → Live I²C read (`±2g` = `16384 LSB/g`, `±250°/s` = `131 LSB/°/s`, auto-reconnect every 5s) |
| `imu.axes` | `int` | `6` | `6` | `6` (accel + gyro) or `9` (accel + gyro + magnetometer — used by static/mock providers). |
| `imu.static_accel` | `list[float]` | `[0.02, -0.01, 9.81]` | `[0.02, -0.01, 9.81]` | `[ax, ay, az]` in m/s² for static mode. |
| `imu.static_gyro` | `list[float]` | `[0.0, 0.0, 0.0]` | `[0.0, 0.0, 0.0]` | `[gx, gy, gz]` in °/s for static mode. |
| `imu.static_mag` | `list[float]` | `[25.0, -5.0, 42.0]` | `[25.0, -5.0, 42.0]` | `[mx, my, mz]` in µT when `axes: 9`. |
| `imu.i2c_bus` | `int` | `1` | `1` | Linux I²C bus number (`/dev/i2c-1`). |
| `imu.i2c_address` | `int` (hex) | `0x68` | `0x68` | MPU6050/MPU9250 I²C address (`0x68` default, or `0x69` if AD0 pulled high). |
| `imu.bump_threshold_g` | `float` | `1.35` | `1.35` | Configured Z-axis G-force reference threshold in `IMUConfig` (kept in schema for bump severity calibration). |

> **Current driver note:** `I2CIMUProvider` reads MPU6050/MPU9250 registers (`PWR_MGMT_1=0x6B`, `ACCEL_XOUT_H=0x3B`, `GYRO_XOUT_H=0x43`). It does not yet implement custom `RPI-HAT` SPI `ISM330DHCX` / `IIS2MDC` / `DS3231` drivers; port those from `RTQI_HW` before live HAT road trials.

---

### 3.6 `storage` — SQLite Database, Evidence JPEGs & Reports
| Key | Type | Both Profiles | Effect |
|---|---|---|---|
| `storage.db_path` | `str` | `"data/rtqi.db"` | Path to SQLite WAL database (`sessions` & `pothole_events` tables). Auto-created. |
| `storage.results_dir` | `str` | `"results/images"` | Root folder for date-organized evidence JPEGs: `results/images/YYYY-MM-DD/s<session>_id<track>_<HHMMSS_ms>.jpg`. |
| `storage.reports_dir` | `str` | `"results/reports"` | Output directory for Dashboard CSV/PDF reports. |
| `storage.jpeg_quality` | `int` | `88` | OpenCV JPEG compression quality (`1–100`). Lower (`75–80`) saves disk space; higher (`92–95`) keeps sharper images. |
| `storage.save_raw_alongside` | `bool` | `false` | If `true`, also saves an unannotated `*_raw.jpg` frame alongside the evidence JPEG. |
| `storage.hud_overlay_on_saved_image` | `bool` | `true` | If `true`, saves the annotated frame with bounding boxes & GPS/IMU HUD banner. If `false` (and `save_raw_alongside: true`), primary image is raw. |

---

### 3.7 `safety` — Bounded Queues, Disk Guard & Thermal Watchdog
| Key | Type | Both Profiles | Effect |
|---|---|---|---|
| `safety.queue_max_frames` | `int` | `2` | Bounded `capture_q` size (minimum `1`). Uses drop-oldest policy so inference always sees the **newest** frame (zero lag). |
| `safety.storage_queue_max` | `int` | `128` | Bounded `storage_q` size (minimum `16`) holding confirmed evidence batches before async JPEG + DB write. |
| `safety.min_free_disk_mb` | `int` | `500` | Pauses saving new evidence batches if free disk drops below this threshold (MB). |
| `safety.rpi_temp_warn_c` | `float` | `75.0` | Sets `HealthStatus.thermal_warning = True` when `/sys/class/thermal/thermal_zone0/temp` reaches this °C. |
| `safety.rpi_temp_throttle_c` | `float` | `80.0` | Enables frame skipping (`throttle_frame_skip`) when SoC temp ≥ this °C to protect RPi5. |
| `safety.throttle_frame_skip` | `int` | `2` | When throttled, processes 1 out of every `N` frames (minimum `2`). |

---

### 3.8 `logging` — Log Level & Rotation
| Key | Type | Both Profiles | Effect |
|---|---|---|---|
| `logging.level` | `str` | `"INFO"` | `"DEBUG"`, `"INFO"`, `"WARNING"`, or `"ERROR"`. Set `"DEBUG"` to inspect GPS NMEA/I²C errors. |
| `logging.log_dir` | `str` | `"results/logs"` | Directory for rotating `rtqi.log`. |
| `logging.max_bytes` | `int` | `5242880` | Max size per log file in bytes (`5 MB`). |
| `logging.backup_count` | `int` | `5` | Number of rotated backup log files retained (`rtqi.log.1` .. `.5`). |

---

## 4. ByteTrack Configuration (`config/bytetrack.yaml`)

| Key | Default | Effect & Tuning Advice |
|---|---|---|
| `tracker_type` | `bytetrack` | Tracker algorithm used by Ultralytics. |
| `track_high_thresh` | `0.40` | High-confidence threshold for primary track association. Should stay slightly above `detector.conf_threshold` (`0.35`). |
| `track_low_thresh` | `0.10` | Secondary low-confidence threshold to keep existing tracks alive during motion blur. |
| `new_track_thresh` | `0.45` | Minimum confidence required to create a brand-new `track_id`. Raise to `0.55` to cut spurious IDs. |
| `track_buffer` | `30` | Frames a temporarily occluded/missed pothole keeps its ID before expiring (~1s at 30 FPS). Increase for bumpy/occluded views. |
| `match_thresh` | `0.80` | IoU matching distance threshold for associating detections with existing tracks. |
| `fuse_score` | `True` | Fuses detection confidence into IoU cost matrix for stabler IDs. |

---

## 5. Ready-to-Use Mode Recipes (Copy & Paste)

| Scenario | Key YAML Changes |
|---|---|
| **Offline Video Test (No Hardware)** | `camera.source: "sample_inputs/road.mp4"`, `loop_video_file: true`, `gps.mode: "mock_route"`, `imu.mode: "mock_vibration"` |
| **USB Webcam + GUI (Dev / Demo)** | `camera.source: 0`, `width: 1280`, `height: 720`, `detector.backend: "auto"`, run `./start_gui.sh` |
| **RPi5 CSI Camera + Headless (Prod)** | `camera.source: "picamera2"`, `width: 640`, `height: 480`, `detector.backend: "ncnn"`, `gps.mode: "serial_nmea"`, `imu.mode: "i2c_mpu6050"`, run `./start_headless.sh` |
| **IP / RTSP Camera** | `camera.source: "rtsp://admin:pass@192.168.1.50:554/stream1"`, `reconnect_delay_sec: 3.0` |
| **Maximum FPS (Fast Vehicle)** | Export with `./scripts/export_model.py --format ncnn --imgsz 320`, set `detector.imgsz: 320`, `min_confirm_frames: 2` |
| **Higher Precision (Fewer False Positives)** | `detector.conf_threshold: 0.50`, `bytetrack.yaml` → `track_high_thresh: 0.52`, `new_track_thresh: 0.55`, `tracker.min_confirm_frames: 4` |
| **Multi-Class Model (e.g. pothole + crack)** | `detector.target_classes: []` (keep all classes) or `["pothole", "crack"]` |
| **Dry-Run UI / Sensor Test (No Model)** | `detector.fallback_to_mock_if_missing: true` |

---

## 6. How to Change or Replace the `.pt` Model File

![RTQI_SW V3 Model Replacement & Auto-Resolution Flow](../images/v3_model_switch_workflow.png)

> **Important V3 Model Fact:** While the current weights file is named `data/models/yolo11n_pothole.pt`, Ultralytics reports its fused architecture as **YOLO26n** (`120 layers, 2,375,031 parameters, 2.2 GFLOPs`, trained at `imgsz=640`, single class `{0: 'pothole'}`). We exported it to `data/models/yolo11n_pothole_ncnn_model/` at `imgsz=416`.

### Option A — Drop-In Replacement (Zero YAML Changes!)
If you keep the exact same filename `data/models/yolo11n_pothole.pt` and same class `"pothole"` at `imgsz=416`:

1. **Back up** the old weights (optional):
   ```bash
   cp data/models/yolo11n_pothole.pt data/models/yolo11n_pothole.pt.bak
   rm -rf data/models/yolo11n_pothole_ncnn_model
   ```
2. **Copy** your new `.pt` file to `data/models/yolo11n_pothole.pt`.
3. **Inspect** the new model's classes & task (critical check!):
   ```bash
   .venv/bin/python -c "from ultralytics import YOLO; m = YOLO('data/models/yolo11n_pothole.pt', task='detect'); print('task:', m.task, '| names:', m.names)"
   ```
4. **Re-export** to NCNN (on RPi5) or ONNX (on x86 CPU):
   ```bash
   # Raspberry Pi 5 (ARM):
   .venv/bin/python scripts/export_model.py --format ncnn --imgsz 416

   # Windows / x86 CPU:
   python scripts/export_model.py --format onnx --imgsz 416
   ```
5. **Restart**:
   ```bash
   ./restart.sh
   ```
6. **Verify** in `results/logs/rtqi.log`:
   ```bash
   tail -n 15 results/logs/rtqi.log
   # Look for: Loading YOLO11n model from data/models/yolo11n_pothole_ncnn_model (backend=ncnn, imgsz=416)
   ```

### Option B — Use a Completely New Model Filename (Side-by-Side A/B Testing)
1. Copy your new weights to e.g. `data/models/road_damage_v4.pt`.
2. Export it:
   ```bash
   .venv/bin/python scripts/export_model.py --model data/models/road_damage_v4.pt --format ncnn --imgsz 416
   ```
   This creates `data/models/road_damage_v4_ncnn_model/`.
3. Update **3 lines** in your YAML (`config/settings.yaml` or `config/settings.rpi5.yaml`):
   ```yaml
   detector:
     model_path: "data/models/road_damage_v4_ncnn_model"   # or .pt when backend is "auto"
     imgsz: 416                                            # MUST match --imgsz above!
     target_classes: []                                    # [] = all classes, or exact names from m.names
   ```
4. Restart: `./restart.sh`.

### Instant Rollback to Raw PyTorch `.pt`
If an exported NCNN/ONNX model ever behaves unexpectedly, switch back without deleting anything:
```yaml
detector:
  model_path: "data/models/yolo11n_pothole.pt"
  backend: "pytorch"
```
Then run `./restart.sh`.

---

## 7. Measured Raspberry Pi 5 Inference Benchmark

![RTQI_SW V3 Raspberry Pi 5 Benchmark](../images/v3_rpi5_benchmark.png)

Measured directly on this **Raspberry Pi 5 (`aarch64`, CPU-only)** using V3's actual `yolo11n_pothole.pt` and exported `yolo11n_pothole_ncnn_model` (640×480 BGR input, 8 timed runs after warmup, Dec 2026):

| Backend & `imgsz` | Avg Latency | Min / Max | Throughput | Speedup vs `.pt @ 416` | Recommendation |
|---|---:|---:|---:|---:|---|
| **`NCNN @ 416` (V3 Default)** | **30.3 ms** | 26.9 / 37.4 ms | **33.0 FPS** | **3.95× faster** | **Best choice for RPi5** — beats 30 FPS target |
| `PyTorch .pt @ 320` | 79.4 ms | 78.4 / 82.7 ms | 12.6 FPS | 1.51× faster | Fallback only; export to NCNN instead |
| `PyTorch .pt @ 416` | 119.7 ms | 119.0 / 121.9 ms | 8.4 FPS | 1.00× (baseline) | Too slow for live vehicle capture |
| `PyTorch .pt @ 640` | 266.1 ms | 263.5 / 269.3 ms | 3.8 FPS | 0.45× | Offline analysis only |

> **Why NCNN matters:** Exporting to NCNN turns an 8.4 FPS baseline into **33.0 FPS** at the exact same `imgsz=416` — nearly **4× faster** with zero extra hardware.
