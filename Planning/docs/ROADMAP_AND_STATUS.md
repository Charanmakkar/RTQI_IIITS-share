# 14-Stage Implementation Roadmap, Status Register & Decision Log (`ROADMAP_AND_STATUS.md`)

**Project:** AI-Powered Pothole Detection, Geo-Tagging & Monitoring System (`RTQI_pcb`)  
**Scope:** Section 19 (14 Stages × 13 Required Subsections), Dependency Schedule & Section 26 Registers  
**Integrity Rule:** `Implemented`, `Tested`, and `Verified` are strictly distinct statuses. Hardware-dependent stages remain `Blocked` / `Not Executed on Hardware` until physical bench and vehicle tests are executed.

---

## 1. Dependency-Aware Project Schedule

```mermaid
gantt
    title RTQI 14-Stage Engineering Delivery Schedule
    dateFormat  YYYY-MM-DD
    section Phase A: Discovery & Design
    Stage 1 Discovery & Pinout       :s1, 2026-12-19, 2d
    Stage 2 SRS & HRS                :s2, after s1, 2d
    Stage 3 System Architecture      :s3, after s2, 2d
    section Phase B: Hardware & OS (Bench)
    Stage 4 Hardware Integration     :s4, after s1, 4d
    Stage 5 Jetson Environment       :s5, after s4, 2d
    section Phase C: AI & Edge Software
    Stage 6 AI Model & Export        :s6, after s3, 5d
    Stage 7 Edge Application         :s7, after s3, 5d
    Stage 8 Local SQLite & Sync      :s8, after s7, 3d
    section Phase D: Server, API & UI
    Stage 9 Server & Database        :s9, after s3, 4d
    Stage 10 REST APIs               :s10, after s9, 3d
    Stage 11 Web Dashboard           :s11, after s10, 4d
    section Phase E: Validation & Release
    Stage 12 E2E Software & Stack    :s12, after s8 s11, 3d
    Stage 13 Vehicle Field Trials    :s13, after s5 s6 s12, 5d
    Stage 14 Production Deployment   :s14, after s13, 2d
```

---

## 2. Complete 14-Stage Implementation Roadmap (Section 19)

### Stage 1: Discovery
1. **Objective:** Complete hardware inventory (`Rev2_Prod` BOM + Jetson B01), PCB netlist reverse engineering (`J6`↔`J41` physical vs logical GPIO), risk register, and missing-hardware list.
2. **Prerequisites:** Access to Altium outputs, BOM CSV, KiCad netlist XML, and existing `docs/hardware-review.md`.
3. **Required Hardware:** None required for CAD/BOM audit; physical PCB + Jetson + multimeter required before Stage 4.
4. **Required Software:** Text/XML/CSV inspection tools, KiCad/Altium viewers.
5. **Installation Commands:** `python --version` (stdlib `xml.etree.ElementTree` parses `schematic-netlist.xml`).
6. **Configuration:** Apply classification labels (`CONFIRMED`, `PROBABLE`, `UNVERIFIED / MISSING`).
7. **Files to Create:** `docs/PHASE0_HARDWARE_DISCOVERY.md`.
8. **Entrypoint / Module Summary:** Discovery & pinout specification covering all 103 PCB designators and 40 header pins.
9. **Expected Output:** Traceable BOM inventory, 40-pin physical/logical GPIO table, connection matrix, compatibility report, and open questions.
10. **Testing Instructions:** Cross-check every pin in `PHASE0_HARDWARE_DISCOVERY.md` against `schematic-netlist.xml` and `RTQI_Jetson_HAT_Rev2_Prod_BOM.csv`.
11. **Troubleshooting:** Resolve any `Rev2_Prod` vs `V3` pin discrepancies (`pins 11, 12, 33, 36, 37`) by checking PCB silkscreen.
12. **Completion Criteria:** Zero fabricated specs; all unverified external peripherals explicitly flagged.
13. **Dependencies for Next Stage:** Stage 1 findings feed Stage 2 HRS and Stage 4 bench safety checklist.

---

### Stage 2: Requirements
1. **Objective:** Establish formal Functional (`FR-*`), Non-Functional (`NFR-*`), and Hardware (`HR-*`) specifications, use cases, acceptance criteria, and Requirement Traceability Matrix (RTM).
2. **Prerequisites:** Stage 1 complete.
3. **Required Hardware:** None.
4. **Required Software:** Markdown/schema editor.
5. **Installation Commands:** N/A (documentation deliverable).
6. **Configuration:** Align all enum strings and identifier names with `SPEC.md` §2.
7. **Files to Create:** `docs/SRS_HRS.md`.
8. **Entrypoint / Module Summary:** Formal specification (`FR-001`..`FR-038`, `NFR-001`..`NFR-025`, `HR-001`..`HR-013`, `UC-001`..`UC-008`, RTM).
9. **Expected Output:** Complete traceable requirements baseline linking every requirement to module, source file, and test case.
10. **Testing Instructions:** Audit RTM coverage against planned `edge/`, `server/`, `dashboard/`, and `tests/` modules.
11. **Troubleshooting:** Reconcile conflicting terminology (e.g., `Detection_Event` vs `Pothole_Entity`) before Stage 3.
12. **Completion Criteria:** 100% of Section 5 categories assigned unique IDs and acceptance criteria.
13. **Dependencies for Next Stage:** Stage 2 defines constraints for Stage 3 architecture.

---

### Stage 3: Architecture
1. **Objective:** Design the 5-layer architecture, technology decision matrix, Native-vs-Docker evaluation, CV/AI/GPS/Sync/DB/API designs, security threat model, and editable architecture diagrams.
2. **Prerequisites:** Stages 1 and 2 complete.
3. **Required Hardware:** None.
4. **Required Software:** Python `matplotlib` + `Pillow` (for rendering diagrams), Mermaid/Draw.io viewers.
5. **Installation Commands:** `python -m pip install --user matplotlib pillow`
6. **Configuration:** Standardize UTC timestamps, UUIDv4 keys, 11 server tables, 4 edge SQLite tables, and `/api/v1/*` contracts.
7. **Files to Create:** `docs/SYSTEM_ARCHITECTURE.md`, `diagrams/*.mmd`, `diagrams/*.drawio`, `diagrams/rendered/*.png`, `scripts/render_diagrams.py`.
8. **Entrypoint / Module Summary:** `scripts/render_diagrams.py` generates PNG renders for all 8 architecture diagrams.
9. **Expected Output:** Consistent `.mmd`, `.drawio`, and 200+ DPI `.png` diagrams matching `SYSTEM_ARCHITECTURE.md`.
10. **Testing Instructions:** Run `python scripts/render_diagrams.py` and verify all 8 PNG outputs exist and are non-empty.
11. **Troubleshooting:** Ensure Mermaid syntax avoids unescaped special characters; keep XML valid in `.drawio` (`mxfile`).
12. **Completion Criteria:** All 8 diagrams consistent with `SPEC.md` and Stage 2 requirements.
13. **Dependencies for Next Stage:** Architecture freezes interfaces for parallel Stages 6, 7, and 9.

---

### Stage 4: Hardware Integration *(Bench Hardware Required)*
1. **Objective:** Perform unpowered continuity/polarity inspection, standalone HAT rail bring-up (`TP5`/`TP7`/`TP8`), mated stack dual-supply testing, and sensor identity verification (`U4` DS3231, `U2` ISM330DHCX, `U3` IIS2MDC, `U1` NEO-F10N + 1PPS, camera, PSU).
2. **Prerequisites:** Stage 1 pre-power-on checklist; physical Jetson Nano B01, `Rev2_Prod` HAT, bench PSU (`12.5 V`), Jetson `5 V/4 A` PSU, L1/L5 antenna, camera.
3. **Required Hardware:** Multimeter/oscilloscope, Jetson Nano B01, `RTQI_Jetson_HAT Rev2_Prod`, J3/J4 power source, antenna, UVC/CSI camera.
4. **Required Software:** `i2c-tools`, `lsof`, `v4l-utils`, `examples/rtqi_hat.py`.
5. **Installation Commands:** `sudo apt-get update && sudo apt-get install -y i2c-tools lsof v4l-utils`
6. **Configuration:** Keep `J5` **OPEN** and `J2` **OPEN**; run `sudo /opt/nvidia/jetson-io/jetson-io.py` to enable SPI0 (`pins 19,21,23,24`); stop `nvgetty.service`.
7. **Files to Create:** Bench measurement log (recorded into Stage 4 test results; hardware verification script already in `examples/rtqi_hat.py`).
8. **Entrypoint / Module Summary:** `examples/rtqi_hat.py` subcommands `rtc`, `imu`, `gnss`, `pps`.
9. **Expected Output:** `TP7 ≈ 5.00 V`, `TP8 ≈ 3.30 V`, `WHO_AM_I` `0x6B` & `0x40`, RTC UTC, checksum-valid NMEA, ~1.000 s PPS edges, `/dev/video*` enumeration.
10. **Testing Instructions:** Execute `docs/jetson-bringup.md` sequence step-by-step and record measured voltages/currents.
11. **Troubleshooting:** No buck output → check `V_BUS > 11.4 V`; SPI fails → verify `Jetson-IO` reboot; garbled UART → stop `nvgetty`.
12. **Completion Criteria:** All bench electrical/sensor checks pass and are logged (never mark `Verified` before running on physical hardware).
13. **Dependencies for Next Stage:** Qualified hardware stack unlocks Stage 5 and Stage 13.

---

### Stage 5: Jetson Environment
1. **Objective:** Provision JetPack 4.6.6 (`L4T R32.7.6`), system packages, Python 3.6.9 dependencies, persistent `nvgetty` disablement, `Jetson-IO` DT overlay, and user permissions (`gpio`, `i2c`, `spi`, `dialout`, `video`).
2. **Prerequisites:** Stage 4 bench verification passed.
3. **Required Hardware:** Jetson Nano B01 + ≥64 GB microSD.
4. **Required Software:** JetPack 4.6.6, Python 3.6.9, OpenCV (system GStreamer build), TensorRT 8.2.x, `pip` deps (`edge/requirements.txt`).
5. **Installation Commands:**
   ```bash
   sudo apt-get update && sudo apt-get install -y python3-pip python3-dev build-essential i2c-tools v4l-utils libjpeg-dev zlib1g-dev
   sudo systemctl disable --now nvgetty.service
   sudo usermod -aG dialout,i2c,spi,gpio,video $USER
   bash edge/scripts/install_jetson.sh
   ```
6. **Configuration:** `/etc/rtqi-edge/edge.env` and `/etc/rtqi-edge/edge.yaml` (from `edge/config/edge.example.yaml`).
7. **Files to Create:** `edge/scripts/install_jetson.sh`, `edge/requirements.txt`, `edge/config/edge.example.yaml`, `edge/.env.example`, `edge/systemd/rtqi-edge.service`.
8. **Entrypoint / Module Summary:** Environment bootstrap & `edge/systemd/rtqi-edge.service` systemd unit.
9. **Expected Output:** `python3 -c "import cv2, spidev, smbus2, serial, Jetson.GPIO"` succeeds under service user; `nvpmodel -m 0` + `jetson_clocks` active.
10. **Testing Instructions:** Run `python3 examples/rtqi_hat.py --help` and `v4l2-ctl --list-devices`.
11. **Troubleshooting:** `PermissionError` on `/dev/spidev0.0` or `/dev/ttyTHS1` → verify group membership and re-login/udev rules.
12. **Completion Criteria:** Reproducible native environment ready for `edge/main.py`.
13. **Dependencies for Next Stage:** Required for running `edge/` on physical Jetson in Stage 13.

---

### Stage 6: AI Model
1. **Objective:** Prepare sequence-grouped pothole datasets, train YOLOv8n/YOLO11n on workstation GPU, export ONNX (`opset=12`), generate TensorRT FP16 build commands, and run repeatable evaluation metrics.
2. **Prerequisites:** Stage 3 architecture.
3. **Required Hardware:** Training workstation with NVIDIA GPU (≥8 GB VRAM recommended) for training; Jetson Nano for on-device `trtexec` compilation.
4. **Required Software:** Python 3.10+, PyTorch, Ultralytics, ONNX, `onnxruntime`, `numpy`, `Pillow`, `PyYAML`.
5. **Installation Commands:** `python -m pip install --user ultralytics onnx onnxruntime pyyaml numpy pillow` (on training workstation).
6. **Configuration:** `edge/models/model_manifest.yaml` (records `version_tag`, `input_size`, `classes`, `sha256`, `calibration_status`).
7. **Files to Create:** `edge/models/model_manifest.yaml`, `edge/tools/prepare_dataset.py`, `edge/tools/train_model.py`, `edge/tools/export_onnx.py`, `edge/tools/evaluate_model.py`.
8. **Entrypoint / Module Summary:** CLI tools for leakage-free dataset splitting, training wrapper, ONNX/TRT export, and offline evaluation.
9. **Expected Output:** Verified train/val/test split (zero shared `recording_id` across splits), exported `.onnx` + `trtexec` command, evaluation report (`Precision`, `Recall`, `F1`, `mAP@50`, `mAP@50:95`, FPS, latency).
10. **Testing Instructions:** Run `python -m pytest tests/edge/test_edge_units.py -k "ai_tools" -v` on synthetic datasets/predictions to verify leakage guard & metric math offline.
11. **Troubleshooting:** TensorRT FP16 engine files are GPU-architecture-specific; always compile `.onnx` → `.engine` on the target Jetson Nano, never on an x86 workstation.
12. **Completion Criteria:** Tooling tested offline; real weights flagged `UNVERIFIED / MISSING` until municipal dataset training completes.
13. **Dependencies for Next Stage:** Provides model artifact/manifest consumed by Stage 7 `AIInferenceEngine`.

---

### Stage 7: Edge Application
1. **Objective:** Implement all 15 modular edge components (`edge/rtqi_edge/*.py`) + `hat_sensors.py` + `edge/main.py` strictly compatible with Python 3.6.9 and testable via mock adapters.
2. **Prerequisites:** Stage 3 architecture.
3. **Required Hardware:** None for software unit/integration testing; Jetson + HAT + camera for hardware mode.
4. **Required Software:** Python 3.6.9+ (tested on Windows Python 3.13 & Jetson 3.6.9), `numpy`, `Pillow`, `PyYAML`, `requests`.
5. **Installation Commands:** `python -m pip install --user -r edge/requirements.txt`
6. **Configuration:** `edge/config/edge.example.yaml`, `edge/.env.example`.
7. **Files to Create:** `edge/main.py`, `edge/rtqi_edge/__init__.py`, `edge/rtqi_edge/camera_manager.py`, `edge/rtqi_edge/frame_processor.py`, `edge/rtqi_edge/ai_inference.py`, `edge/rtqi_edge/detection_tracker.py`, `edge/rtqi_edge/detection_validator.py`, `edge/rtqi_edge/gps_manager.py`, `edge/rtqi_edge/time_sync.py`, `edge/rtqi_edge/evidence_manager.py`, `edge/rtqi_edge/event_manager.py`, `edge/rtqi_edge/hat_sensors.py`, `edge/rtqi_edge/health_monitor.py`, `edge/rtqi_edge/logging_manager.py`, `edge/rtqi_edge/config_manager.py`, `edge/README.md`.
8. **Entrypoint / Module Summary:** `python3 edge/main.py --config edge/config/edge.example.yaml` (or `--mock --once --no-sync`) runs capture → inference → tracking → validation/severity → GPS sync → evidence → local DB.
9. **Expected Output:** Confirmed potholes emit 1 deduplicated `Detection_Event` per pass + 3 JPEG evidence files + SHA-256 checksums.
10. **Testing Instructions:** `python -m pytest tests/edge/ -v` (includes AST Python 3.6.9 syntax/stdlib scan).
11. **Troubleshooting:** Any Python 3.7+ API (`time.monotonic_ns`, `dataclasses`, `fromisoformat`) will fail the AST gate test; use Stage 7 helpers.
12. **Completion Criteria:** All edge module tests and Python 3.6.9 AST checks pass.
13. **Dependencies for Next Stage:** Feeds Stage 8 local persistence and upload queue.

---

### Stage 8: Local Storage & Offline Sync
1. **Objective:** Implement SQLite `WAL` persistence (`edge/rtqi_edge/local_db.py`, `edge/sql/init_edge.sql`), resilient upload worker (`edge/rtqi_edge/upload_queue.py`), HTTPS client (`edge/rtqi_edge/server_client.py`), crash recovery, and FIFO completed-only pruning.
2. **Prerequisites:** Stage 7 event/evidence contracts.
3. **Required Hardware:** None for software tests.
4. **Required Software:** Python `sqlite3` (stdlib), `requests`.
5. **Installation Commands:** `sqlite3 --version` (stdlib `sqlite3` in Python).
6. **Configuration:** `base_backoff_sec`, `max_backoff_sec`, `high_watermark_pct` (`80`), `batch_size`.
7. **Files to Create:** `edge/sql/init_edge.sql`, `edge/rtqi_edge/local_db.py`, `edge/rtqi_edge/upload_queue.py`, `edge/rtqi_edge/server_client.py`.
8. **Entrypoint / Module Summary:** `UploadQueueManager.process_once()` drains pending events, evidence uploads, and GPS batches idempotently.
9. **Expected Output:** `event_synced` transitions to `completed` only after all 3 evidence files ACK; power-loss simulation recovers `uploading` rows; FIFO pruner preserves unsynced items.
10. **Testing Instructions:** `python -m pytest tests/edge/test_edge_outbox_recovery.py -v`.
11. **Troubleshooting:** `database is locked` → verify `WAL` mode and `busy_timeout=5000` on every SQLite connection.
12. **Completion Criteria:** Offline outbox, exponential backoff, crash recovery, and FIFO pruning pass automated tests.
13. **Dependencies for Next Stage:** Requires Stage 10 API endpoints for end-to-end integration.

---

### Stage 9: Server & Database
1. **Objective:** Build FastAPI application core, SQLAlchemy 2.0 models for all 11 tables, Alembic migrations, PostgreSQL init SQL, PBKDF2-SHA256 user/device auth, 4-role RBAC, rate limiter, and secure filesystem evidence storage.
2. **Prerequisites:** Stage 3 DB & security architecture.
3. **Required Hardware:** Central server host (or dev workstation).
4. **Required Software:** Python 3.10+, FastAPI, Uvicorn, SQLAlchemy `>=2.0`, Alembic, PyJWT, Pillow, ReportLab, OpenPyXL, PostgreSQL 15+ (prod) / SQLite (dev).
5. **Installation Commands:** `python -m pip install --user -r server/requirements.txt`
6. **Configuration:** `server/.env.example` (`DATABASE_URL`, `JWT_SECRET_KEY`, `EVIDENCE_STORAGE_ROOT`, `INIT_ADMIN_USERNAME`, `INIT_ADMIN_PASSWORD`).
7. **Files to Create:** `server/app/main.py`, `server/app/{config,database,models,schemas,security,bootstrap,cli}.py`, `server/alembic/*`, `server/sql/{init_postgres,sample_queries,seed_demo}.sql`, `server/scripts/{install_server,backup_db,restore_db}.sh`.
8. **Entrypoint / Module Summary:** `python -m app.cli seed-admin` & `uvicorn app.main:app --host 127.0.0.1 --port 8000`.
9. **Expected Output:** All 11 tables created cleanly via Alembic on both SQLite and PostgreSQL; initial admin seeded idempotently.
10. **Testing Instructions:** `python -m pytest tests/server/test_schema_and_migrations.py -v`.
11. **Troubleshooting:** Check `DATABASE_URL` driver (`sqlite:///` vs `postgresql+psycopg2://`); verify `EVIDENCE_STORAGE_ROOT` is writable.
12. **Completion Criteria:** Schema, migrations, auth, RBAC, and storage path/magic-byte guards pass automated tests.
13. **Dependencies for Next Stage:** Provides persistence & auth foundation for Stage 10 APIs.

---

### Stage 10: APIs
1. **Objective:** Implement all `/api/v1/*` REST routes, idempotent event/batch/GPS ingestion, two-tier spatial/track association, concurrency-safe `pothole_code`, unknown `model_version_tag` auto-registration, evidence retry/409 handling, analytics, exports, and synchronized `server/openapi.json`.
2. **Prerequisites:** Stage 9 complete.
3. **Required Hardware:** None.
4. **Required Software:** Same as Stage 9 (`httpx` for FastAPI `TestClient`).
5. **Installation Commands:** `python -m pip install --user httpx pytest`
6. **Configuration:** `ASSOCIATION_RADIUS_M=8.0`, `HEARTBEAT_OFFLINE_THRESHOLD_SEC=120`, `MAX_EVIDENCE_UPLOAD_BYTES=10485760`.
7. **Files to Create:** `server/app/routers/{auth,devices,detections,potholes,analytics,exports,system}.py`, `server/app/schemas.py`, `server/app/services/{association,evidence_store,analytics,audit,exports}.py`, `server/openapi.json`.
8. **Entrypoint / Module Summary:** Versioned FastAPI router `/api/v1/*` + static `server/openapi.json` snapshot.
9. **Expected Output:** All ingestion, RBAC, merge/split, analytics, and CSV/XLSX/PDF/ZIP export endpoints operational and matching `openapi.json`.
10. **Testing Instructions:** `python -m pytest tests/server/ -v`.
11. **Troubleshooting:** If `openapi.json` parity test fails, regenerate snapshot from `app.openapi()` via `cd server && python -m app.cli export-openapi`.
12. **Completion Criteria:** 100% of API, idempotency, RBAC, security, and OpenAPI parity tests pass.
13. **Dependencies for Next Stage:** Supplies live APIs consumed by Stage 11 Web Dashboard.

---

### Stage 11: Dashboard
1. **Objective:** Build responsive GIS web dashboard (`dashboard/`) with JWT login, 10 KPI cards, Leaflet map (clustering, heatmap, status markers, filters, search, unlocated pothole panel), Bearer-blob evidence gallery, management actions, Chart.js analytics, device health view, and export UI.
2. **Prerequisites:** Stage 10 APIs complete.
3. **Required Hardware:** None.
4. **Required Software:** Modern browser + FastAPI `StaticFiles` (zero Node/npm).
5. **Installation Commands:** Served automatically by FastAPI at `/` when `dashboard/` exists.
6. **Configuration:** Relative `/api/v1` base URL; optional offline tile fallback toggle.
7. **Files to Create:** `dashboard/index.html`, `dashboard/css/styles.css`, `dashboard/js/{api,app,map,pothole_detail,analytics,devices}.js`.
8. **Entrypoint / Module Summary:** `dashboard/index.html` mounted at `/` by `server/app/main.py`.
9. **Expected Output:** Interactive map, unlocated list, Bearer-blob image modal, role-aware action buttons, charts, and exports.
10. **Testing Instructions:** `python -m pytest tests/frontend/test_dashboard_static.py -v`.
11. **Troubleshooting:** If images show broken icons, verify `fetch()` passes `Authorization: Bearer` header and converts response to `URL.createObjectURL(blob)`.
12. **Completion Criteria:** All dashboard static, DOM ID, Bearer-blob, unlocated-filter, and JS syntax checks pass.
13. **Dependencies for Next Stage:** Enables Stage 12 end-to-end integration testing.

---

### Stage 12: Integration
1. **Objective:** Execute full software end-to-end tests across Edge → SQLite WAL → Server API → Server DB/Storage → Dashboard + Master DOCX/XLSX deliverables (`Gate 1`).
2. **Prerequisites:** Stages 7, 8, 9, 10, 11 (and M6 deliverables) complete.
3. **Required Hardware:** None for Gate 1 software integration; bench stack optional.
4. **Required Software:** Full test suite (`pytest`, `httpx`, `python-docx`, `openpyxl`, `matplotlib`, `Pillow`).
5. **Installation Commands:** `python -m pip install --user pytest httpx python-docx openpyxl reportlab pyjwt python-multipart matplotlib pillow`
6. **Configuration:** Isolated temp SQLite DBs and temp `EVIDENCE_STORAGE_ROOT` via `pytest` fixtures.
7. **Files to Create:** `pytest.ini`, `tests/conftest.py`, `tests/edge/{test_edge_units,test_edge_outbox_recovery,test_python36_compat}.py`, `tests/server/{test_api_rbac_and_auth,test_ingestion_association_exports,test_schema_and_migrations}.py`, `tests/frontend/test_dashboard_static.py`, `tests/deliverables/{test_diagrams_quality,test_docs_and_workbooks}.py`, `tests/integration/test_edge_to_server_sync.py`, `tests/hardware/test_hardware_placeholders.py`.
8. **Entrypoint / Module Summary:** `python -m pytest -v --tb=short`.
9. **Expected Output:** Exit code `0`; edge → server → query → export → crash-recovery → offline-sync verified end-to-end.
10. **Testing Instructions:** Run `python -m pytest -v --tb=short`.
11. **Troubleshooting:** Inspect test fixture isolation if SQLite files remain locked on Windows (close connections explicitly).
12. **Completion Criteria:** Gate 1 passes with 0 failures; hardware-only tests clearly separated under `hardware` marker.
13. **Dependencies for Next Stage:** Software verified before installing onto vehicle hardware for Stage 13.

---

### Stage 13: Field Trials *(Physical Vehicle & Hardware Required)*
1. **Objective:** Install Jetson + `Rev2_Prod` HAT + camera + L1/L5 antenna + power system into test vehicle; validate detection precision/recall, GPS sync accuracy, offline/online transitions, power/thermals, and vibration durability on real roads.
2. **Prerequisites:** Stages 4, 5, 6 (trained weights), and 12 complete.
3. **Required Hardware:** Test vehicle, complete edge hardware stack, Central Server on LAN/LTE.
4. **Required Software:** Production `edge/` + TensorRT `.engine` + `server/` + `dashboard/`.
5. **Installation Commands:** `sudo systemctl enable --now rtqi-edge.service`
6. **Configuration:** Calibrate camera intrinsics (`K`, `dist_coeffs`), road homography `H_road_plane`, and magnetometer offsets in mounted vehicle.
7. **Files to Create:** Field trial calibration YAML + signed field acceptance report.
8. **Entrypoint / Module Summary:** `rtqi-edge.service` running live road-inspection trips.
9. **Expected Output:** Sustained ≥10–15 FPS, <10 m GPS geo-tag error, zero lost detections across cellular dead zones, safe thermal margin (<80 °C SoC).
10. **Testing Instructions:** Drive standardized test routes at 20/40/60 km/h across day/dusk/shadowed roads; compare logged potholes against ground-truth survey.
11. **Troubleshooting:** Motion blur at 60 km/h → shorten camera shutter exposure; GPS multipath → relocate antenna to roof ground plane.
12. **Completion Criteria:** Field trial KPIs signed off; transitions hardware requirements from `Tested` to `Verified`.
13. **Dependencies for Next Stage:** Required before municipal production rollout in Stage 14.

---

### Stage 14: Production Deployment
1. **Objective:** Harden Nginx HTTPS/TLS, systemd services, automated encrypted backups, log rotation, monitoring alerts, and ongoing maintenance cadence.
2. **Prerequisites:** Stages 12 & 13 complete.
3. **Required Hardware:** Production Central Local Server + hardened vehicle Jetson fleet.
4. **Required Software:** Nginx, OpenSSL, `pg_dump`/`sqlite3`, `logrotate`, `systemd`.
5. **Installation Commands:** `bash server/scripts/install_server.sh` + `docs/PROJECT_EXECUTION_GUIDE.md` Guides A–G.
6. **Configuration:** Production `.env` secrets (`chmod 600` `/opt/rtqi/server/.env` & `/etc/rtqi-edge/edge.env`), firewall (`ufw` allow `443/tcp`, `22/tcp`), `BACKUP_PASSPHRASE`.
7. **Files to Create:** `docs/PROJECT_EXECUTION_GUIDE.md`, `server/deploy/nginx.conf.example`, `server/systemd/rtqi-server.service`, `edge/systemd/rtqi-edge.service`, `server/scripts/backup_db.sh`, `server/scripts/restore_db.sh`.
8. **Entrypoint / Module Summary:** Automated `systemd` services + cron/timer backup & health monitoring.
9. **Expected Output:** Reboot-resilient HTTPS server, automated encrypted daily DB+evidence backups, active fleet monitoring.
10. **Testing Instructions:** Perform full server/Jetson reboot drill, restore backup into staging DB, and verify HTTPS endpoints.
11. **Troubleshooting:** Check `journalctl -u rtqi-server -u nginx` and `/api/v1/system/health`.
12. **Completion Criteria:** Backup restore drill verified, TLS validated, maintenance schedule active.
13. **Dependencies for Next Stage:** Operational steady state (continuous maintenance per `PROJECT_EXECUTION_GUIDE.md`).

---

## 3. Project Status Register (Section 26)

| ID | Task | Status | Dependency | Evidence | Remarks |
|---|---|---|---|---|---|
| `M1-01` | Phase 0 Hardware Discovery & Pinout (`docs/PHASE0_HARDWARE_DISCOVERY.md`) | `Tested` | Repo BOM/netlist/docs | `docs/PHASE0_HARDWARE_DISCOVERY.md`, `tests/deliverables/test_docs_and_workbooks.py` | Software/doc checks pass; physical bench & external HW remain `UNVERIFIED`. |
| `M1-02` | Formal SRS & HRS + RTM (`docs/SRS_HRS.md`) | `Tested` | `M1-01` | `docs/SRS_HRS.md`, `tests/deliverables/test_docs_and_workbooks.py` | Traceability links all FR/NFR/HR to implemented paths & tests. |
| `M1-03` | System Architecture & Security Model (`docs/SYSTEM_ARCHITECTURE.md`) | `Tested` | `M1-02` | `docs/SYSTEM_ARCHITECTURE.md`, `tests/deliverables/test_docs_and_workbooks.py` | Native vs Docker, AI, Sync, DB, Threat Model verified against codebase. |
| `M1-04` | 14-Stage Roadmap & Registers (`docs/ROADMAP_AND_STATUS.md`) | `Tested` | `M1-03` | `docs/ROADMAP_AND_STATUS.md`, `tests/deliverables/test_docs_and_workbooks.py` | All 14 stages × 13 subsections and status register synchronized. |
| `M1-05` | Execution Guide & Install Guides A–G (`docs/PROJECT_EXECUTION_GUIDE.md`) | `Tested` | `M1-03` | `docs/PROJECT_EXECUTION_GUIDE.md`, `tests/deliverables/test_docs_and_workbooks.py` | Aligned with `edge/`, `server/`, `dashboard/`, Nginx/TLS & backup scripts. |
| `M2-01` | 8 Editable Architecture Diagrams (`.mmd`, `.drawio`, `.png`) | `Tested` | `M1-03` | `diagrams/*.mmd`, `diagrams/*.drawio`, `diagrams/rendered/*.png`, `scripts/render_diagrams.py` | Verified via `tests/deliverables/test_diagrams_quality.py`. |
| `M3-01` | Edge 15+1 Modules, AI Tools & SQLite WAL (`edge/`) | `Tested` | `M1-03` | `edge/rtqi_edge/*.py`, `edge/main.py`, `edge/tools/*.py`, `tests/edge/*.py` | Python 3.6.9 AST, unit, and WAL recovery tests pass; HW mode pending Stage 4/5. |
| `M4-01` | FastAPI Server, 11-Table DB, Alembic & Exports (`server/`) | `Tested` | `M1-03` | `server/app/**`, `server/alembic/**`, `server/openapi.json`, `tests/server/*.py` | Schema, OpenAPI parity, RBAC, ingestion, association & exports pass. |
| `M5-01` | Web GIS Dashboard (`dashboard/`) | `Tested` | `M4-01` | `dashboard/index.html`, `dashboard/css/styles.css`, `dashboard/js/*.js` | Verified via `tests/frontend/test_dashboard_static.py`. |
| `M6-01` | Master DOCX (34 Sections) & XLSX (29 Sheets) (`deliverables/`) | `Tested` | `M1`–`M5` | `deliverables/*.{docx,xlsx}`, `scripts/build_{docx,xlsx}.py` | Verified via `tests/deliverables/test_docs_and_workbooks.py`. |
| `M7-01` | Comprehensive Software Automated Test Suite (`tests/`) | `Tested` | `M3`–`M6` | `tests/{edge,server,frontend,integration,deliverables}/*.py` | Gate 1 software suite passes; `tests/hardware/test_hardware_placeholders.py` skipped. |
| `HW-01` | Bench Electrical, Stack, Sensor & Camera Bring-Up (Stage 4–5) | `Blocked` | Physical Jetson+HAT+Camera+Antenna | `docs/jetson-bringup.md`, `tests/hardware/test_hardware_placeholders.py` | **Not Executed on Hardware**; awaiting user bench confirmation. |
| `HW-02` | Custom Pothole Dataset & Model Weight Training (Stage 6) | `Blocked` | Labeled road dataset + GPU | `edge/tools/*.py` | Real weights `UNVERIFIED / MISSING`; mock/ONNX seam tested. |
| `HW-03` | Vehicle Field Trials & Production Cutover (Stages 13–14) | `Not Started` | `HW-01`, `HW-02`, `M7-01` | — | Requires physical vehicle testing. |

---

## 4. Engineering Decision Log

| Decision ID | Area | Decision | Rationale | Alternatives Rejected |
|---|---|---|---|---|
| `DEC-001` | Edge Runtime | **Native `systemd` + Python 3.6.9** on Jetson Nano B01 | Avoids 150–300 MB container RAM overhead on 4 GB Nano and simplifies SPI/I²C/UART/GPIO/CSI hardware access on EOL JetPack 4.6.6. | Docker (`nvidia-l4t`), Snap |
| `DEC-002` | Edge Storage | **SQLite (`WAL` mode)** local outbox | Embedded ACID storage (not MySQL Lite); crash-safe atomic transactions with zero daemon overhead. | JSON flat files, MariaDB on edge |
| `DEC-003` | Server Stack | **FastAPI + SQLAlchemy 2.0 + Alembic + PostgreSQL 15+ (prod) / SQLite (dev)** | Strict Pydantic validation, auto OpenAPI, zero-setup SQLite test parity, strong PostgreSQL concurrency/indexing. | Flask + raw SQL, Node.js |
| `DEC-004` | Frontend Stack | **Vanilla HTML5/CSS3/ES6 + Leaflet + Chart.js** | Zero Node/npm build toolchain dependency; lightweight static serving from FastAPI `/`. | React/Vite SPA |
| `DEC-005` | Auth & Crypto | **PBKDF2-SHA256 (`hashlib`) + PyJWT + `Bearer` headers** | Avoids C-extension `bcrypt` compatibility issues on Python 3.13; prevents JWT leakage by banning query-string tokens on evidence URLs. | Query-param tokens, `passlib[bcrypt]` |
| `DEC-006` | Data Model | **Separate `Detection_Event` vs `Pothole_Entity` + decoupled `SeverityEstimator`** | Prevents 1 frame = 1 physical pothole inflation; prevents merging side-by-side potholes; never equates model confidence to physical severity. | Single flat detections table |
| `DEC-007` | Hardware Safety | **Keep `J5` OPEN & pins `11/12/15` undriven during bring-up** | Prevents dual-5 V rail shorting and host-to-unpowered-IC leakage before bench qualification. | Bridging `J5` at first power |

---

## 5. Unresolved Issues & Action Items

| Issue ID | Category | Description | Owner | Target Resolution Stage |
|---|---|---|---|---|
| `ISSUE-001` | Hardware | Exact camera make/model, USB UVC vs MIPI CSI-2 interface, resolution/FPS, FOV, and mounting geometry unspecified. | Project Owner | Stage 4 / 13 |
| `ISSUE-002` | Hardware | Exact L1/L5 GNSS antenna model/gain/DC-bias compatibility and CR2032 (`BT1`) fitted status unconfirmed. | Project Owner | Stage 4 |
| `ISSUE-003` | Power | Choice of power source (`PB2030IN` 15 V PD vs `PB200LZM` 5 V-only vs 3S/4S battery) and whether `J5` single-supply mode will be qualified. | Project Owner | Stage 4 |
| `ISSUE-004` | Hardware | Physical Jetson Nano B01 serial, microSD size/endurance, JetPack L4T build, and Linux sysfs GPIO offsets for pins `7,11,12,15,29,31,32` unverified. | Embedded Eng | Stage 4 / 5 |
| `ISSUE-005` | KiCad Port | `KiCad_Conversion` has 16 ERC and 340 DRC findings (courtyards/starved thermals); native Altium `Rev2_Prod` is clean. Do not fab KiCad export without fixing rules. | PCB Eng | Pre-next PCB spin |
| `ISSUE-006` | AI/ML | Custom municipal pothole dataset and trained `.onnx`/`.engine` weights not yet supplied; software ships with deterministic mock/ONNX seam. | AI/ML Eng | Stage 6 |
