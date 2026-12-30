-- RTQI Central Server Idempotent Demo Seed Script (PostgreSQL / SQLite compatible)
-- Note: For production admin accounts, always use `python -m app.cli seed-admin` or startup bootstrap.

INSERT INTO model_versions (
    id, version_tag, architecture, framework, input_width, input_height,
    precision_score, recall_score, f1_score, map50, map50_95, is_active, notes, created_at
)
VALUES (
    '00000000-0000-4000-8000-000000000101',
    'yolov8n-pothole-v1.0.0',
    'YOLOv8n',
    'onnxruntime',
    640,
    640,
    0.86,
    0.82,
    0.84,
    0.85,
    0.58,
    TRUE,
    'Baseline demo pothole detection model manifest',
    CURRENT_TIMESTAMP
)
ON CONFLICT (version_tag) DO NOTHING;

INSERT INTO devices (
    id, device_id, name, hardware_model, vehicle_id, api_key_hash, status,
    software_version, active_model_version, camera_id, created_at, updated_at
)
VALUES (
    '00000000-0000-4000-8000-000000000201',
    'jetson-nano-b01-001',
    'Inspection Van 01 - Jetson Nano',
    'Jetson Nano 4GB B01 + RTQI HAT Rev2_Prod',
    'VAN-01',
    'pbkdf2_sha256$60000$00000000000000000000000000000000$0000000000000000000000000000000000000000000000000000000000000000',
    'offline',
    '1.0.0',
    'yolov8n-pothole-v1.0.0',
    'cam-front-01',
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
)
ON CONFLICT (device_id) DO NOTHING;
