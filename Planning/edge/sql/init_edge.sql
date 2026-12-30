-- RTQI Edge SQLite Outbox Schema (Jetson Nano B01 Offline-First Persistence)
-- Matches SPEC.md Section 2.3 exactly.

PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS edge_detection_events (
    event_id TEXT PRIMARY KEY,
    idempotency_key TEXT NOT NULL UNIQUE,
    device_id TEXT NOT NULL,
    camera_id TEXT NOT NULL,
    frame_id INTEGER NOT NULL,
    track_id INTEGER NOT NULL,
    detection_class TEXT NOT NULL DEFAULT 'pothole',
    confidence REAL NOT NULL,
    bbox_x1 REAL NOT NULL,
    bbox_y1 REAL NOT NULL,
    bbox_x2 REAL NOT NULL,
    bbox_y2 REAL NOT NULL,
    frame_width INTEGER NOT NULL,
    frame_height INTEGER NOT NULL,
    captured_at_utc TEXT NOT NULL,
    capture_monotonic_ns INTEGER NOT NULL,
    model_version TEXT NOT NULL,
    detection_status TEXT NOT NULL,
    estimated_visual_severity TEXT NOT NULL DEFAULT 'unknown',
    severity_score REAL,
    severity_basis TEXT NOT NULL DEFAULT 'uncalibrated_visual',
    latitude REAL,
    longitude REAL,
    altitude_m REAL,
    gps_fix_status TEXT NOT NULL DEFAULT 'unavailable',
    hdop REAL,
    satellites_used INTEGER,
    speed_mps REAL,
    heading_deg REAL,
    gps_timestamp_utc TEXT,
    location_accuracy_m REAL,
    location_assignment_method TEXT NOT NULL DEFAULT 'unavailable',
    imu_accel_z_peak_g REAL,
    sync_status TEXT NOT NULL DEFAULT 'pending',
    server_pothole_id TEXT,
    retry_count INTEGER NOT NULL DEFAULT 0,
    next_retry_at_utc TEXT,
    last_error TEXT,
    created_at_utc TEXT NOT NULL,
    synced_at_utc TEXT
);

CREATE TABLE IF NOT EXISTS edge_evidence_files (
    evidence_id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL REFERENCES edge_detection_events(event_id),
    variant TEXT NOT NULL,
    file_path TEXT NOT NULL,
    file_name TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    sha256_checksum TEXT NOT NULL,
    width_px INTEGER NOT NULL,
    height_px INTEGER NOT NULL,
    metadata_json TEXT NOT NULL,
    upload_status TEXT NOT NULL DEFAULT 'pending',
    retry_count INTEGER NOT NULL DEFAULT 0,
    next_retry_at_utc TEXT,
    last_error TEXT,
    created_at_utc TEXT NOT NULL,
    uploaded_at_utc TEXT
);

CREATE TABLE IF NOT EXISTS edge_gps_observations (
    observation_id TEXT PRIMARY KEY,
    device_id TEXT NOT NULL,
    observed_at_utc TEXT NOT NULL,
    monotonic_ns INTEGER NOT NULL,
    latitude REAL,
    longitude REAL,
    altitude_m REAL,
    fix_status TEXT NOT NULL,
    satellites_used INTEGER,
    hdop REAL,
    speed_mps REAL,
    heading_deg REAL,
    source TEXT NOT NULL,
    synced INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS edge_sync_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    attempt_no INTEGER NOT NULL,
    status TEXT NOT NULL,
    http_status INTEGER,
    message TEXT,
    attempted_at_utc TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_edge_events_sync_status
    ON edge_detection_events (sync_status, next_retry_at_utc, created_at_utc);

CREATE INDEX IF NOT EXISTS idx_edge_evidence_event_id
    ON edge_evidence_files (event_id);

CREATE INDEX IF NOT EXISTS idx_edge_evidence_upload_status
    ON edge_evidence_files (upload_status, next_retry_at_utc, created_at_utc);

CREATE INDEX IF NOT EXISTS idx_edge_gps_synced_observed
    ON edge_gps_observations (synced, observed_at_utc);

CREATE INDEX IF NOT EXISTS idx_edge_sync_logs_entity
    ON edge_sync_logs (entity_type, entity_id, attempted_at_utc);
