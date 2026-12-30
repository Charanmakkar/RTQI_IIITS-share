# Software & Hardware Requirements Specification (`SRS_HRS.md`)

**Project:** AI-Powered Pothole Detection, Geo-Tagging & Monitoring System (`RTQI_pcb`)  
**Standard Alignment:** `Planning/plan-prompt.md` Section 5 & `SPEC.md` Section 2  
**Requirement Status Legend:** `Not Started` | `In Progress` | `Blocked` | `Implemented` | `Tested` | `Verified`  
*(Note: Software-only tests reach `Tested` in dev mode; physical hardware/field validation is required before marking hardware-dependent requirements `Verified`.)*

---

## 1. System Scope & Product Overview

The RTQI system automates road-surface pothole detection from a moving vehicle using an NVIDIA Jetson Nano 4 GB (B01) edge unit paired with the `RTQI_Jetson_HAT` (`Rev2_Prod`), a road-facing camera, and dual-band L1/L5 GNSS (`NEO-F10N-01B`). Confirmed pothole detections are geo-tagged using synchronized UTC/monotonic/GNSS timestamps, persisted offline-first in local SQLite (`WAL` mode) alongside immutable original and derivative evidence images, and reliably synchronized over an idempotent REST API to a Central Local Server (FastAPI + PostgreSQL/SQLite + filesystem evidence store) and interactive GIS Web Dashboard (Leaflet + OpenStreetMap + Chart.js).

---

## 2. Functional Requirements (`FR-001` – `FR-038`)

### 2.1 Live Camera Acquisition
- **FR-001:** The Jetson edge application shall capture continuous video frames from the configured camera source (USB UVC `/dev/video*`, GStreamer CSI pipeline, video file replay, or synthetic test source) with monotonic and UTC capture timestamps.
- **FR-002:** The camera manager shall detect camera disconnection or frame timeouts, log a structured error, update `camera_status` to `disconnected`/`error`, and attempt bounded exponential-backoff reconnection without crashing the pipeline.
- **FR-003:** The frame processor shall support optional camera distortion correction (`camera_matrix_k`, `dist_coeffs`), configurable road-surface ROI cropping (`roi_normalized`), letterboxing to model input dimensions (default `640×640`), optional low-light CLAHE enhancement, and Laplacian-variance blur scoring while preserving the unmodified raw frame for evidence capture.

### 2.2 Real-Time Pothole Detection
- **FR-004:** The AI inference engine shall execute object detection on preprocessed frames using a configurable backend (`tensorrt`, `onnx`, `ultralytics`, or deterministic `mock` for software testing) and emit candidate detections (`detection_class`, `confidence`, `bbox_x1..y2`, `frame_id`, `model_version`).
- **FR-005:** Every accepted detection event shall be assigned a globally unique UUIDv4 `event_id` and a separate UUIDv4 `idempotency_key`.
- **FR-006:** The detection validator shall filter candidates by configurable minimum `confidence`, class whitelist, minimum/maximum bounding-box area, and non-maximum suppression (NMS), marking rejected candidates appropriately.
- **FR-007:** A dedicated `SeverityEstimator` module shall compute `estimated_visual_severity` (`unknown`, `low`, `medium`, `high`, `critical`), numeric `severity_score`, and `severity_basis` (`uncalibrated_visual`, `calibrated_area`, `sensor_fused`) strictly decoupled from raw model `confidence`.

### 2.3 Detection Tracking & Deduplication
- **FR-008:** The detection tracker shall associate detections across consecutive frames using IoU and centroid/Kalman motion matching to assign a persistent `track_id` per physical pothole pass.
- **FR-009:** The tracker/validator shall enforce temporal confirmation (`min_consecutive_frames`, default `3`) and spatial/temporal cooldown (`cooldown_seconds`, default `5.0`) so a single pothole visible across consecutive frames emits at most one confirmed `Detection_Event` per pass (`duplicate_suppressed` for suppressed frames).

### 2.4 GPS Acquisition & Time Synchronization
- **FR-010:** The GPS manager shall parse checksum-verified NMEA sentences (`GGA`, `RMC`, `GSA` across `GP`/`GN`/`GL`/`GA` talkers) from `/dev/ttyTHS1` (38,400 baud 8N1 default) and extract `latitude`, `longitude`, `altitude_m`, `gps_fix_status`, `satellites_used`, `hdop`, `speed_mps`, `heading_deg`, and `gps_timestamp_utc`.
- **FR-011:** The time synchronization manager shall maintain monotonic elapsed time (`int(time.monotonic() * 1_000_000_000)`), read/update the `DS3231` RTC (`0x68`) when its Oscillator-Stop Flag (`OSF`) is clear, optionally monitor `GNSS_1PPS` (physical pin 32), and convert all internal timestamps to UTC ISO-8601.
- **FR-012:** Every detection event shall receive coordinates and GPS quality metadata via timestamp-aligned matching (`exact_sync`, `interpolated`, or `nearest_within_window`), never silently attaching stale GPS fixes outside the configured validity window.
- **FR-013:** When GNSS fix is unavailable or stale, the edge system shall continue pothole detection, record `gps_fix_status = 'unavailable'` and `location_assignment_method = 'unavailable'` with `latitude = NULL, longitude = NULL` (never fabricating coordinates), and log observations for potential post-hoc timestamp alignment.

### 2.5 Evidence Capture
- **FR-014:** For every confirmed detection event, the evidence manager shall select the best frame in the track, generate a UUIDv4 `evidence_id`, and save an unaltered `original` JPEG image alongside derivative `annotated` (bounding box + HUD overlay + optional privacy blur) and `thumbnail` JPEG images.
- **FR-015:** The evidence manager shall compute and store the `sha256_checksum`, `file_size_bytes`, image dimensions (`width_px`, `height_px`), and EXIF/JSON `metadata_json` for every evidence file.
- **FR-016:** Evidence processing shall never overwrite or mutate the `original` image file; optional privacy blurring (`privacy_blur_enabled`) shall apply only to derivative `annotated`/`thumbnail` copies unless explicitly configured otherwise.

### 2.6 Local Data Persistence & Offline-First Synchronization
- **FR-017:** The edge application shall persist `edge_detection_events`, `edge_evidence_files`, `edge_gps_observations`, and `edge_sync_logs` atomically in a local SQLite database configured with `journal_mode=WAL`, `synchronous=NORMAL`, and `foreign_keys=ON`.
- **FR-018:** The upload queue manager shall transmit pending detection events (`POST /api/v1/detection-events` or `/batch`), linked evidence files (`POST /api/v1/detection-events/{event_id}/evidence`), GPS batches (`POST /api/v1/gps-observations`), and heartbeats (`POST /api/v1/devices/heartbeat`) with exponential backoff + jitter on transient network/server errors.
- **FR-019:** An `edge_detection_events` row shall transition `pending` → `uploading` → `event_synced` on event ACK, and to `completed` **only** after all linked `edge_evidence_files` rows reach `upload_status = 'completed'`.
- **FR-020:** When local evidence disk usage exceeds the configured high-watermark (`80%` or `evidence_max_storage_mb`), storage cleanup shall prune **only** local image files belonging to `completed` events/evidence in FIFO order, never deleting `pending`, `uploading`, `event_synced`, `retry_scheduled`, or `failed` items.

### 2.7 Server Ingestion, Validation, Entity Association & Image Storage
- **FR-021:** The central server shall authenticate edge devices via `X-Device-ID` and `X-Device-Key` (validated against `devices.api_key_hash`), rejecting unknown/inactive devices with `401`/`403`.
- **FR-022:** Event and GPS batch ingestion endpoints shall enforce idempotency via `idempotency_key`, returning `201 Created` on first receipt and `200 OK` (`duplicate_ignored`) on retries without duplicating rows.
- **FR-023:** The server association service shall link incoming geo-located `Detection_Events` to an existing non-merged `Pothole_Entity` within `ASSOCIATION_RADIUS_M` (default `8.0` m Haversine) only when class, GPS quality, and pass/track separation criteria agree—never merging distinct side-by-side `track_id`s from the same pass—and shall create unlocated `Pothole_Entities` (`latitude=NULL, longitude=NULL`) when GPS is unavailable.
- **FR-024:** When creating a new `Pothole_Entity`, the server shall atomically generate a unique `pothole_code` (`PTH-YYYYMMDD-NNNN`) safe under concurrent inserts, and shall auto-register unknown `model_version_tag` strings into `model_versions` so field events are never rejected for unseeded metadata.
- **FR-025:** The evidence upload endpoint shall validate file size (`MAX_EVIDENCE_UPLOAD_BYTES`, default 10 MiB), magic bytes + Pillow image decode, path traversal containment under `EVIDENCE_STORAGE_ROOT`, and `sha256_checksum`; duplicate `(event_id, variant)` uploads with matching `evidence_id` and `sha256_checksum` shall return `200 OK`, whereas conflicting checksums/IDs return `409 Conflict`.

### 2.8 Device Monitoring & User/Device Management
- **FR-026:** The edge device health monitor shall collect CPU, GPU (via `tegrastats`/sysfs when available), RAM, temperature, storage free/total, camera status, GPS status/fix/satellites/HDOP, inference FPS/latency, total detections, upload queue size, software version, and model version, sending heartbeats every `30 s` (configurable).
- **FR-027:** The central server shall compute device `offline` status when `now - last_heartbeat_at > HEARTBEAT_OFFLINE_THRESHOLD_SEC` (default `120 s`) and expose fleet health via `GET /api/v1/devices` and `GET /api/v1/system/health`.
- **FR-028:** Administrators shall be able to register devices (`POST /api/v1/devices/register`), create/update users (`GET/POST/PATCH /api/v1/users`) across 4 RBAC roles (`viewer`, `operator`, `reviewer`, `admin`), and inspect `System_Audit_Logs` (`GET /api/v1/audit-logs`).

### 2.9 Dashboard Visualization, Verification, Workflow & Exports
- **FR-029:** The web dashboard shall authenticate users via `POST /api/v1/auth/login` (JWT Bearer token) and display 10 summary KPIs (`total_unique_potholes`, `total_detection_events`, `verified_potholes`, `unverified_potholes`, `resolved_potholes`, `new_detections`, `active_devices`, `offline_devices`, `pending_uploads`, `evidence_count`).
- **FR-030:** The interactive Leaflet + OpenStreetMap GIS view shall plot located potholes with status-styled markers, marker clustering, heatmap toggle, popup metadata, map-bounds filtering, search by `pothole_code`/UUID/coordinates, and filters for date range, device, status, verification status, confidence, and severity, while excluding `latitude IS NULL` entities from map plotting and listing them in a dedicated Unlocated Potholes panel.
- **FR-031:** The pothole detail view shall display all linked evidence images (fetched via `fetch()` with `Authorization: Bearer` header → `URL.createObjectURL(blob)`), detection event history, GPS accuracy, device/model info, status history, and audit trail.
- **FR-032:** Authorized users shall manage pothole lifecycle (`PATCH /api/v1/potholes/{id}/status`): `operator` may update maintenance status (`open`, `in_progress`, `resolved`, `reopened`), `remarks`, and `maintenance_notes`; `reviewer`/`admin` may additionally update `verification_status` (`verified`, `rejected`, `disputed`), `verified_physical_severity`, and execute `POST /api/v1/potholes/merge` or `POST /api/v1/potholes/{id}/split`. Every change shall append to `Pothole_Status_History` and `System_Audit_Logs`.
- **FR-033:** Ordinary users (`viewer`, `operator`, and even `reviewer`/`admin` via normal APIs) shall never overwrite `original` evidence files (`is_immutable=True`), and `GET /api/v1/evidence/{id}/file` shall restrict `original` downloads to `reviewer`/`admin` by default.
- **FR-034:** The analytics view shall render daily/monthly detection trends, device performance, verified vs unverified, resolved vs unresolved, repeat observations, area-wise statistics, confidence histogram, and geographic density heatmaps.
- **FR-035:** The reporting module shall export filtered datasets to CSV (`GET /api/v1/exports/csv`), Excel (`GET /api/v1/exports/xlsx`), PDF summary (`GET /api/v1/exports/pdf`), and ZIP evidence archives with `manifest.csv` (`GET /api/v1/exports/images`), preserving linked GPS coordinates and evidence IDs/paths.

### 2.10 Optional Edge HAT Motion Context
- **FR-036:** The `hat_sensors` driver shall optionally read `ISM330DHCX` (`0x6B`) accelerometer/gyroscope over SPI0 (`/dev/spidev0.0`) and `IIS2MDC` (`0x1E`) magnetometer via the sensor hub, attaching peak Z-axis acceleration (`imu_accel_z_peak_g`) to detection events when enabled.
- **FR-037:** If HAT SPI/I²C hardware is absent or disabled in configuration, the edge application shall degrade gracefully (`imu_accel_z_peak_g = NULL`) without blocking camera, AI, or GNSS operation.
- **FR-038:** All edge hardware drivers (`spidev`, `smbus2`, `Jetson.GPIO`, `pyserial`, `cv2`) shall be loaded lazily or injected via adapter interfaces so core pipeline modules run deterministically in unit/integration tests on non-Jetson hosts.

---

## 3. Non-Functional Requirements (`NFR-001` – `NFR-025`)

| ID | Category | Requirement Statement & Measurable Target |
|---|---|---|
| **NFR-001** | Performance | Edge inference + preprocessing + tracking shall sustain ≥10 FPS (target ≥15 FPS at `640×640` TensorRT FP16 on Jetson Nano 4 GB) with end-to-end frame-to-event latency ≤150 ms. |
| **NFR-002** | Performance | Server REST API read queries (`GET /potholes`, `GET /analytics/summary`) shall respond in <300 ms p95 for up to 100,000 `detection_events` on PostgreSQL 15+. |
| **NFR-003** | Reliability | Edge application shall preserve 100% of committed detection events and evidence files across temporary network outages (days/weeks up to storage watermark). |
| **NFR-004** | Reliability | Edge application shall recover cleanly from unexpected process restart or sudden power loss via SQLite WAL replay, reclaiming orphaned `uploading` rows back to `retry_scheduled`. |
| **NFR-005** | Availability | Systemd services (`rtqi-edge.service`, `rtqi-server.service`) shall auto-start on boot and automatically restart within 10 s on non-zero exit. |
| **NFR-006** | Availability | Central server `/api/v1/system/health` shall verify live DB connectivity and writable `EVIDENCE_STORAGE_ROOT`, returning HTTP 503 if degraded. |
| **NFR-007** | Scalability | Central server schema and API shall support ≥25 concurrent Jetson edge devices and ≥50 concurrent dashboard users without code changes. |
| **NFR-008** | Scalability | UUIDv4 primary keys and indexed `(latitude, longitude)`, `captured_at`, `device_id`, `status` columns shall support migration from SQLite dev to PostgreSQL 15+ production via Alembic. |
| **NFR-009** | Security | User passwords and device API keys shall be stored only as salted PBKDF2-SHA256 hashes (`hashlib.pbkdf2_hmac`) and compared in constant time (`hmac.compare_digest`). |
| **NFR-010** | Security | All user endpoints shall enforce JWT Bearer authentication and 4-role RBAC (`viewer < operator < reviewer < admin`); evidence image endpoints shall reject query-string tokens. |
| **NFR-011** | Security | Production edge-to-server and browser-to-server transport shall use HTTPS/TLS 1.2+ terminated at Nginx with HSTS and `X-Frame-Options` headers. |
| **NFR-012** | Security | Login and ingestion endpoints shall enforce configurable rate limiting (`429 Too Many Requests` + `Retry-After`), and evidence uploads shall enforce magic-byte verification, Pillow decode, size limits (`10 MiB`), and strict `Path.resolve()` containment. |
| **NFR-013** | Maintainability | Edge software shall be organized into single-responsibility modules under `edge/rtqi_edge/` (with `edge/main.py` orchestrator), YAML/env configuration, and structured rotating logs. |
| **NFR-014** | Maintainability | Server schema evolution shall be version-controlled via Alembic migrations, and `server/openapi.json` shall stay 100% synchronized with `FastAPI.openapi()`. |
| **NFR-015** | Portability | All `edge/**/*.py` code shall be strictly compatible with Python 3.6.9 (JetPack 4.6.6 default) AND testable on Python 3.10–3.13 without banned Python 3.7+ syntax/stdlib calls. |
| **NFR-016** | Portability | Central server shall run identically against SQLite (unit/dev tests) and PostgreSQL 15+ (production) using SQLAlchemy 2.0+ ORM abstractions. |
| **NFR-017** | Usability | Web dashboard shall operate cleanly on desktop (≥1280 px) and tablet/mobile viewports (≥375 px) with no Node/npm build step required. |
| **NFR-018** | Usability | Map interface shall gracefully degrade to an offline coordinate grid/canvas overlay if OpenStreetMap tile servers are unreachable on an isolated local LAN. |
| **NFR-019** | Data Integrity | Every uploaded evidence file shall match its declared `sha256_checksum` end-to-end; corrupted uploads shall be rejected with HTTP `400`/`422` and retried by edge. |
| **NFR-020** | Data Integrity | Every pothole status transition, verification decision, merge, split, user role change, and device registration shall be recorded in `Pothole_Status_History` / `System_Audit_Logs`. |
| **NFR-021** | Data Integrity | Local edge SQLite rows and evidence files shall never be deleted until confirmed synced (`completed`) by the central server. |
| **NFR-022** | Storage Efficiency | Derivative `annotated` (JPEG q=85) and `thumbnail` (max 320 px, JPEG q=75) images shall minimize bandwidth/UI load while keeping `original` JPEG q=95 immutable. |
| **NFR-023** | Storage Efficiency | Edge FIFO storage pruner shall maintain free disk headroom above the configured high-watermark (`80%` default) by pruning only synced `completed` images. |
| **NFR-024** | Privacy | Edge `EvidenceManager` shall provide a configurable privacy-blur hook for `annotated`/`thumbnail` derivatives, and server shall restrict `original` evidence downloads to `reviewer`/`admin` by default. |
| **NFR-025** | Observability | Edge logs and server health logs shall exclude raw credentials, JWTs, and API keys while exposing full pipeline latency, queue depth, and GNSS quality telemetry. |

---

## 4. Hardware Requirements Specification (`HR-001` – `HR-013`)

| ID | Subsystem | Hardware Requirement | Verification Status |
|---|---|---|---|
| **HR-001** | Edge Compute | NVIDIA Jetson Nano 4 GB Developer Kit (`P3449` B01 carrier) running JetPack 4.6.x (`L4T R32.7.x`) with active cooling fan recommended for continuous vehicle inference. | Design Target **CONFIRMED**; Bench Unit **UNVERIFIED** |
| **HR-002** | Edge Storage | Minimum 64 GB (128 GB recommended) Industrial/High-Endurance UHS-I microSD (or NVMe/eMMC equivalent) with ≥30% reserved headroom for OS, TensorRT engine, SQLite WAL, and offline evidence queue. | **UNVERIFIED / MISSING** |
| **HR-003** | Sensor HAT | `RTQI_Jetson_HAT` `Rev2_Prod` mated to Jetson `J41` via bottom `J6`, secured with M2.5 standoffs matching the 4 × 2.743 mm mounting holes. | PCB **CONFIRMED**; Mechanical fit **UNVERIFIED** |
| **HR-004** | GNSS Receiver | Onboard `U1` (`NEO-F10N-01B`) on `/dev/ttyTHS1` (38,400 8N1) with `TIMEPULSE` on `J6.32` and `nvgetty.service` disabled. | **CONFIRMED** |
| **HR-005** | GNSS Antenna | External 50 Ω L1/L5 active GNSS antenna (`U.FL` to `J1`, compatible with ~3.3 V `VCC_RF` bias via 10 Ω `R2`, or DC-blocked if passive), mounted with clear sky view. | **UNVERIFIED / MISSING** |
| **HR-006** | RTC & Backup | Onboard `U4` (`DS3231SN#` @ `0x68` on `/dev/i2c-1`) with 3 V CR2032 cell installed in `BT1` (≥1.65 V at `U1.V_BCKP` for GNSS warm start). | PCB **CONFIRMED**; Cell fitted **UNVERIFIED** |
| **HR-007** | IMU & Mag | Onboard `U2` (`ISM330DHCXTR`) on `/dev/spidev0.0` (enabled via `Jetson-IO`) and `U3` (`IIS2MDCTR`) via sensor-hub `0x1E`. | **CONFIRMED** (bench calibration **UNVERIFIED**) |
| **HR-008** | Road Camera | Vibration-mounted road-facing camera (≥1080p or 720p @ ≥30 FPS, global shutter or fast exposure ≤2 ms preferred to limit motion blur at 40–60 km/h) over USB 3.0 UVC or MIPI CSI-2. | **UNVERIFIED / MISSING** |
| **HR-009** | HAT Power Input | Regulated DC ≥12.5 V (max 28 V TVS standoff) at `J3` XT30 OR verified 15 V USB-C PD source at `J4` (buck rising UVLO ~11.38 V precludes 5 V USB sources). | **CONFIRMED** |
| **HR-010** | Jetson Power | Independent regulated 5 V / 4 A supply at Jetson `J25` (with `J48` fitted and HAT `J5` **OPEN**), OR HAT-supplied `J5` (1–2 & 3–4 bridged) **only after** loaded sag (≥4.75 V at module) and thermal qualification. | **UNVERIFIED** under load |
| **HR-011** | Signal Safety | Keep `GNSS_PWR_EN` (`J6.11`), `IMU_PWR_EN` (`J6.12`), and `GNSS_RST_N` (`J6.15`) undriven during normal operation; never power only one board of the mated stack without `Ioff` leakage qualification. | **CONFIRMED** design rule |
| **HR-012** | Central Server | Dedicated local mini-PC/server (x86_64/ARM64, ≥4 CPU cores, ≥8 GB RAM, ≥256 GB SSD/RAID storage) running Ubuntu 22.04/24.04 LTS + PostgreSQL 15+ + Nginx (Option A). | Recommended Target |
| **HR-013** | Network Link | Local LAN / Wi-Fi / 4G LTE uplink between vehicle Jetson and Central Server supporting HTTPS (TCP 443) with store-and-forward tolerance for zero connectivity intervals. | **UNVERIFIED / MISSING** |

---

## 5. Primary Use Cases & Acceptance Criteria

| Use Case ID | Actor(s) | Trigger & Flow Summary | Measurable Acceptance Criteria |
|---|---|---|---|
| **UC-001** | Edge System (`Auto`) | Vehicle drives over pothole with valid GNSS fix → camera captures frames → AI detects + tracker confirms (`≥3` frames) → `EvidenceManager` saves `original`/`annotated`/`thumbnail` + SHA-256 → SQLite WAL stores event → `UploadQueue` syncs event & images → server assigns `PTH-YYYYMMDD-NNNN`. | 1 `Detection_Event` + 3 `Detection_Images` created (not 1 per frame); `sync_status == 'completed'` only after all 3 images ACKed with matching SHA-256. |
| **UC-002** | Edge System (`Auto`) | Vehicle enters urban canyon / tunnel (`gps_fix_status = unavailable`). Detection occurs without GPS fix. | Detection continues; edge saves `latitude=None, longitude=None, location_assignment_method='unavailable'`; server creates unlocated `Pothole_Entity`; dashboard skips map pin and lists it in Unlocated Potholes panel. |
| **UC-003** | Edge System (`Auto`) | Network drops mid-upload or sudden vehicle ignition power-off occurs during `uploading` state. | On restart, SQLite WAL replays committed state; rows stuck in `uploading` reset to `retry_scheduled`; retry succeeds idempotently (`200 duplicate_ignored` if server already persisted). |
| **UC-004** | Edge System (`Auto`) | Vehicle drives for days offline until local storage exceeds `80%` watermark. | Storage pruner deletes oldest `completed` evidence files FIFO; 100% of `pending`/`event_synced`/`retry_scheduled` records & images remain intact on disk. |
| **UC-005** | `Operator` | Maintenance crew views verified potholes on GIS map, assigns crew, updates status `open` → `in_progress` → `resolved` with `maintenance_notes`. | `PATCH /status` returns `200`; `Pothole_Status_History` + `System_Audit_Logs` record transition; `operator` attempt to alter `verification_status` returns `403`. |
| **UC-006** | `Reviewer` | Reviewer inspects `original` + `annotated` images in detail view, marks pothole `verified` (or `rejected` false positive), or merges two duplicate entities / splits a mistakenly merged entity. | `original` image cannot be overwritten; merge moves events/images and sets `merged_into_id`; split creates new `Pothole_Entity` and updates `observation_count`. |
| **UC-007** | `Admin` | Admin registers new Jetson device (`POST /devices/register`), rotates API key, manages user roles, and monitors offline alerts (`>120 s` heartbeat gap). | Device receives one-time API key (stored only as PBKDF2-SHA256 hash); offline devices appear flagged in `/api/v1/devices` and KPI card. |
| **UC-008** | `Viewer` / `Reviewer` | Municipal engineer filters potholes by date/zone/severity and exports CSV, XLSX, PDF report, and ZIP evidence bundle. | All 4 exports return HTTP 200 with matching filtered scope, linked coordinates, and `manifest.csv` in ZIP. |

---

## 6. Requirement Traceability Matrix (RTM)

| Req ID | Design Module / Layer | Primary Source File(s) | Automated / Hardware Test Case(s) | Completion Status |
|---|---|---|---|---|
| **FR-001, FR-002** | Edge: Camera Manager | `edge/rtqi_edge/camera_manager.py` | `tests/edge/test_edge_units.py`, `tests/hardware/test_hardware_placeholders.py` | `Tested` *(software-verified; HW camera test Not Started (Hardware))* |
| **FR-003** | Edge: Frame Processor | `edge/rtqi_edge/frame_processor.py` | `tests/edge/test_edge_units.py` | `Tested` *(software-verified)* |
| **FR-004, FR-005** | Edge: AI Inference & Event Mgr | `edge/rtqi_edge/ai_inference.py`, `edge/rtqi_edge/event_manager.py` | `tests/edge/test_edge_units.py`, `tests/integration/test_edge_to_server_sync.py` | `Tested` *(software-verified)* |
| **FR-006, FR-007** | Edge: Validator & SeverityEstimator | `edge/rtqi_edge/detection_validator.py` | `tests/edge/test_edge_units.py` | `Tested` *(software-verified)* |
| **FR-008, FR-009** | Edge: Detection Tracker | `edge/rtqi_edge/detection_tracker.py` | `tests/edge/test_edge_units.py` | `Tested` *(software-verified)* |
| **FR-010 – FR-013** | Edge: GPS & Time Sync | `edge/rtqi_edge/gps_manager.py`, `edge/rtqi_edge/time_sync.py` | `tests/edge/test_edge_units.py`, `tests/hardware/test_hardware_placeholders.py` | `Tested` *(software-verified; HW GNSS/RTC test Not Started (Hardware))* |
| **FR-014 – FR-016** | Edge: Evidence Manager | `edge/rtqi_edge/evidence_manager.py` | `tests/edge/test_edge_units.py`, `tests/edge/test_edge_outbox_recovery.py` | `Tested` *(software-verified)* |
| **FR-017 – FR-020** | Edge: Local DB & Upload Queue | `edge/rtqi_edge/local_db.py`, `edge/rtqi_edge/upload_queue.py`, `edge/rtqi_edge/server_client.py`, `edge/sql/init_edge.sql` | `tests/edge/test_edge_outbox_recovery.py`, `tests/integration/test_edge_to_server_sync.py` | `Tested` *(software-verified)* |
| **FR-021, FR-022** | Server: Auth & Ingestion API | `server/app/routers/auth.py`, `server/app/routers/detections.py`, `server/app/security.py` | `tests/server/test_api_rbac_and_auth.py`, `tests/server/test_ingestion_association_exports.py` | `Tested` *(software-verified)* |
| **FR-023, FR-024** | Server: Association & Registry | `server/app/services/association.py`, `server/app/models.py` | `tests/server/test_ingestion_association_exports.py`, `tests/server/test_schema_and_migrations.py` | `Tested` *(software-verified)* |
| **FR-025, FR-033** | Server: Evidence Storage & Guard | `server/app/routers/detections.py`, `server/app/routers/potholes.py`, `server/app/services/evidence_store.py` | `tests/server/test_ingestion_association_exports.py`, `tests/server/test_api_rbac_and_auth.py` | `Tested` *(software-verified)* |
| **FR-026 – FR-028** | Edge/Server: Health, Devices, Users | `edge/rtqi_edge/health_monitor.py`, `server/app/routers/devices.py`, `server/app/routers/auth.py`, `server/app/routers/system.py`, `server/app/services/audit.py` | `tests/edge/test_edge_units.py`, `tests/server/test_api_rbac_and_auth.py`, `tests/server/test_ingestion_association_exports.py` | `Tested` *(software-verified)* |
| **FR-029 – FR-032** | Dashboard: Map, Detail, Workflow | `dashboard/index.html`, `dashboard/js/{api,app,map,pothole_detail,devices}.js`, `server/app/routers/potholes.py` | `tests/frontend/test_dashboard_static.py`, `tests/server/test_api_rbac_and_auth.py`, `tests/server/test_ingestion_association_exports.py` | `Tested` *(software-verified)* |
| **FR-034, FR-035** | Server/Dashboard: Analytics & Exports | `server/app/routers/analytics.py`, `server/app/routers/exports.py`, `server/app/services/{analytics,exports}.py`, `dashboard/js/analytics.js` | `tests/server/test_ingestion_association_exports.py`, `tests/frontend/test_dashboard_static.py` | `Tested` *(software-verified)* |
| **FR-036 – FR-038** | Edge: HAT Sensors & Portability | `edge/rtqi_edge/hat_sensors.py`, `edge/rtqi_edge/config_manager.py`, `edge/main.py` | `tests/edge/test_python36_compat.py`, `tests/edge/test_edge_units.py`, `tests/hardware/test_hardware_placeholders.py` | `Tested` *(software-verified; HW SPI/I2C test Not Started (Hardware))* |
| **NFR-001 – NFR-025** | Cross-Cutting (Edge/Server/UI) | `edge/rtqi_edge/*.py`, `server/app/**/*.py`, `dashboard/**` | `tests/edge/{test_edge_units,test_edge_outbox_recovery,test_python36_compat}.py`, `tests/server/{test_api_rbac_and_auth,test_ingestion_association_exports,test_schema_and_migrations}.py`, `tests/frontend/test_dashboard_static.py`, `tests/integration/test_edge_to_server_sync.py` | `Tested` *(software-verified)* |
| **HR-001 – HR-013** | Layer A: Hardware & Bench Stack | `docs/PHASE0_HARDWARE_DISCOVERY.md`, `examples/rtqi_hat.py` | `tests/hardware/test_hardware_placeholders.py` (`hardware` marker — Not Executed) | `Not Started (Hardware)` |
