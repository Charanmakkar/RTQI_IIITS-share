# Project Execution, Installation & Operations Guide (`PROJECT_EXECUTION_GUIDE.md`)

**Project:** AI-Powered Pothole Detection, Geo-Tagging & Monitoring System (`RTQI_pcb`)  
**Scope:** Deliverable E (Quick-Start & Failure Recovery), Section 18 Installation Guides **A–G**, Backup/Restore & Section 21 Maintenance Schedule  
**Audience:** Field technicians, embedded Linux engineers, server administrators, and QA operators.

> **Important Pre-Execution Notice:** Software modules (`edge/`, `server/`, `dashboard/`) are designed for **software-verified** execution in development/mock modes and **native hardware execution** on Jetson Nano 4 GB B01 (`JetPack 4.6.6` / `Python 3.6.9`) + `RTQI_Jetson_HAT Rev2_Prod`. Physical hardware checks in Guide A have **not** been executed on hardware by the software build team—always follow `docs/PHASE0_HARDWARE_DISCOVERY.md` §4.2 before applying power.

---

## 1. End-to-End Quick-Start Workflow (What to Do First)

1. **Inspect Hardware First (`docs/PHASE0_HARDWARE_DISCOVERY.md` §4.2):** Confirm `Rev2_Prod` PCB, verify `J5` (`5V SEL`) and `J2` (`SAFEBOOT_N`) are **OPEN**, power HAT standalone (`12.5 V` at `J3` or `15 V PD` at `J4`) and verify `TP5`/`TP7` (`5.0 V`)/`TP8` (`3.3 V`). Power down, mate `J6`↔`J41`, and power Jetson separately via `J25` (`5 V/4 A`, `J48` fitted).
2. **Prepare Central Server & Database (Guides B & C):** Provision Ubuntu 22.04/24.04 LTS server, install PostgreSQL 15+, create `rtqi_db` and `rtqi_user`.
3. **Start Backend & Dashboard (Guides D, E, F & G):** Deploy `server/` + `dashboard/`, run Alembic migrations, seed initial `admin` user, configure Nginx HTTPS (`TCP 443`), and verify `/api/v1/system/health`.
4. **Register Edge Device:** Log into the Web Dashboard or call `POST /api/v1/devices/register` to obtain `DEVICE_ID` (e.g., `jetson-nano-b01-001`) and one-time `DEVICE_API_KEY`.
5. **Provision & Start Jetson Edge App (Guide A):** Enable SPI0 via `Jetson-IO`, stop `nvgetty.service`, verify HAT sensors via `examples/rtqi_hat.py`, configure `/etc/rtqi-edge/edge.yaml` (from `edge/config/edge.example.yaml`) + `/etc/rtqi-edge/edge.env`, and start `rtqi-edge.service`.
6. **Verify End-to-End Detection:** Run `edge/` (live camera or synthetic/video test), confirm event + 3 evidence images (`original`, `annotated`, `thumbnail`) sync to server, open `https://<server-ip>/` in browser, locate pothole on Leaflet map (or Unlocated Panel if GPS unavailable), inspect Bearer-loaded images, and test `Verify` / `Resolve` + `CSV`/`PDF` export.

---

## 2. Section 18 Installation Guides (A through G)

---

### Guide A: NVIDIA Jetson Edge Node (`Jetson Nano 4 GB B01` + `RTQI_Jetson_HAT Rev2_Prod`)

- **Required Hardware:** Jetson Nano 4 GB Developer Kit (`P3449` B01), ≥64 GB High-Endurance microSD, `5 V/4 A` barrel PSU (`J25` + `J48` jumper), `RTQI_Jetson_HAT Rev2_Prod` (`J5` **OPEN**), `12.5 V` bench PSU or `15 V` USB-C PD (`J3`/`J4`), L1/L5 50 Ω GNSS antenna on `J1`, USB UVC or CSI camera, Ethernet/Wi-Fi/LTE uplink.
- **OS Version:** NVIDIA JetPack 4.6.6 (`L4T R32.7.6`, Ubuntu 18.04 LTS, stock Python `3.6.9`, OpenCV `4.1.1+` with GStreamer, TensorRT `8.2.x`).
- **Dependencies (`edge/requirements.txt`):** `spidev==3.6`, `smbus2==0.4.3`, `pyserial==3.5`, `requests>=2.27.1`, `PyYAML>=5.4.1`, `numpy>=1.19.5`, `Pillow>=8.4.0`, plus JetPack `Jetson.GPIO` and system `cv2`.
- **Native vs. Docker:** Native `systemd` + Python `3.6.9` (`venv --system-site-packages`) is **selected** to avoid 150–300 MB Docker daemon overhead on 4 GB RAM and simplify `/dev/spidev0.0`, `/dev/i2c-1`, `/dev/ttyTHS1`, and `Jetson.GPIO` access.

**Installation Commands (on Jetson):**
```bash
sudo apt-get update && sudo apt-get install -y \
  python3-pip python3-dev python3-venv build-essential \
  i2c-tools lsof v4l-utils sqlite3 libjpeg-dev zlib1g-dev

# 1. Free UART2 (/dev/ttyTHS1) from serial console for NEO-F10N GNSS
sudo systemctl disable --now nvgetty.service

# 2. Enable SPI0 (pins 19, 21, 23, 24) via Jetson-IO and reboot
sudo /opt/nvidia/jetson-io/jetson-io.py
# Select: Configure 40-pin expansion header -> Configure header pins manually -> spi1 -> Save and reboot

# 3. Grant hardware device group permissions (re-login required)
sudo usermod -aG dialout,i2c,spi,gpio,video "$USER"

# 4. Create rtqi service user and deploy RTQI edge application under /opt/rtqi/edge
sudo id -u rtqi >/dev/null 2>&1 || sudo useradd --system --home /opt/rtqi --shell /usr/sbin/nologin rtqi
sudo usermod -aG dialout,i2c,spi,gpio,video rtqi
sudo mkdir -p /opt/rtqi/edge /var/lib/rtqi-edge/evidence /var/log/rtqi-edge /etc/rtqi-edge
sudo cp -r edge/. /opt/rtqi/edge/
sudo cp /opt/rtqi/edge/config/edge.example.yaml /etc/rtqi-edge/edge.yaml
sudo cp /opt/rtqi/edge/.env.example /etc/rtqi-edge/edge.env
sudo chmod 600 /etc/rtqi-edge/edge.env
python3 -m venv --system-site-packages /opt/rtqi/venv
/opt/rtqi/venv/bin/pip install --upgrade pip
/opt/rtqi/venv/bin/pip install -r /opt/rtqi/edge/requirements.txt
sudo chown -R rtqi:rtqi /opt/rtqi /var/lib/rtqi-edge /var/log/rtqi-edge /etc/rtqi-edge
# Or run the automated edge installer (installs via system Python /usr/bin/python3 --user):
# bash edge/scripts/install_jetson.sh
```

**Configuration & Environment Variables (`/etc/rtqi-edge/edge.env`, `chmod 600`):**
```ini
RTQI_DEVICE_ID=jetson-nano-b01-001
RTQI_DEVICE_API_KEY=<replace-with-registered-key>
RTQI_SERVER_BASE_URL=https://192.168.1.50/api/v1
RTQI_SERVER_VERIFY_TLS=true
RTQI_CAMERA_SOURCE=usb_uvc
RTQI_CAMERA_ID=cam-front-01
RTQI_CAMERA_DEVICE=/dev/video0
RTQI_GPS_MODE=uart
RTQI_GPS_PORT=/dev/ttyTHS1
RTQI_GPS_BAUDRATE=38400
RTQI_DB_PATH=/var/lib/rtqi-edge/rtqi_edge.db
RTQI_EVIDENCE_DIR=/var/lib/rtqi-edge/evidence
RTQI_LOG_DIR=/var/log/rtqi-edge
RTQI_INFERENCE_BACKEND=tensorrt
RTQI_MODEL_PATH=/opt/rtqi/edge/models/pothole_fp16.engine
RTQI_MODEL_VERSION=yolov8n-pothole-v1.0.0
RTQI_LOG_LEVEL=INFO
```

**Folder Structure (Jetson):**
```text
/opt/rtqi/edge/            # rtqi_edge/ (16 modules) + main.py + models/ + sql/ + tools/
/etc/rtqi-edge/edge.env    # Device secret & runtime env vars (chmod 600)
/etc/rtqi-edge/edge.yaml   # Edge YAML configuration (from edge/config/edge.example.yaml)
/var/lib/rtqi-edge/        # rtqi_edge.db (+ -wal/-shm) & evidence/YYYY/MM/DD/...
/var/log/rtqi-edge/        # Rotating rtqi_edge.log
```

**Systemd Unit (`/etc/systemd/system/rtqi-edge.service`, template in `edge/systemd/rtqi-edge.service`):**
```ini
[Unit]
Description=RTQI Edge Pothole Detection Service (Jetson Nano B01)
After=network-online.target time-sync.target
Wants=network-online.target

[Service]
Type=simple
User=rtqi
Group=rtqi
SupplementaryGroups=dialout i2c spi gpio video
WorkingDirectory=/opt/rtqi/edge
EnvironmentFile=-/etc/rtqi-edge/edge.env
ExecStart=/opt/rtqi/venv/bin/python3 /opt/rtqi/edge/main.py --config /etc/rtqi-edge/edge.yaml
Restart=always
RestartSec=5
KillSignal=SIGTERM
TimeoutStopSec=15
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```
Enable & start: `sudo systemctl daemon-reload && sudo systemctl enable --now rtqi-edge.service`

**Verification Commands:**
```bash
cat /etc/nv_tegra_release
ls -l /dev/i2c-1 /dev/spidev0.0 /dev/ttyTHS1 /dev/video*
sudo i2cdetect -y 1 0x68 0x68
/opt/rtqi/venv/bin/python3 examples/rtqi_hat.py rtc --i2c-bus 1
/opt/rtqi/venv/bin/python3 examples/rtqi_hat.py imu --spi-bus 0 --chip-select 0 --count 5
/opt/rtqi/venv/bin/python3 examples/rtqi_hat.py gnss --port /dev/ttyTHS1 --baud 38400 --count 3 --raw
sudo systemctl status rtqi-edge.service
```

**Troubleshooting (Guide A):**
- `/dev/spidev0.0` missing → Re-run `jetson-io.py` and confirm reboot loaded the custom `.dtb`.
- `ttyTHS1` permission denied or garbled → Ensure `nvgetty.service` is masked/disabled and user is in `dialout`.
- Buck off (`TP7=0 V`) → Input at `J3`/`J4` is below ~`11.38 V` UVLO (e.g., 5 V USB source cannot start `U6`).

---

### Guide B: Central Local Server (Option A Mini-PC / Workstation)

- **Required Hardware:** Dedicated mini-PC or server (`x86_64` or `ARM64`), ≥4 CPU cores, ≥8 GB RAM, ≥256 GB NVMe/SSD (≥1 TB recommended for multi-vehicle evidence retention), Gigabit Ethernet, UPS battery backup. *(Note: Option B co-hosting on Jetson is acceptable only for single-device bench demos.)*
- **OS Version:** Ubuntu Server `22.04 LTS` or `24.04 LTS`.
- **Dependencies:** `git`, `curl`, `python3`, `python3-venv`, `python3-dev`, `build-essential`, `libpq-dev`, `postgresql`, `nginx`, `ufw`, `openssl`.

**Installation Commands:**
```bash
sudo apt-get update && sudo apt-get upgrade -y
sudo apt-get install -y git curl python3 python3-venv python3-dev \
  build-essential libpq-dev postgresql postgresql-contrib nginx ufw openssl
sudo timedatectl set-timezone UTC
```

**Folder Structure (Server):**
```text
/opt/rtqi/server/               # FastAPI app/, alembic/, sql/, openapi.json, .env
/opt/rtqi/dashboard/            # Vanilla HTML5/CSS3/ES6 static frontend
/opt/rtqi/venv/                 # Server Python virtual environment
/opt/rtqi/server/.env           # DB URL, JWT secret, init admin credentials (chmod 600)
/opt/rtqi/server/data/evidence/ # EVIDENCE_STORAGE_ROOT (YYYY/MM/DD/<device_id>/<event_id>/...)
/var/log/rtqi/                  # Server runtime logs
/var/backups/rtqi/              # Encrypted pg_dump/sqlite3 + evidence archives (.tar.gz.enc + .sha256)
```

**Verification Commands:** `timedatectl status`, `free -h`, `df -h /opt/rtqi/server/data`, `systemctl status postgresql nginx`.
**Troubleshooting:** Low disk space → mount dedicated SSD volume at `/opt/rtqi/server/data`; verify `rtqi` OS user owns storage directory.

---

### Guide C: Database Setup (PostgreSQL 15+ Production / SQLite Dev)

- **Required Hardware:** Server NVMe/SSD storage (`≥50 GB` free for DB + indexes).
- **OS / Engine:** PostgreSQL `15+` (Ubuntu 24.04 ships 16; Ubuntu 22.04 ships 14/15 via PGDG) or SQLite `3.35+` (dev/CI).
- **Dependencies:** `postgresql`, `postgresql-client`, `psycopg2-binary` (or `libpq-dev` + `psycopg2`), `alembic`.

**Installation & Initialization Commands (PostgreSQL):**
```bash
sudo -u postgres psql -c "CREATE USER rtqi_user WITH PASSWORD 'CHANGE_ME_STRONG_DB_PASS';"
sudo -u postgres psql -c "CREATE DATABASE rtqi_db OWNER rtqi_user ENCODING 'UTF8';"
sudo -u postgres psql -d rtqi_db -f /opt/rtqi/server/sql/init_postgres.sql

# Run Alembic migrations from server/
cd /opt/rtqi/server
/opt/rtqi/venv/bin/alembic upgrade head
```

**Configuration & Env Vars:**
- Production: `DATABASE_URL=postgresql+psycopg2://rtqi_user:CHANGE_ME_STRONG_DB_PASS@127.0.0.1:5432/rtqi_db`
- Dev/Test: `DATABASE_URL=sqlite:///./rtqi_server.db` (or `sqlite:////opt/rtqi/server/data/rtqi_server.db`)

**Verification Commands:**
```bash
sudo -u postgres psql -d rtqi_db -c "\dt"
# Expect all 11 tables: devices, model_versions, users, pothole_entities, detection_events,
# detection_images, gps_observations, pothole_status_history, device_health_logs,
# system_audit_logs, upload_synchronization_logs (+ alembic_version)
```

**Troubleshooting:** `FATAL: password authentication failed` → verify `/etc/postgresql/*/main/pg_hba.conf` uses `scram-sha-256` or `md5` on `127.0.0.1/32`.

---

### Guide D: FastAPI Backend Service (`server/`)

- **Required Hardware / OS:** Central Server (Python `3.10+`).
- **Dependencies (`server/requirements.txt`):** `fastapi`, `uvicorn[standard]`, `pydantic>=2.0`, `python-multipart`, `sqlalchemy>=2.0`, `alembic`, `pyjwt`, `pillow`, `openpyxl`, `reportlab`, `psycopg2-binary`.

**Installation Commands (`server/scripts/install_server.sh` automates these steps):**
```bash
sudo useradd --system --create-home --shell /usr/sbin/nologin rtqi || true
sudo mkdir -p /opt/rtqi/server/data/evidence /var/log/rtqi
sudo cp -r server dashboard /opt/rtqi/
sudo cp /opt/rtqi/server/.env.example /opt/rtqi/server/.env
sudo chmod 600 /opt/rtqi/server/.env
python3 -m venv /opt/rtqi/venv
/opt/rtqi/venv/bin/pip install --upgrade pip
/opt/rtqi/venv/bin/pip install -r /opt/rtqi/server/requirements.txt
sudo chown -R rtqi:rtqi /opt/rtqi /var/log/rtqi
```

**Environment Variables (`/opt/rtqi/server/.env`, `chmod 600`):**
```ini
DATABASE_URL=postgresql+psycopg2://rtqi_user:CHANGE_ME_STRONG_DB_PASS@127.0.0.1:5432/rtqi_db
JWT_SECRET_KEY=<generate-64-hex-chars-via-openssl-rand-hex-32>
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=480
DEVICE_BOOTSTRAP_TOKEN=<change-this-bootstrap-token>
EVIDENCE_STORAGE_ROOT=/opt/rtqi/server/data/evidence
MAX_EVIDENCE_UPLOAD_BYTES=10485760
ASSOCIATION_RADIUS_M=8.0
HEARTBEAT_OFFLINE_THRESHOLD_SEC=120
RATE_LIMIT_ENABLED=true
ALLOW_VIEWER_ORIGINAL_EVIDENCE=false
INIT_ADMIN_USERNAME=admin
INIT_ADMIN_PASSWORD=<change-before-first-boot>
INIT_ADMIN_EMAIL=admin@rtqi.local
INIT_ADMIN_FULL_NAME=RTQI System Administrator
```

**Seed Admin & Systemd Unit (`/etc/systemd/system/rtqi-server.service`, template in `server/systemd/rtqi-server.service`):**
```bash
set -a && source /opt/rtqi/server/.env && set +a
cd /opt/rtqi/server && /opt/rtqi/venv/bin/python -m app.cli seed-admin
```
```ini
[Unit]
Description=RTQI Pothole Detection Central FastAPI Server
After=network-online.target postgresql.service
Wants=network-online.target

[Service]
Type=simple
User=rtqi
Group=rtqi
WorkingDirectory=/opt/rtqi/server
EnvironmentFile=/opt/rtqi/server/.env
ExecStart=/opt/rtqi/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 2
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ReadWritePaths=/opt/rtqi/server/data /var/log/rtqi

[Install]
WantedBy=multi-user.target
```
Enable & start: `sudo systemctl daemon-reload && sudo systemctl enable --now rtqi-server.service`

**Verification Commands:**
```bash
curl -s http://127.0.0.1:8000/api/v1/system/health
# Expect HTTP 200 nested JSON:
# {"status": "ok", "database": {"status": "ok", ...}, "storage": {"status": "ok", ...}, "devices": {...}, ...}
```

**Troubleshooting:** Service fails on startup → `journalctl -u rtqi-server -n 50`; confirm `EVIDENCE_STORAGE_ROOT` (`/opt/rtqi/server/data/evidence`) is writable by `rtqi` user and `JWT_SECRET_KEY` is non-empty.

---

### Guide E: Web Frontend (`dashboard/`)

- **Required Hardware / OS:** Any host running FastAPI (zero Node/npm toolchain required).
- **Dependencies:** Pure HTML5, CSS3, ES6 Modules served by FastAPI `StaticFiles` at `/` (`server/app/main.py` mounts `../dashboard` directly after `/api/v1/*` routes).
- **Folder Structure:** `dashboard/index.html`, `dashboard/css/styles.css`, `dashboard/js/{api,app,map,pothole_detail,analytics,devices}.js`.
- **Verification:** `curl -I http://127.0.0.1:8000/` returns `200 OK` (`text/html`). Open in browser and verify login screen renders without console errors.
- **Troubleshooting:** If `/` returns `404`, confirm the `dashboard/` directory sits directly adjacent to `server/` (i.e., `/opt/rtqi/dashboard` next to `/opt/rtqi/server`), because `server/app/main.py` resolves `Path(__file__).resolve().parent.parent.parent / "dashboard"`.

---

### Guide F: Dashboard & Map Services (Leaflet, MarkerCluster, Heatmap, Chart.js)

- **Required Dependencies:** Client-side libraries loaded via CDN with offline fallback:
  - Leaflet `1.9.4`, `leaflet.markercluster` `1.5.3`, `leaflet.heat` `0.2.0`, `Chart.js` `4.4.4`.
- **Offline / Air-Gapped LAN Support:**
  - If OpenStreetMap (`tile.openstreetmap.org`) is unreachable from a private municipal LAN, `dashboard/js/map.js` automatically switches to an offline coordinate grid/canvas basemap so markers, clusters, popups, and unlocated pothole lists remain 100% functional.
  - Optionally vendor the 4 JS/CSS files under `dashboard/vendor/` for fully air-gapped networks.
- **Security Note:** Evidence images in popups and detail views are fetched exclusively via `fetch('/api/v1/evidence/{id}/file', {headers: {'Authorization': 'Bearer ' + token}})` → `URL.createObjectURL(blob)` (zero tokens in URLs).
- **Verification:** Log in on the dashboard, verify 10 KPI cards populate, toggle cluster/heatmap layers, click a marker to verify Bearer-blob image loads, and open the **Unlocated Potholes** tab to verify GPS-unavailable entities appear cleanly without polluting map coordinates.

---

### Guide G: Network, Nginx HTTPS Reverse Proxy & Device Communication

- **Required Hardware / OS:** Local LAN / Wi-Fi / 4G LTE router assigning static DHCP/IP to Central Server; Ubuntu Nginx `1.18+`.
- **Firewall (`ufw`):** Allow only `22/tcp` (SSH) and `443/tcp` (HTTPS); block external direct access to `8000/tcp` (Uvicorn) and `5432/tcp` (PostgreSQL).

**TLS Certificate & Nginx Configuration (`/etc/nginx/sites-available/rtqi`):**
```bash
# Generate internal self-signed or internal-CA cert (valid 825 days)
sudo mkdir -p /etc/ssl/rtqi
sudo openssl req -x509 -nodes -days 825 -newkey rsa:2048 \
  -keyout /etc/ssl/rtqi/rtqi.key -out /etc/ssl/rtqi/rtqi.crt \
  -subj "/CN=rtqi-server.local"
```
```nginx
server {
    listen 443 ssl http2;
    server_name rtqi-server.local _;

    ssl_certificate     /etc/ssl/rtqi/rtqi.crt;
    ssl_certificate_key /etc/ssl/rtqi/rtqi.key;
    ssl_protocols       TLSv1.2 TLSv1.3;

    client_max_body_size 12M;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options nosniff always;
    add_header X-Frame-Options SAMEORIGIN always;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```
Enable & firewall:
```bash
sudo ln -sf /etc/nginx/sites-available/rtqi /etc/nginx/sites-enabled/rtqi
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl restart nginx
sudo ufw allow 22/tcp && sudo ufw allow 443/tcp && sudo ufw --force enable
```
Copy `/etc/ssl/rtqi/rtqi.crt` to Jetson `/usr/local/share/ca-certificates/rtqi.crt` and run `sudo update-ca-certificates` so `RTQI_SERVER_VERIFY_TLS=true` validates the internal cert cleanly.

---

## 3. Configuration Backup & Encrypted Restore Procedures

### 3.1 Encrypted Backup (`server/scripts/backup_db.sh`)
`server/scripts/backup_db.sh` backs up PostgreSQL (`pg_dump --format=custom`) or SQLite (`sqlite3 .backup`) plus `EVIDENCE_STORAGE_ROOT` (`/opt/rtqi/server/data/evidence`), encrypts the archive when `BACKUP_PASSPHRASE` is set using `openssl enc -aes-256-cbc -salt -pbkdf2` into `rtqi_backup_<STAMP>.tar.gz.enc`, and writes a `.sha256` checksum sidecar:
```bash
set -a && source /opt/rtqi/server/.env && set +a
export BACKUP_PASSPHRASE="<strong-passphrase-from-vault>"
bash /opt/rtqi/server/scripts/backup_db.sh /var/backups/rtqi
# Outputs:
#   /var/backups/rtqi/rtqi_backup_<STAMP>.tar.gz.enc
#   /var/backups/rtqi/rtqi_backup_<STAMP>.tar.gz.enc.sha256
```

### 3.2 Restore Procedure (`server/scripts/restore_db.sh`)
1. Stop server: `sudo systemctl stop rtqi-server`.
2. Load environment & passphrase and run `restore_db.sh` (verifies `.sha256`, decrypts via `openssl enc -d -aes-256-cbc -pbkdf2`, restores PostgreSQL/SQLite and `EVIDENCE_STORAGE_ROOT`):
   ```bash
   set -a && source /opt/rtqi/server/.env && set +a
   export BACKUP_PASSPHRASE="<strong-passphrase-from-vault>"
   bash /opt/rtqi/server/scripts/restore_db.sh /var/backups/rtqi/rtqi_backup_<STAMP>.tar.gz.enc
   sudo chown -R rtqi:rtqi /opt/rtqi/server/data
   ```
3. Start server & check health: `sudo systemctl start rtqi-server && curl -sk https://127.0.0.1/api/v1/system/health`.

---

## 4. Operational Failure Recovery Playbook

| Failure Event | Immediate System Behavior | Step-by-Step Recovery Action |
|---|---|---|
| **Sudden Vehicle Power Loss** | SQLite `WAL` preserves committed events/images; `DS3231` CR2032 keeps RTC UTC. | On power restore, `systemd` restarts `rtqi-edge.service`; `recover_interrupted_uploads()` resets orphaned `uploading` rows to `retry_scheduled`; queue drains idempotently upon reconnect. |
| **Edge Disk Full (>80% Watermark)** | Edge FIFO pruner deletes oldest `completed` images only; `pending` data is never deleted. | Confirm sync queue is draining (`upload_queue_size` decreasing). If network has been offline for weeks, sync via wired Ethernet at depot so `completed` items can prune safely. |
| **GPS / GNSS Loss (Tunnel / Antenna Fault)** | Edge continues detecting; stores `latitude=NULL, longitude=NULL, location_assignment_method='unavailable'`. | Check `J1` U.FL pigtail, open-sky view, and `3V3_GNSS`. Inspect unlocated potholes in Dashboard **Unlocated Potholes** view for manual geolocation/merge. |
| **Camera Disconnected** | `CameraManager` logs disconnect, sets `camera_status='disconnected'`, retries with backoff. | Inspect USB 3.0 retention clip / CSI ribbon; service auto-recovers stream without reboot. |
| **Central Server / DB Restart** | Edge holds all events/images locally in SQLite WAL and backs off exponentially. | Restart `postgresql` and `rtqi-server`; edge automatically resumes and replays queued events without duplicates (`200 duplicate_ignored`). |

---

## 5. Regular Maintenance Schedule (Section 21)

| Cadence | Subsystem | Maintenance Task | Verification / Target |
|---|---|---|---|
| **Daily (Automated)** | Central Server | Run encrypted `server/scripts/backup_db.sh` (`pg_dump`/`sqlite3` + evidence archive via `openssl enc -aes-256-cbc -salt -pbkdf2`) and prune local backups >30 days; copy off-host. | Encrypted `.tar.gz.enc` + `.sha256` archive created and verified. |
| **Weekly** | Fleet & Dashboard | Review `GET /api/v1/devices` for `offline` units, high SoC temperature (`>75 °C`), elevated `upload_queue_size`, or `gps_status != ok`. | Zero unresolved offline/overheating vehicles. |
| **Weekly** | Data Hygiene | Reviewer triages `unverified` potholes and **Unlocated Potholes** queue; check storage free space (`df -h`). | Server storage `<75%` full; triage backlog bounded. |
| **Monthly** | Security & Integrity | Rotate/audit `System_Audit_Logs`, check OS security updates (`apt upgrade`), test backup **restore drill** on staging DB. | Restore drill passes; zero unauthorized audit events. |
| **Monthly** | Edge Hardware | Inspect vehicle camera lens cleanliness, bracket torque, `J1` antenna cable strain, `J5` jumper state, and CR2032 voltage (`DS3231 OSF == 0`). | Clear lens, tight mounts, `OSF == 0`. |
| **Quarterly** | AI & Calibration | Evaluate precision/recall on recent verified/rejected potholes; retrain/re-export TensorRT `.engine` if road seasons change; verify `JWT_SECRET_KEY`/API key rotation policy. | Updated `Model_Versions` entry & `mAP@50` benchmark logged. |
