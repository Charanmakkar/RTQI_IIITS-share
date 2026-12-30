-- RTQI Pothole Detection, Geo-Tagging & Monitoring System
-- Central Server PostgreSQL 15+ Initialization Script (All 11 Entities)

BEGIN;

CREATE TABLE IF NOT EXISTS devices (
    id VARCHAR(36) PRIMARY KEY,
    device_id VARCHAR(64) NOT NULL UNIQUE,
    name VARCHAR(128) NOT NULL,
    hardware_model VARCHAR(128) NOT NULL DEFAULT 'Jetson Nano 4GB B01 + RTQI HAT Rev2_Prod',
    vehicle_id VARCHAR(64),
    api_key_hash VARCHAR(128) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'unregistered',
    software_version VARCHAR(64),
    active_model_version VARCHAR(64),
    camera_id VARCHAR(64),
    last_heartbeat_at TIMESTAMPTZ,
    last_sync_at TIMESTAMPTZ,
    config_json TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS model_versions (
    id VARCHAR(36) PRIMARY KEY,
    version_tag VARCHAR(64) NOT NULL UNIQUE,
    architecture VARCHAR(64) NOT NULL,
    framework VARCHAR(64) NOT NULL,
    input_width INTEGER NOT NULL DEFAULT 640,
    input_height INTEGER NOT NULL DEFAULT 640,
    precision_score DOUBLE PRECISION,
    recall_score DOUBLE PRECISION,
    f1_score DOUBLE PRECISION,
    map50 DOUBLE PRECISION,
    map50_95 DOUBLE PRECISION,
    artifact_checksum VARCHAR(64),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(36) PRIMARY KEY,
    username VARCHAR(64) NOT NULL UNIQUE,
    email VARCHAR(128) NOT NULL UNIQUE,
    full_name VARCHAR(128) NOT NULL,
    password_hash VARCHAR(256) NOT NULL,
    role VARCHAR(32) NOT NULL DEFAULT 'viewer',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS pothole_entities (
    id VARCHAR(36) PRIMARY KEY,
    pothole_code VARCHAR(32) NOT NULL UNIQUE,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    location_accuracy_m DOUBLE PRECISION,
    road_segment VARCHAR(128),
    area_zone VARCHAR(128),
    status VARCHAR(32) NOT NULL DEFAULT 'new',
    verification_status VARCHAR(32) NOT NULL DEFAULT 'unverified',
    estimated_visual_severity VARCHAR(32) NOT NULL DEFAULT 'unknown',
    verified_physical_severity VARCHAR(32) NOT NULL DEFAULT 'unknown',
    severity_basis VARCHAR(32) NOT NULL DEFAULT 'uncalibrated_visual',
    max_confidence DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    observation_count INTEGER NOT NULL DEFAULT 1,
    primary_device_id VARCHAR(64) NOT NULL REFERENCES devices(device_id),
    primary_evidence_id VARCHAR(36), -- Application-managed ref to detection_images.id (no circular FK)
    first_observed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_observed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    remarks TEXT,
    maintenance_notes TEXT,
    merged_into_id VARCHAR(36) REFERENCES pothole_entities(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_pothole_entities_lat_lon ON pothole_entities (latitude, longitude);
CREATE INDEX IF NOT EXISTS ix_pothole_entities_status ON pothole_entities (status);
CREATE INDEX IF NOT EXISTS ix_pothole_entities_verification_status ON pothole_entities (verification_status);
CREATE INDEX IF NOT EXISTS ix_pothole_entities_first_observed_at ON pothole_entities (first_observed_at);
CREATE INDEX IF NOT EXISTS ix_pothole_entities_last_observed_at ON pothole_entities (last_observed_at);
CREATE INDEX IF NOT EXISTS ix_pothole_entities_area_zone ON pothole_entities (area_zone);

CREATE TABLE IF NOT EXISTS detection_events (
    id VARCHAR(36) PRIMARY KEY,
    idempotency_key VARCHAR(64) NOT NULL UNIQUE,
    pothole_id VARCHAR(36) REFERENCES pothole_entities(id),
    device_id VARCHAR(64) NOT NULL REFERENCES devices(device_id),
    model_version_id VARCHAR(36) REFERENCES model_versions(id),
    model_version_tag VARCHAR(64) NOT NULL,
    camera_id VARCHAR(64) NOT NULL,
    frame_id INTEGER NOT NULL,
    track_id INTEGER NOT NULL,
    detection_class VARCHAR(32) NOT NULL DEFAULT 'pothole',
    confidence DOUBLE PRECISION NOT NULL,
    bbox_x1 DOUBLE PRECISION NOT NULL,
    bbox_y1 DOUBLE PRECISION NOT NULL,
    bbox_x2 DOUBLE PRECISION NOT NULL,
    bbox_y2 DOUBLE PRECISION NOT NULL,
    frame_width INTEGER NOT NULL,
    frame_height INTEGER NOT NULL,
    captured_at TIMESTAMPTZ NOT NULL,
    detection_status VARCHAR(32) NOT NULL DEFAULT 'confirmed',
    estimated_visual_severity VARCHAR(32) NOT NULL DEFAULT 'unknown',
    severity_score DOUBLE PRECISION,
    severity_basis VARCHAR(32) NOT NULL DEFAULT 'uncalibrated_visual',
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    altitude_m DOUBLE PRECISION,
    gps_fix_status VARCHAR(32) NOT NULL DEFAULT 'unavailable',
    hdop DOUBLE PRECISION,
    satellites_used INTEGER,
    speed_mps DOUBLE PRECISION,
    heading_deg DOUBLE PRECISION,
    gps_timestamp TIMESTAMPTZ,
    location_accuracy_m DOUBLE PRECISION,
    location_assignment_method VARCHAR(32) NOT NULL DEFAULT 'unavailable',
    imu_accel_z_peak_g DOUBLE PRECISION,
    received_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_detection_events_pothole_id ON detection_events (pothole_id);
CREATE INDEX IF NOT EXISTS ix_detection_events_device_id ON detection_events (device_id);
CREATE INDEX IF NOT EXISTS ix_detection_events_captured_at ON detection_events (captured_at);
CREATE INDEX IF NOT EXISTS ix_detection_events_lat_lon ON detection_events (latitude, longitude);

CREATE TABLE IF NOT EXISTS detection_images (
    id VARCHAR(36) PRIMARY KEY,
    event_id VARCHAR(36) NOT NULL REFERENCES detection_events(id),
    pothole_id VARCHAR(36) REFERENCES pothole_entities(id),
    variant VARCHAR(32) NOT NULL,
    storage_path VARCHAR(512) NOT NULL,
    file_name VARCHAR(256) NOT NULL,
    mime_type VARCHAR(64) NOT NULL DEFAULT 'image/jpeg',
    file_size_bytes INTEGER NOT NULL,
    sha256_checksum VARCHAR(64) NOT NULL,
    width_px INTEGER NOT NULL,
    height_px INTEGER NOT NULL,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    is_immutable BOOLEAN NOT NULL DEFAULT TRUE,
    uploaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_detection_images_event_variant UNIQUE (event_id, variant)
);

CREATE TABLE IF NOT EXISTS gps_observations (
    id VARCHAR(36) PRIMARY KEY,
    idempotency_key VARCHAR(64) NOT NULL UNIQUE,
    device_id VARCHAR(64) NOT NULL REFERENCES devices(device_id),
    observed_at TIMESTAMPTZ NOT NULL,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    altitude_m DOUBLE PRECISION,
    fix_status VARCHAR(32) NOT NULL,
    satellites_used INTEGER,
    hdop DOUBLE PRECISION,
    speed_mps DOUBLE PRECISION,
    heading_deg DOUBLE PRECISION,
    source VARCHAR(32) NOT NULL DEFAULT 'gnss_uart',
    received_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_gps_observations_device_observed_at ON gps_observations (device_id, observed_at);

CREATE TABLE IF NOT EXISTS pothole_status_history (
    id VARCHAR(36) PRIMARY KEY,
    pothole_id VARCHAR(36) NOT NULL REFERENCES pothole_entities(id),
    changed_by_user_id VARCHAR(36) REFERENCES users(id),
    previous_status VARCHAR(32),
    new_status VARCHAR(32) NOT NULL,
    previous_verification VARCHAR(32),
    new_verification VARCHAR(32) NOT NULL,
    previous_severity VARCHAR(32),
    new_severity VARCHAR(32),
    remarks TEXT,
    maintenance_notes TEXT,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS device_health_logs (
    id VARCHAR(36) PRIMARY KEY,
    device_id VARCHAR(64) NOT NULL REFERENCES devices(device_id),
    recorded_at TIMESTAMPTZ NOT NULL,
    cpu_usage_pct DOUBLE PRECISION,
    gpu_usage_pct DOUBLE PRECISION,
    ram_usage_pct DOUBLE PRECISION,
    temperature_c DOUBLE PRECISION,
    storage_free_mb DOUBLE PRECISION,
    storage_total_mb DOUBLE PRECISION,
    camera_status VARCHAR(32) NOT NULL,
    gps_status VARCHAR(32) NOT NULL,
    gps_fix_status VARCHAR(32),
    gps_satellites INTEGER,
    gps_hdop DOUBLE PRECISION,
    inference_fps DOUBLE PRECISION,
    inference_latency_ms DOUBLE PRECISION,
    detection_count_total INTEGER NOT NULL DEFAULT 0,
    upload_queue_size INTEGER NOT NULL DEFAULT 0,
    software_version VARCHAR(64),
    model_version VARCHAR(64),
    last_sync_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS ix_device_health_logs_device_recorded_at ON device_health_logs (device_id, recorded_at);

CREATE TABLE IF NOT EXISTS system_audit_logs (
    id VARCHAR(36) PRIMARY KEY,
    actor_type VARCHAR(32) NOT NULL,
    actor_id VARCHAR(64) NOT NULL,
    action VARCHAR(64) NOT NULL,
    resource_type VARCHAR(64) NOT NULL,
    resource_id VARCHAR(64) NOT NULL,
    details_json TEXT NOT NULL DEFAULT '{}',
    ip_address VARCHAR(64),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_system_audit_logs_resource ON system_audit_logs (resource_type, resource_id);
CREATE INDEX IF NOT EXISTS ix_system_audit_logs_created_at ON system_audit_logs (created_at);

CREATE TABLE IF NOT EXISTS upload_synchronization_logs (
    id VARCHAR(36) PRIMARY KEY,
    device_id VARCHAR(64) NOT NULL REFERENCES devices(device_id),
    event_id VARCHAR(36),
    evidence_id VARCHAR(36),
    idempotency_key VARCHAR(64) NOT NULL,
    operation VARCHAR(32) NOT NULL,
    sync_status VARCHAR(32) NOT NULL,
    http_status INTEGER NOT NULL,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMIT;
