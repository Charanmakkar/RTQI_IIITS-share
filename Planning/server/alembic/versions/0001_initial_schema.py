"""Initial RTQI schema with all 11 central server tables.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-19 00:00:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "devices",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("device_id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("hardware_model", sa.String(length=128), nullable=False),
        sa.Column("vehicle_id", sa.String(length=64), nullable=True),
        sa.Column("api_key_hash", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("software_version", sa.String(length=64), nullable=True),
        sa.Column("active_model_version", sa.String(length=64), nullable=True),
        sa.Column("camera_id", sa.String(length=64), nullable=True),
        sa.Column("last_heartbeat_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_sync_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("config_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("device_id"),
    )

    op.create_table(
        "model_versions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("version_tag", sa.String(length=64), nullable=False),
        sa.Column("architecture", sa.String(length=64), nullable=False),
        sa.Column("framework", sa.String(length=64), nullable=False),
        sa.Column("input_width", sa.Integer(), nullable=False),
        sa.Column("input_height", sa.Integer(), nullable=False),
        sa.Column("precision_score", sa.Float(), nullable=True),
        sa.Column("recall_score", sa.Float(), nullable=True),
        sa.Column("f1_score", sa.Float(), nullable=True),
        sa.Column("map50", sa.Float(), nullable=True),
        sa.Column("map50_95", sa.Float(), nullable=True),
        sa.Column("artifact_checksum", sa.String(length=64), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("version_tag"),
    )

    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("email", sa.String(length=128), nullable=False),
        sa.Column("full_name", sa.String(length=128), nullable=False),
        sa.Column("password_hash", sa.String(length=256), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
        sa.UniqueConstraint("username"),
    )

    op.create_table(
        "pothole_entities",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("pothole_code", sa.String(length=32), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("location_accuracy_m", sa.Float(), nullable=True),
        sa.Column("road_segment", sa.String(length=128), nullable=True),
        sa.Column("area_zone", sa.String(length=128), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("estimated_visual_severity", sa.String(length=32), nullable=False),
        sa.Column("verified_physical_severity", sa.String(length=32), nullable=False),
        sa.Column("severity_basis", sa.String(length=32), nullable=False),
        sa.Column("max_confidence", sa.Float(), nullable=False),
        sa.Column("observation_count", sa.Integer(), nullable=False),
        sa.Column("primary_device_id", sa.String(length=64), nullable=False),
        sa.Column("primary_evidence_id", sa.String(length=36), nullable=True),
        sa.Column("first_observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("remarks", sa.Text(), nullable=True),
        sa.Column("maintenance_notes", sa.Text(), nullable=True),
        sa.Column("merged_into_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["merged_into_id"], ["pothole_entities.id"]),
        sa.ForeignKeyConstraint(["primary_device_id"], ["devices.device_id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("pothole_code"),
    )
    op.create_index("ix_pothole_entities_area_zone", "pothole_entities", ["area_zone"])
    op.create_index(
        "ix_pothole_entities_first_observed_at", "pothole_entities", ["first_observed_at"]
    )
    op.create_index(
        "ix_pothole_entities_last_observed_at", "pothole_entities", ["last_observed_at"]
    )
    op.create_index(
        "ix_pothole_entities_lat_lon", "pothole_entities", ["latitude", "longitude"]
    )
    op.create_index("ix_pothole_entities_status", "pothole_entities", ["status"])
    op.create_index(
        "ix_pothole_entities_verification_status",
        "pothole_entities",
        ["verification_status"],
    )

    op.create_table(
        "detection_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False),
        sa.Column("pothole_id", sa.String(length=36), nullable=True),
        sa.Column("device_id", sa.String(length=64), nullable=False),
        sa.Column("model_version_id", sa.String(length=36), nullable=True),
        sa.Column("model_version_tag", sa.String(length=64), nullable=False),
        sa.Column("camera_id", sa.String(length=64), nullable=False),
        sa.Column("frame_id", sa.Integer(), nullable=False),
        sa.Column("track_id", sa.Integer(), nullable=False),
        sa.Column("detection_class", sa.String(length=32), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("bbox_x1", sa.Float(), nullable=False),
        sa.Column("bbox_y1", sa.Float(), nullable=False),
        sa.Column("bbox_x2", sa.Float(), nullable=False),
        sa.Column("bbox_y2", sa.Float(), nullable=False),
        sa.Column("frame_width", sa.Integer(), nullable=False),
        sa.Column("frame_height", sa.Integer(), nullable=False),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("detection_status", sa.String(length=32), nullable=False),
        sa.Column("estimated_visual_severity", sa.String(length=32), nullable=False),
        sa.Column("severity_score", sa.Float(), nullable=True),
        sa.Column("severity_basis", sa.String(length=32), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("altitude_m", sa.Float(), nullable=True),
        sa.Column("gps_fix_status", sa.String(length=32), nullable=False),
        sa.Column("hdop", sa.Float(), nullable=True),
        sa.Column("satellites_used", sa.Integer(), nullable=True),
        sa.Column("speed_mps", sa.Float(), nullable=True),
        sa.Column("heading_deg", sa.Float(), nullable=True),
        sa.Column("gps_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("location_accuracy_m", sa.Float(), nullable=True),
        sa.Column("location_assignment_method", sa.String(length=32), nullable=False),
        sa.Column("imu_accel_z_peak_g", sa.Float(), nullable=True),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.device_id"]),
        sa.ForeignKeyConstraint(["model_version_id"], ["model_versions.id"]),
        sa.ForeignKeyConstraint(["pothole_id"], ["pothole_entities.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key"),
    )
    op.create_index("ix_detection_events_captured_at", "detection_events", ["captured_at"])
    op.create_index("ix_detection_events_device_id", "detection_events", ["device_id"])
    op.create_index(
        "ix_detection_events_lat_lon", "detection_events", ["latitude", "longitude"]
    )
    op.create_index("ix_detection_events_pothole_id", "detection_events", ["pothole_id"])

    op.create_table(
        "detection_images",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("event_id", sa.String(length=36), nullable=False),
        sa.Column("pothole_id", sa.String(length=36), nullable=True),
        sa.Column("variant", sa.String(length=32), nullable=False),
        sa.Column("storage_path", sa.String(length=512), nullable=False),
        sa.Column("file_name", sa.String(length=256), nullable=False),
        sa.Column("mime_type", sa.String(length=64), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256_checksum", sa.String(length=64), nullable=False),
        sa.Column("width_px", sa.Integer(), nullable=False),
        sa.Column("height_px", sa.Integer(), nullable=False),
        sa.Column("metadata_json", sa.Text(), nullable=False),
        sa.Column("is_immutable", sa.Boolean(), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["detection_events.id"]),
        sa.ForeignKeyConstraint(["pothole_id"], ["pothole_entities.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_id", "variant", name="uq_detection_images_event_variant"),
    )

    op.create_table(
        "gps_observations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False),
        sa.Column("device_id", sa.String(length=64), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("altitude_m", sa.Float(), nullable=True),
        sa.Column("fix_status", sa.String(length=32), nullable=False),
        sa.Column("satellites_used", sa.Integer(), nullable=True),
        sa.Column("hdop", sa.Float(), nullable=True),
        sa.Column("speed_mps", sa.Float(), nullable=True),
        sa.Column("heading_deg", sa.Float(), nullable=True),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.device_id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key"),
    )
    op.create_index(
        "ix_gps_observations_device_observed_at",
        "gps_observations",
        ["device_id", "observed_at"],
    )

    op.create_table(
        "pothole_status_history",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("pothole_id", sa.String(length=36), nullable=False),
        sa.Column("changed_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("previous_status", sa.String(length=32), nullable=True),
        sa.Column("new_status", sa.String(length=32), nullable=False),
        sa.Column("previous_verification", sa.String(length=32), nullable=True),
        sa.Column("new_verification", sa.String(length=32), nullable=False),
        sa.Column("previous_severity", sa.String(length=32), nullable=True),
        sa.Column("new_severity", sa.String(length=32), nullable=True),
        sa.Column("remarks", sa.Text(), nullable=True),
        sa.Column("maintenance_notes", sa.Text(), nullable=True),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["changed_by_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["pothole_id"], ["pothole_entities.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "device_health_logs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("device_id", sa.String(length=64), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("cpu_usage_pct", sa.Float(), nullable=True),
        sa.Column("gpu_usage_pct", sa.Float(), nullable=True),
        sa.Column("ram_usage_pct", sa.Float(), nullable=True),
        sa.Column("temperature_c", sa.Float(), nullable=True),
        sa.Column("storage_free_mb", sa.Float(), nullable=True),
        sa.Column("storage_total_mb", sa.Float(), nullable=True),
        sa.Column("camera_status", sa.String(length=32), nullable=False),
        sa.Column("gps_status", sa.String(length=32), nullable=False),
        sa.Column("gps_fix_status", sa.String(length=32), nullable=True),
        sa.Column("gps_satellites", sa.Integer(), nullable=True),
        sa.Column("gps_hdop", sa.Float(), nullable=True),
        sa.Column("inference_fps", sa.Float(), nullable=True),
        sa.Column("inference_latency_ms", sa.Float(), nullable=True),
        sa.Column("detection_count_total", sa.Integer(), nullable=False),
        sa.Column("upload_queue_size", sa.Integer(), nullable=False),
        sa.Column("software_version", sa.String(length=64), nullable=True),
        sa.Column("model_version", sa.String(length=64), nullable=True),
        sa.Column("last_sync_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["device_id"], ["devices.device_id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_device_health_logs_device_recorded_at",
        "device_health_logs",
        ["device_id", "recorded_at"],
    )

    op.create_table(
        "system_audit_logs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("actor_type", sa.String(length=32), nullable=False),
        sa.Column("actor_id", sa.String(length=64), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("resource_type", sa.String(length=64), nullable=False),
        sa.Column("resource_id", sa.String(length=64), nullable=False),
        sa.Column("details_json", sa.Text(), nullable=False),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_system_audit_logs_created_at", "system_audit_logs", ["created_at"])
    op.create_index(
        "ix_system_audit_logs_resource",
        "system_audit_logs",
        ["resource_type", "resource_id"],
    )

    op.create_table(
        "upload_synchronization_logs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("device_id", sa.String(length=64), nullable=False),
        sa.Column("event_id", sa.String(length=36), nullable=True),
        sa.Column("evidence_id", sa.String(length=36), nullable=True),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False),
        sa.Column("operation", sa.String(length=32), nullable=False),
        sa.Column("sync_status", sa.String(length=32), nullable=False),
        sa.Column("http_status", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.device_id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("upload_synchronization_logs")
    op.drop_index("ix_system_audit_logs_resource", table_name="system_audit_logs")
    op.drop_index("ix_system_audit_logs_created_at", table_name="system_audit_logs")
    op.drop_table("system_audit_logs")
    op.drop_index("ix_device_health_logs_device_recorded_at", table_name="device_health_logs")
    op.drop_table("device_health_logs")
    op.drop_table("pothole_status_history")
    op.drop_index("ix_gps_observations_device_observed_at", table_name="gps_observations")
    op.drop_table("gps_observations")
    op.drop_table("detection_images")
    op.drop_index("ix_detection_events_pothole_id", table_name="detection_events")
    op.drop_index("ix_detection_events_lat_lon", table_name="detection_events")
    op.drop_index("ix_detection_events_device_id", table_name="detection_events")
    op.drop_index("ix_detection_events_captured_at", table_name="detection_events")
    op.drop_table("detection_events")
    op.drop_index("ix_pothole_entities_verification_status", table_name="pothole_entities")
    op.drop_index("ix_pothole_entities_status", table_name="pothole_entities")
    op.drop_index("ix_pothole_entities_lat_lon", table_name="pothole_entities")
    op.drop_index("ix_pothole_entities_last_observed_at", table_name="pothole_entities")
    op.drop_index("ix_pothole_entities_first_observed_at", table_name="pothole_entities")
    op.drop_index("ix_pothole_entities_area_zone", table_name="pothole_entities")
    op.drop_table("pothole_entities")
    op.drop_table("users")
    op.drop_table("model_versions")
    op.drop_table("devices")
