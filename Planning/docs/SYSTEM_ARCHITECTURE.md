# System Architecture & Technical Design Specification (`SYSTEM_ARCHITECTURE.md`)

**Project:** AI-Powered Pothole Detection, Geo-Tagging & Monitoring System (`RTQI_pcb`)  
**Scope:** Sections 6–16, 18 (Native vs Docker), 21, 22 & 23 of `Planning/plan-prompt.md`  
**Canonical Contracts:** Synchronized with `SPEC.md` (`edge/`, `server/`, `dashboard/`)

---

## 1. Five-Layer System Architecture (Section 6)

```mermaid
flowchart TB
    subgraph LayerA["Layer A: Hardware & Edge Compute"]
        CAM["Road Camera (UVC/CSI) [UNVERIFIED]"]
        HAT["RTQI HAT Rev2_Prod (U1 NEO-F10N, U2/U3 IMU/Mag, U4 DS3231)"]
        PSU["Power (J3 XT30 >11.4V / J4 15V PD / J25 5V4A)"]
        JET["NVIDIA Jetson Nano 4GB B01 (JetPack 4.6.6 / Python 3.6.9)"]
        CAM --> JET
        HAT <-->|"J6↔J41 (I2C1/SPI0/UART2/1PPS)"| JET
        PSU --> JET
        PSU --> HAT
    end

    subgraph LayerB["Layer B: Edge Application (edge/)"]
        CM["CameraManager + FrameProcessor"] --> AI["AIInferenceEngine (TRT/ONNX/Mock)"]
        AI --> TRK["DetectionTracker + Validator + SeverityEstimator"]
        HAT -->|"NMEA/1PPS/RTC/IMU"| GPS["GPSManager + TimeSync + HATSensors"]
        TRK --> EVT["EventManager + EvidenceManager"]
        GPS --> EVT
        EVT --> DB_E["LocalDatabaseManager (SQLite WAL)"]
        DB_E --> UQ["UploadQueueManager + ServerClient"]
        HM["DeviceHealthMonitor + Logging + Config"] --> UQ
    end

    subgraph LayerC["Layer C: Central Local Server (server/)"]
        NGX["Nginx Reverse Proxy (HTTPS TLS 1.2+)"] --> API["FastAPI REST API (/api/v1/*)"]
        API --> AUTH["JWT + Device Key Auth + 4-Role RBAC + Rate Limiter"]
        API --> ASSOC["AssociationService + PotholeCode + Auto ModelReg"]
        API --> STR["Evidence Storage (EVIDENCE_STORAGE_ROOT)"]
        API --> PG["PostgreSQL 15+ (Prod) / SQLite (Dev) — 11 Tables"]
        API --> EXP["Analytics & Export Service (CSV/XLSX/PDF/ZIP)"]
    end

    subgraph LayerD["Layer D: Web Dashboard (dashboard/)"]
        UI["HTML5/CSS3/ES6 SPA (No Build Step)"]
        MAP["Leaflet 1.9.4 + MarkerCluster + Heatmap + Unlocated Panel"]
        CHT["Chart.js 4.4.4 Analytics + Bearer-Blob Evidence Viewer"]
        UI --> MAP
        UI --> CHT
    end

    subgraph LayerE["Layer E: Administration & Maintenance"]
        MON["Fleet Health & Offline Detection (>120s)"]
        AUD["System_Audit_Logs & Status History"]
        BKP["Encrypted Backups (backup_db.sh: openssl aes-256-cbc .tar.gz.enc)"]
        UPD["OTA/Manual Software & Model Rollout"]
    end

    UQ -->|"HTTPS REST + Idempotency Keys"| NGX
    NGX <-->|"JWT Bearer + JSON/Blob"| UI
    LayerC --> LayerE
```

### 1.1 Layer-by-Layer Architectural Contract

| Layer | Responsibility | Inputs | Outputs | Communication | Dependencies | Failure Scenarios | Recovery Mechanism |
|---|---|---|---|---|---|---|---|
| **A: Hardware & Edge Compute** | Acquire optical road frames, L1/L5 GNSS + 1PPS, 9-axis IMU/mag, battery-backed UTC, and execute GPU/CPU workloads on Jetson Nano B01. | Road scene light, L1/L5 RF signals, vehicle vibration, 12–24 V / 15 V PD / 5 V power. | Raw video frames, NMEA UART (`38400 8N1`), 1PPS edges, SPI0 motion, I²C1 RTC. | USB 3.0 / MIPI CSI-2, `J6`↔`J41` (3.3 V UART2, SPI0, I²C1, GPIO), `J1` RF. | Clean power (`≥4.75 V` Jetson; `>11.4 V` HAT), open-sky GNSS, `Jetson-IO` SPI0, `nvgetty` off. | Camera unplug, GNSS tunnel loss, 3S battery sag `<11.4 V`, thermal throttling, sudden ignition cut. | Hardware TVS/fuses/ideal diodes; `DS3231` CR2032 time hold; `systemd` auto-start on power restore; active cooling. |
| **B: Edge Application** | Real-time preprocessing, detection, tracking, severity estimation, UTC/GNSS alignment, immutable evidence capture, SQLite WAL outbox, resilient sync, telemetry. | Video frames, NMEA stream, RTC/1PPS, IMU bursts, YAML/env config. | `Detection_Events`, `original`/`annotated`/`thumbnail` JPEGs + SHA-256, `GPS_Observations`, heartbeats. | In-process queues & SQLite `WAL`; outbound HTTPS JSON + `multipart/form-data` with `X-Device-ID`/`X-Device-Key`. | Python 3.6.9+, OpenCV/GStreamer, TensorRT/ONNX, `spidev`, `smbus2`, `pyserial`, SQLite3. | Network outage, server downtime, disk full, corrupt frame, process crash mid-upload. | Store-and-forward SQLite WAL; exponential backoff; startup `uploading`→`retry_scheduled` reclaim; FIFO pruning of `completed` images only. |
| **C: Central Local Server** | Authenticate devices & users, validate & deduplicate events/evidence, associate detections into unique `Pothole_Entities`, manage RBAC workflow, serve analytics & exports. | Device REST payloads, multipart images, user JWT requests. | JSON responses, OpenAPI spec, CSV/XLSX/PDF/ZIP exports, streamed images. | HTTPS via Nginx (`TCP 443` → Uvicorn `127.0.0.1:8000`); SQLAlchemy ORM to DB; POSIX filesystem. | Python 3.10+, FastAPI, PostgreSQL 15+ (or SQLite dev), Alembic, Pillow, ReportLab, OpenPyXL. | DB transient lock/restart, duplicate retries, invalid/malicious upload, storage full, brute-force login. | Idempotency keys (`200 duplicate_ignored`), concurrent `pothole_code` retry loop, magic-byte/size/path guards, rate limiting, `systemd` restart. |
| **D: Web Application** | GIS map visualization, unlocated pothole queue, Bearer-blob evidence inspection, verification/merge/split/maintenance workflows, analytics & exports. | User credentials, REST JSON + image blobs, OSM tiles (with offline canvas fallback). | Interactive map, KPI cards, Chart.js plots, status/merge/split mutations, downloaded reports. | `fetch()` + `Authorization: Bearer <JWT>` → `URL.createObjectURL(blob)` (no query-string JWT). | Modern browser (ES6), Leaflet `1.9.4`, MarkerCluster, Leaflet.heat, Chart.js `4.4.4`. | OSM tile server offline, expired JWT, large dataset render lag, accidental double-submit. | Offline canvas map fallback, auto redirect to login on `401`, server-side pagination/bbox filtering, marker clustering. |
| **E: Administration & Maintenance** | Fleet monitoring, offline alerting, RBAC user/device lifecycle, auditability, encrypted backups, version tracking. | `Device_Health_Logs`, `System_Audit_Logs`, DB/image snapshots. | Offline alerts (`>120 s`), audit trails, `.tar.gz.enc` + `.sha256` backups, rollout checklists. | Admin APIs, `systemd`/cron timers, `server/scripts/backup_db.sh` (`pg_dump`/`sqlite3` + `tar` + `openssl enc -aes-256-cbc -salt -pbkdf2`). | `systemd`, cron/timers, `pg_dump`, `openssl`, off-host backup target. | Silent SD/disk wear, clock drift, unverified model drift, credential leak. | Scheduled SMART/storage checks, DS3231+NTP+PPS audit, `Model_Versions` tracking, key rotation. |

---

## 2. Technology Decision Matrix & Native vs. Docker Evaluation (Sections 7 & 18)

### 2.1 Technology Decision Matrix

| Component | Options Evaluated | Selected Technology | Reason | Version / Target | Mandatory / Optional |
|---|---|---|---|---|---|
| **Edge Language** | Python 3.6.9, C++, Rust | **Python 3.6.9+** (with native CUDA/TRT/OpenCV C++ bindings) | Stock JetPack 4.6.6 ships Python 3.6.9; rapid modularity across 15 services while TensorRT/GStreamer/OpenCV run in native C++/CUDA. | Python `3.6.9` (Edge) | **Mandatory** |
| **Vision & Capture** | OpenCV+GStreamer, DeepStream, V4L2 C++ | **OpenCV (`cv2`) + GStreamer** (with synthetic/mock adapter) | Directly supports USB UVC (`/dev/video*`) and Jetson CSI (`nvarguscamerasrc`) on JetPack without locking into DeepStream XML graphs. | OpenCV `4.1.1+` | **Mandatory** |
| **AI Runtime (Edge)** | PyTorch, Ultralytics, ONNX Runtime, TensorRT, OpenCV DNN | **TensorRT (prod) / ONNX Runtime (portable) / Mock (CI)** | PyTorch/Ultralytics are heavy for 4 GB Nano runtime; exporting YOLOv8n/YOLO11n to ONNX → TensorRT FP16 maximizes Maxwell GPU FPS. | ONNX opset `12`; TRT `8.2.x` | **Mandatory** (`mock` for dev) |
| **Edge Local DB** | SQLite (WAL), TinyDB, JSON files, LevelDB | **SQLite 3 (`WAL` mode)** | Embedded ACID relational store (not "MySQL Lite"); zero daemon overhead, crash-safe atomic transactions, ideal for offline outbox. | SQLite `3.22+` | **Mandatory** |
| **Edge Packaging** | Native `systemd` + venv, Docker (`nvidia-docker`) | **Native `systemd` + Python environment** | Avoids container overlay/RAM overhead on 4 GB Jetson Nano and simplifies `Jetson-IO` SPI/I²C/UART/GPIO/CSI device passthrough. | `systemd` + `venv` | **Mandatory** |
| **Backend API** | FastAPI, Flask, Django, Node.js | **Python FastAPI + Uvicorn** | Async-capable, automatic OpenAPI (`openapi.json`), strict Pydantic v2 validation, unified Python stack for CV/exports. | FastAPI `>=0.100`, Pydantic `>=2.0` | **Mandatory** |
| **Server DB** | PostgreSQL, MySQL, SQLite | **PostgreSQL 15+ (Prod) / SQLite (Dev/Test)** via SQLAlchemy 2 + Alembic | Superior geospatial indexing, concurrency, transactional integrity, and JSON/timestamp handling vs MySQL; SQLite keeps CI zero-setup. | PostgreSQL `15+`, SQLAlchemy `>=2.0` | **Mandatory** |
| **Web Frontend** | React+Vite+npm, Vue, Vanilla HTML/CSS/ES6 + Leaflet + Chart.js | **Vanilla HTML5/CSS3/ES6 + Leaflet `1.9.4` + Chart.js `4.4.4`** | Zero Node/npm build toolchain required; fast static serving directly from FastAPI `/`; lightweight and maintainable. | Leaflet `1.9.4`, Chart.js `4.4.4` | **Mandatory** |
| **Reverse Proxy & TLS** | Nginx, Caddy, Traefik | **Nginx** | Mature TLS 1.2/1.3 termination, `client_max_body_size` enforcement for 10 MiB evidence uploads, static caching, security headers. | Nginx `1.18+` | **Mandatory (Prod)** |
| **Transport Protocol** | REST/HTTPS, MQTT, gRPC | **REST over HTTPS** (with batch endpoints) | Request/response ACKs cleanly drive edge SQLite `event_synced` → `completed` state machine and multipart binary SHA-256 uploads. | HTTP/1.1 / HTTP/2 over TLS | **Mandatory** |

### 2.2 Native vs. Docker Evaluation on Jetson Nano 4 GB B01 (Section 18)

| Criterion | Native Installation (`systemd` + `venv`) — **SELECTED** | Docker (`nvidia-l4t` container) |
|---|---|---|
| **RAM Footprint (4 GB total)** | ~0 MB container daemon overhead; leaves maximum memory for TensorRT FP16 engine + OpenCV frame buffers. | `dockerd` + `containerd` + overlayfs consume ~150–300 MB RAM continuously. |
| **Hardware Device Access** | Direct access to `/dev/spidev0.0`, `/dev/i2c-1`, `/dev/ttyTHS1`, `/dev/pps0`, `Jetson.GPIO`, `nvarguscamerasrc`, `tegrastats`. | Requires `--privileged` or brittle `--device` / cgroup / `nvargus-daemon` socket bind-mounts. |
| **JetPack 4.6.6 Compatibility** | Uses stock L4T R32.7.6 CUDA/TensorRT/OpenCV directly; no L4T base-image tag mismatch on EOL JetPack 4. | NVIDIA L4T base images are tied to exact L4T minor revisions; rebuilding TensorRT/PyCUDA inside ARM64 containers is slow on Nano. |
| **Operational Simplicity** | Single `install_jetson.sh` + `rtqi-edge.service` (`Restart=always`). | Adds container runtime debugging overhead in field vehicles. |

**Recommendation:** Use **Native `systemd` deployment on Jetson** by default. On the **Central Local Server** (Option A mini-PC with ≥8 GB RAM), native `systemd` (PostgreSQL + Uvicorn + Nginx) is primary, while Docker Compose remains an optional clean alternative if the operator prefers containerized server hosting.

---

## 3. Camera & Computer Vision Pipeline (Section 8)

### 3.1 Physical Mounting Geometry & Vehicle Kinematics
Because camera model and mounting dimensions are currently **UNVERIFIED / MISSING**, `FrameProcessor` parameterizes all geometry rather than hardcoding optics:
- **Recommended Mounting Position:** Windshield interior (top-center behind rearview mirror, protected from weather) OR rigid exterior hood/bumper bracket angled downward `20°–35°` below horizontal, viewing the road surface `3 m – 12 m` ahead of the front axle.
- **Speed vs. Exposure & Blur:** At `60 km/h` (`16.7 m/s`), an exposure of `10 ms` smears road features by `16.7 cm`, causing false negatives or missed texture. Target shutter exposure **`≤1–2 ms`** (≤1.7–3.3 cm blur at 60 km/h) with global shutter preferred (or high-framerate rolling shutter ≥30–60 FPS under daylight).
- **Height, Angle & Resolution Trade-off:** At `1.4 m` camera height, `25°` downward pitch, and `70°` horizontal FOV at `1280×720` (`720p`) or `1920×1080` (`1080p`), a `30 cm` pothole `6 m` ahead spans ~45–80 px horizontally—sufficient for `640×640` letterboxed YOLO detection while keeping USB/CSI bandwidth sustainable on Jetson Nano.
- **Single vs. Multi-Camera Evaluation:** A **single forward-facing camera** is sufficient for v1 lane-width road inspection and avoids saturating the Jetson Nano's 4 GB RAM and single Maxwell GPU. Multi-camera support (`camera_id` in schemas and APIs) is built into the data contract for future multi-lane or stereo-depth expansion.

### 3.2 Edge CV Pipeline Stages (`edge/rtqi_edge/frame_processor.py`)
1. **Capture & Buffering:** Bounded ring/latest-frame queue (`max_queue_size=2`) drops stale frames rather than accumulating multi-second pipeline lag.
2. **Optional Undistortion:** Applied via `cv2.undistort()` only when `camera_matrix_k` and `dist_coeffs` are provided (`null` by default until calibration).
3. **ROI Cropping:** Optional normalized polygon/rect `[x1, y1, x2, y2]` masks out vehicle hood, sky, and dashboards (reducing false positives and inference clutter).
4. **Letterbox Resize:** Aspect-ratio-preserving resize + `(114, 114, 114)` padding to `640×640`, outputting exact `scale_ratio` and `pad_xy` for mapping detections back to raw coordinates.
5. **Low-Light & Blur Quality:** Optional CLAHE on L-channel (`enable_clahe`, default `False`) and Laplacian variance `blur_score` (`< 50.0` flags `is_blurry`). Original raw frames remain completely untouched for `EvidenceManager`.

---

## 4. AI Model Development, Association & Severity Strategy (Section 9)

### 4.1 Dataset Preparation & Leakage Prevention (`edge/tools/prepare_dataset.py`)
- Combine public benchmarks (e.g., RDD2022, Kaggle/Roboflow pothole corpora) with local road video recordings.
- **Temporal Data Leakage Prevention:** Video frames extracted from the same drive/sequence MUST be grouped by `recording_id`/`sequence_id` before splitting into Train (`70%`) / Val (`15%`) / Test (`15%`). Random frame-level splitting is forbidden because near-identical consecutive frames inflate validation mAP.
- Augmentations: brightness/contrast, motion blur, rain streaks, horizontal flip, mosaic (during training only; never distort aspect ratios unrecoverably).

### 4.2 Model Selection, Training & TensorRT Optimization
- **Candidate Comparison:** `YOLOv8n` / `YOLO11n` (`~3.2M` params, `~640×640`) vs `YOLOv5n` vs heavier `YOLOv8s`/`Faster R-CNN`. **Selected:** `YOLOv8n` / `YOLO11n` trained on workstation GPU (`edge/tools/train_model.py`), exported to ONNX `opset=12` (`edge/tools/export_onnx.py`), and compiled on-device via `trtexec --fp16` into a Jetson-specific `.engine` file.
- **Model Registry & Manifest:** `edge/models/model_manifest.yaml` tracks `version_tag`, `architecture`, `input_size`, `classes`, `sha256`, and `calibration_status`. Unknown `model_version_tag` strings arriving at the server are auto-registered in `model_versions`.

### 4.3 Two-Tier Detection Event vs. Pothole Entity Association (`SPEC.md` §2.5)
1. **Tier 1 — Edge Tracker (`edge/rtqi_edge/detection_tracker.py`):** Uses IoU + centroid distance matching across frames. Requires `min_consecutive_frames` (default `3`) before promoting a track to `confirmed`, then enforces `cooldown_seconds` (`5.0 s`) so one pass over a pothole yields **1 confirmed `Detection_Event`** (subsequent frames marked `duplicate_suppressed`).
2. **Tier 2 — Server Entity Association (`server/app/services/association.py`):**
   - Queries active (`merged_into_id IS NULL`) `Pothole_Entities` within `ASSOCIATION_RADIUS_M` (`8.0 m` Haversine).
   - **Anti-Over-Merging Rule:** Never merge solely on distance! Reject association if `detection_class` differs, GPS `location_accuracy_m` exceeds threshold, OR if two **distinct `track_id`s** from the same `device_id` appear within a short simultaneous pass window (`±10 s`), preserving side-by-side potholes as separate entities.
   - Events with `gps_fix_status = 'unavailable'` create an unlocated `Pothole_Entity` (`latitude=None, longitude=None`) for manual review/merge later.

### 4.4 Decoupled `SeverityEstimator` (`edge/rtqi_edge/detection_validator.py`)
Model `confidence` measures *classifier certainty*, not physical road hazard! Severity is estimated independently:
- **Calibrated Mode (`severity_basis = "calibrated_area"` or `"sensor_fused"`):** When road-plane homography `H_road_plane` is calibrated, project bbox base/footprint to metric area (`m²`) and optionally fuse `imu_accel_z_peak_g`.
- **Uncalibrated Default (`severity_basis = "uncalibrated_visual"`):** Uses ROI-normalized perspective-weighted bbox footprint + internal contrast/edge-density texture score—explicitly labeled `uncalibrated_visual` so operators never mistake it for measured physical depth (`verified_physical_severity`).

### 4.5 Repeatable Model Evaluation (`edge/tools/evaluate_model.py`)
Computes `Precision`, `Recall`, `F1`, `mAP@50`, `mAP@50:95`, confusion matrix, FP/FN counts, FPS, and mean/p95 inference latency in milliseconds from deterministic prediction vs ground-truth JSON/YOLO sets.

---

## 5. GPS, Time Synchronization & Geolocation (Section 10)

- **Interface:** `U1` (`NEO-F10N-01B`) on `/dev/ttyTHS1` (`38,400 baud 8N1`), `nvgetty.service` disabled; optional `GNSS_1PPS` on physical `J41` pin 32 (`TP1`).
- **Time Hierarchy (`edge/rtqi_edge/time_sync.py`):**
  1. Elapsed intervals always use `int(time.monotonic() * 1_000_000_000)` (Python 3.6.9-safe).
  2. At boot without network NTP, read `U4` (`DS3231` @ `0x68` on `/dev/i2c-1`); trust only if Oscillator-Stop Flag (`OSF`, reg `0x0F` bit 7) is `0`. Once GNSS reports valid UTC or NTP syncs, discipline/update RTC.
  3. Kernel `pps-gpio` (future hardware step) or GPIO edge observer logs 1PPS offset.
- **Timestamp-Aligned Location Assignment (`edge/rtqi_edge/gps_manager.py` + `time_sync.py`):**
  - Maintains a thread-safe rolling buffer of timestamped `GPSObservation` samples (`monotonic_ns`, `utc`).
  - Matches detection `capture_monotonic_ns` via: `exact_sync` (`|Δt| ≤ 250 ms`), linear `interpolated` between bracketing valid fixes (`≤5.0 s` apart), or `nearest_within_window` (`max_sync_age_sec = 5.0 s` max age).
  - **GPS Failure:** If no valid fix exists within `5.0 s` (or `fix_quality == 0`), set `latitude=None, longitude=None, gps_fix_status='unavailable', location_assignment_method='unavailable'`. **Never fabricate coordinates or attach stale readings.**

---

## 6. Evidence Management & Privacy (Section 11)

- **Variants (`evidence_variant`):**
  - `original`: Unmodified raw camera frame saved at JPEG quality `95`, `is_immutable=True`.
  - `annotated`: Frame with bounding box, track ID, timestamp, GPS badge, and optional privacy blur (`privacy_blur_enabled`), JPEG quality `85`.
  - `thumbnail`: Max `320 px` width derivative (with optional privacy blur), JPEG quality `75`.
- **Naming & Directory Structure:**
  - Edge: `<EVIDENCE_DIR>/YYYY/MM/DD/<event_id>/<evidence_id>_<variant>.jpg`
  - Server: `<EVIDENCE_STORAGE_ROOT>/YYYY/MM/DD/<device_id>/<event_id>/<evidence_id>_<variant>.jpg`
- **Integrity & Privacy:** SHA-256 checksum calculated at edge capture and verified on server ingestion. Edge `privacy_blur_enabled` hook blurs faces/license plates in upper-frame/non-road regions of `annotated`/`thumbnail` derivatives while `GET /api/v1/evidence/{id}/file` restricts `original` downloads to `reviewer`/`admin` by default (`ALLOW_VIEWER_ORIGINAL_EVIDENCE=false`).

---

## 7. Edge 15-Module Spec, Concurrency & Offline-First Sync (Sections 12 & 13)

### 7.1 Modular Structure (`edge/rtqi_edge/*.py`) & Concurrency Rationale
- **Concurrency Model (Minimal & Deterministic):** Avoid heavy multiprocessing/IPC serialization on 4 GB Jetson Nano. Use **3 lightweight threads** sharing bounded queues + thread-safe SQLite WAL:
  1. **Main Pipeline Thread:** `CameraManager` → `FrameProcessor` → `AIInferenceEngine` (releases GIL in C++/CUDA) → `DetectionTracker` → `DetectionValidator` → `EventManager` → `EvidenceManager` → `LocalDatabaseManager`.
  2. **GPS & Sensor Poller Thread:** `GPSManager` (blocking serial `readline`) + `HATSensors` (optional SPI IMU burst) → ring buffers.
  3. **Background Sync & Health Thread:** `UploadQueueManager` + `ServerClient` + `DeviceHealthMonitor` (non-blocking HTTP retries + 30 s heartbeats + FIFO pruning).

### 7.2 All 15 Edge Modules (`edge/rtqi_edge/*.py`, `SPEC.md` §4)
1. `edge/rtqi_edge/camera_manager.py` — Frame capture, reconnect backoff, UVC/CSI/video/synthetic backends.
2. `edge/rtqi_edge/frame_processor.py` — Undistort, ROI, letterbox, CLAHE, Laplacian blur score.
3. `edge/rtqi_edge/ai_inference.py` — Pluggable `tensorrt` / `onnx` / `ultralytics` / `mock` detector.
4. `edge/rtqi_edge/detection_tracker.py` — IoU + centroid tracker, `min_consecutive_frames`, `cooldown_seconds`.
5. `edge/rtqi_edge/detection_validator.py` — Confidence/area/NMS validation + decoupled `SeverityEstimator`.
6. `edge/rtqi_edge/gps_manager.py` — NMEA parser (`GGA`/`RMC`/`GSA`), rolling buffer, interpolation/window matching.
7. `edge/rtqi_edge/time_sync.py` — Monotonic ns helper (`int(time.monotonic()*1e9)`), UTC formatting, DS3231 RTC + 1PPS hook.
8. `edge/rtqi_edge/evidence_manager.py` — Saves `original`/`annotated`/`thumbnail` JPEGs, SHA-256, optional privacy blur.
9. `edge/rtqi_edge/event_manager.py` — Orchestrates confirmed track → GPS match → evidence → SQLite transaction.
10. `edge/rtqi_edge/local_db.py` — SQLite `WAL` manager (`edge_detection_events`, `edge_evidence_files`, `edge_gps_observations`, `edge_sync_logs`).
11. `edge/rtqi_edge/upload_queue.py` — Sync state machine (`pending` → `uploading` → `event_synced` → `completed`), exponential backoff, startup crash recovery, FIFO completed-only pruning.
12. `edge/rtqi_edge/server_client.py` — `requests.Session` HTTPS client with `X-Device-ID`/`X-Device-Key` headers.
13. `edge/rtqi_edge/health_monitor.py` — Collects CPU/GPU/RAM/temp/disk/GPS/FPS/queue metrics and dispatches heartbeats.
14. `edge/rtqi_edge/logging_manager.py` — Rotating structured JSON/text file + console logging with secret redaction.
15. `edge/rtqi_edge/config_manager.py` — Typed config loader merging YAML defaults + environment overrides.
*(Plus `edge/rtqi_edge/hat_sensors.py` for `ISM330DHCX`/`IIS2MDC` SPI sensor-hub and `edge/main.py` CLI/daemon entrypoint.)*

### 7.3 Offline-First Sync & Power-Loss Recovery (Section 13)
```mermaid
stateDiagram-v2
    [*] --> pending: Atomic SQLite WAL insert
    pending --> uploading: Worker claims batch/item
    uploading --> event_synced: POST /detection-events returns 200/201
    uploading --> retry_scheduled: Timeout / 5xx / Network error (backoff)
    retry_scheduled --> uploading: next_retry_at_utc reached
    uploading --> retry_scheduled: Startup crash recovery resets orphaned 'uploading'
    event_synced --> completed: ALL linked edge_evidence_files upload_status == 'completed'
    completed --> [*]: Eligible for FIFO disk pruning (>80% watermark)
```
- **Sudden Power Loss Recovery:** On ignition cut, SQLite `WAL` preserves all committed `pending`/`event_synced` rows; uncommitted partial writes roll back cleanly. On reboot, `LocalDatabaseManager.recover_interrupted_uploads()` transitions any stale `uploading` rows back to `retry_scheduled` with `retry_count` preserved, and `UploadQueueManager` verifies local file existence before retrying idempotently.

---

## 8. Central Server, 11-Table Database & REST API Architecture (Sections 14–16)

### 8.1 Server Deployment Comparison: Option A vs. Option B (Section 14)

| Dimension | Option A: Dedicated Local Mini-PC / Server (**RECOMMENDED**) | Option B: Co-Hosted on Jetson Nano B01 |
|---|---|---|
| **Performance** | Dedicated x86_64/ARM64 CPU & NVMe SSD; zero interference with TensorRT inference. | Competes with real-time AI/camera/GPS on 4 GB LPDDR4 and 4-core A57. |
| **Scalability & Multi-Device** | Supports 1–25+ Jetson vehicles seamlessly; central PostgreSQL 15+. | Limited to single-device bench/field demo; SD card wear under heavy DB writes. |
| **Availability & Cost** | Always-on office/depot server (`~$250–$450` mini-PC); Jetson can power off with vehicle. | Zero extra hardware cost, but dashboard unavailable whenever vehicle is powered down. |
| **Recommendation** | **Production / Multi-Vehicle Standard** | **Acceptable ONLY for single-device portable demo** (use SQLite/lightweight Uvicorn with reduced FPS). |

### 8.2 Database Architecture (11 Tables — `SPEC.md` §2.4)
All primary keys are UUIDv4 `String(36)` for seamless SQLite (dev/test) ↔ PostgreSQL 15+ (prod) portability via Alembic:
1. `devices` — Device registry, `device_id` slug, `api_key_hash`, `status`, `last_heartbeat_at`, `last_sync_at`.
2. `model_versions` — Registered & auto-registered AI models (`version_tag`, metrics, `artifact_checksum`).
3. `users` — Dashboard accounts (`username`, `email`, `password_hash`, `role`, `is_active`).
4. `pothole_entities` — Unique physical potholes (`pothole_code` `PTH-YYYYMMDD-NNNN`, lat/lon nullable, `status`, `verification_status`, `estimated_visual_severity`, `verified_physical_severity`, `severity_basis`, `observation_count`, `primary_evidence_id`, `merged_into_id`).
5. `detection_events` — Individual device observations (`idempotency_key` unique, `pothole_id` FK, `device_id` FK, `model_version_id` FK, bbox, confidence, GPS quality, `location_assignment_method`, `imu_accel_z_peak_g`).
6. `detection_images` — Immutable `original` + `annotated`/`thumbnail` metadata (`storage_path`, `sha256_checksum`, `is_immutable`, unique `(event_id, variant)`).
7. `gps_observations` — Breadcrumb GPS track (`idempotency_key` unique, `device_id`, `observed_at`, fix metadata).
8. `pothole_status_history` — Immutable status/verification/severity transition log.
9. `device_health_logs` — Time-series telemetry (`cpu`, `gpu`, `ram`, `temp`, `storage`, `camera_status`, `gps_status`, `inference_fps`, `upload_queue_size`).
10. `system_audit_logs` — Security & workflow audit trail (`actor_type`, `actor_id`, `action`, `resource_type`, `resource_id`, `details_json`, `ip_address`).
11. `upload_synchronization_logs` — Ingestion/idempotency audit (`operation`, `sync_status`, `http_status`).

### 8.3 REST API Summary (`/api/v1/*` — `SPEC.md` §2.6)
- **Auth & Users:** `POST /auth/login`, `GET /auth/me`, `GET/POST /users`, `PATCH /users/{user_id}`.
- **Devices & Ingestion:** `POST /devices/register`, `POST /devices/heartbeat`, `GET /devices`, `POST /detection-events`, `POST /detection-events/batch`, `POST /detection-events/{event_id}/evidence`, `GET /detection-events`, `POST /gps-observations`.
- **Potholes & Evidence:** `GET /potholes`, `GET /potholes/{pothole_id}`, `PATCH /potholes/{pothole_id}/status`, `POST /potholes/merge`, `POST /potholes/{pothole_id}/split`, `GET /evidence/{evidence_id}/file` (Bearer-only).
- **Analytics, Exports & Health:** `GET /analytics/summary` (10 KPIs), `GET /analytics/geo-distribution`, `GET /exports/{csv,xlsx,pdf,images}`, `GET /system/health`, `GET /audit-logs`.

---

## 9. Security, Physical-Access Threat Model, Monitoring & Future Expansion (Sections 21–23)

### 9.1 Security Architecture & 4-Role RBAC (`SPEC.md` §2.6.2)
- **Authentication:** Device headers `X-Device-ID` + `X-Device-Key` (PBKDF2-SHA256 verified via `hmac.compare_digest`); User JWT (`HS256`, configurable expiry, `Authorization: Bearer` header only — never URL query strings).
- **RBAC Hierarchy:** `viewer` (read-only + `annotated`/`thumbnail` evidence + exports) < `operator` (`open`/`in_progress`/`resolved`/`reopened` + maintenance notes) < `reviewer` (verify/reject/dispute, `verified_physical_severity`, merge/split, `original` evidence, audit logs) < `admin` (user & device management).
- **Upload & API Hardening:** In-memory sliding-window rate limiter (`429` + `Retry-After`), `10 MiB` upload cap (`413`), JPEG/PNG magic-byte + Pillow decode validation, `Path.resolve()` containment inside `EVIDENCE_STORAGE_ROOT`.

### 9.2 Practical Physical-Access Threat Model (Vehicle Deployment)

| Threat Scenario | Impact | Practical Mitigation Plan |
|---|---|---|
| **T1: Unauthorized physical access to parked/unattended vehicle Jetson (microSD theft / USB shell)** | Extraction of device `X-Device-Key`, local SQLite outbox, or unblurred `original` images; tampering with `/etc/rtqi-edge/edge.yaml`. | 1. Lockable tamper-resistant vehicle enclosure + disable auto-login on TTY/GUI.<br>2. Encrypt sensitive partitions/volumes (`LUKS` or `ecryptfs` for `/var/lib/rtqi-edge` when key management permits) and store `RTQI_DEVICE_API_KEY` in `chmod 600` root-owned `/etc/rtqi-edge/edge.env`.<br>3. Scope `X-Device-Key` strictly to **write-only ingestion for that single `device_id`** (edge key CANNOT read other devices, query server DB, or alter pothole status).<br>4. Rotate/revoke compromised `device_id` keys immediately via Admin API (`devices.status = 'offline'`/`'unregistered'`). |
| **T2: Rogue device impersonating Jetson over network** | False pothole injection or storage exhaustion. | Enforce HTTPS/TLS 1.2+, per-device unique API keys, rate limiting, and image magic-byte/size validation. |
| **T3: Bystander face / license plate exposure in stored evidence** | Privacy compliance risk. | Enable `privacy_blur_enabled` on edge `annotated`/`thumbnail` derivatives; restrict `original` downloads to `reviewer`/`admin`; enforce retention purge policy on resolved/aged originals if required by local policy. |
| **T4: Backup media theft or unencrypted server dump** | Exposure of user password hashes, device keys, and full evidence history. | **Backup Encryption:** Run `server/scripts/backup_db.sh` with `BACKUP_PASSPHRASE` to archive `pg_dump`/`sqlite3` + `EVIDENCE_STORAGE_ROOT` and encrypt via `openssl enc -aes-256-cbc -salt -pbkdf2` into `.tar.gz.enc` (+ `.sha256`) before writing to external/off-site media; store passphrase in separate vault. |

### 9.3 System Monitoring & Observability (Section 22)
- **Heartbeat Cadence:** Every `30 s` (`HEARTBEAT_INTERVAL_SEC=30`), transmitting CPU%, GPU%, RAM%, SoC temp (°C), free/total storage, `camera_status`, `gps_status`, `gps_fix_status`, satellites, HDOP, inference FPS/latency, total detections, `upload_queue_size`, `software_version`, `model_version`, and `last_sync_at_utc`.
- **Offline Rule:** Server flags `offline` when `now - last_heartbeat_at > HEARTBEAT_OFFLINE_THRESHOLD_SEC` (`120 s`).
- **Sanitization:** Logs and telemetry never include `X-Device-Key`, `JWT`, or `password` strings.

### 9.4 Current Scope vs. Future Expansion (Section 23)

| Capability | Current Scope (v1.0) | Future Expansion (Architectural Hook Ready) |
|---|---|---|
| **Fleet & Sensors** | Single Jetson + single forward camera + optional IMU Z-peak. | Multi-vehicle fleet (`device_id`), multi-camera (`camera_id`), stereo/depth camera, full 9-axis sensor fusion (`U2`+`U3`). |
| **Defect Classes** | `"pothole"` primary class. | `"crack"`, `"surface_damage"` (`detection_class` enum & `model_versions` already extensible). |
| **Analytics & GIS** | Leaflet clustering/heatmaps, 10 KPIs, CSV/XLSX/PDF/ZIP. | PostGIS road-segment snapping, historical condition comparison, municipal work-order API webhooks, cloud sync mirror. |
