-- RTQI Central Server Sample Operational & Analytics Queries

-- 1. Active vs Offline Devices with Latest Telemetry Snapshot
SELECT
    d.device_id,
    d.name,
    d.status,
    d.last_heartbeat_at,
    h.temperature_c,
    h.inference_fps,
    h.upload_queue_size,
    h.gps_fix_status
FROM devices d
LEFT JOIN LATERAL (
    SELECT *
    FROM device_health_logs l
    WHERE l.device_id = d.device_id
    ORDER BY l.recorded_at DESC
    LIMIT 1
) h ON TRUE
ORDER BY d.device_id;

-- 2. Total Pending Uploads Across Fleet (Latest Health Row per Device)
SELECT COALESCE(SUM(latest.upload_queue_size), 0) AS pending_uploads
FROM (
    SELECT DISTINCT ON (device_id) device_id, upload_queue_size
    FROM device_health_logs
    ORDER BY device_id, recorded_at DESC
) AS latest;

-- 3. Active Unresolved Potholes Within Map Bounding Box
SELECT
    p.id,
    p.pothole_code,
    p.latitude,
    p.longitude,
    p.status,
    p.verification_status,
    CASE
        WHEN p.verified_physical_severity <> 'unknown' THEN p.verified_physical_severity
        ELSE p.estimated_visual_severity
    END AS effective_severity,
    p.max_confidence,
    p.observation_count,
    p.primary_evidence_id
FROM pothole_entities p
WHERE p.merged_into_id IS NULL
  AND p.status <> 'resolved'
  AND p.latitude BETWEEN 13.5000 AND 13.6000
  AND p.longitude BETWEEN 79.9500 AND 80.1000
ORDER BY p.last_observed_at DESC;

-- 4. Unlocated Potholes (GPS Unavailable at Capture Time)
SELECT
    p.pothole_code,
    p.primary_device_id,
    p.max_confidence,
    p.observation_count,
    p.first_observed_at
FROM pothole_entities p
WHERE p.merged_into_id IS NULL
  AND (p.latitude IS NULL OR p.longitude IS NULL)
ORDER BY p.first_observed_at DESC;

-- 5. Daily Detection Trend & Unique Pothole Counts
SELECT
    DATE_TRUNC('day', captured_at) AS day_utc,
    COUNT(*) AS detection_events,
    COUNT(DISTINCT pothole_id) AS unique_potholes
FROM detection_events
GROUP BY 1
ORDER BY 1 DESC;

-- 6. Evidence Integrity & Linked Pothole Export Query
SELECT
    p.pothole_code,
    p.latitude,
    p.longitude,
    e.id AS event_id,
    i.id AS evidence_id,
    i.variant,
    i.storage_path,
    i.sha256_checksum
FROM pothole_entities p
JOIN detection_events e ON e.pothole_id = p.id
JOIN detection_images i ON i.event_id = e.id
WHERE p.merged_into_id IS NULL
ORDER BY p.last_observed_at DESC, i.uploaded_at ASC;
