"""SQLAlchemy 2.0 ORM models for all 11 RTQI Central Server database tables."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    device_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    hardware_model: Mapped[str] = mapped_column(
        String(128), nullable=False, default="Jetson Nano 4GB B01 + RTQI HAT Rev2_Prod"
    )
    vehicle_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    api_key_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="unregistered")
    software_version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    active_model_version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    camera_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    last_heartbeat_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_sync_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    config_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    events: Mapped[list["DetectionEvent"]] = relationship(back_populates="device")
    health_logs: Mapped[list["DeviceHealthLog"]] = relationship(back_populates="device")
    gps_observations: Mapped[list["GPSObservation"]] = relationship(back_populates="device")


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    version_tag: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    architecture: Mapped[str] = mapped_column(String(64), nullable=False)
    framework: Mapped[str] = mapped_column(String(64), nullable=False)
    input_width: Mapped[int] = mapped_column(Integer, nullable=False, default=640)
    input_height: Mapped[int] = mapped_column(Integer, nullable=False, default=640)
    precision_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    recall_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    f1_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    map50: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    map50_95: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    artifact_checksum: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    events: Mapped[list["DetectionEvent"]] = relationship(back_populates="model_version")


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(128), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="viewer")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )


class PotholeEntity(Base):
    __tablename__ = "pothole_entities"
    __table_args__ = (
        Index("ix_pothole_entities_lat_lon", "latitude", "longitude"),
        Index("ix_pothole_entities_status", "status"),
        Index("ix_pothole_entities_verification_status", "verification_status"),
        Index("ix_pothole_entities_first_observed_at", "first_observed_at"),
        Index("ix_pothole_entities_last_observed_at", "last_observed_at"),
        Index("ix_pothole_entities_area_zone", "area_zone"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    pothole_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    location_accuracy_m: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    road_segment: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    area_zone: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="new")
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unverified"
    )
    estimated_visual_severity: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unknown"
    )
    verified_physical_severity: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unknown"
    )
    severity_basis: Mapped[str] = mapped_column(
        String(32), nullable=False, default="uncalibrated_visual"
    )
    max_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    observation_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    primary_device_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("devices.device_id"), nullable=False
    )
    # Application-managed reference to detection_images.id (NO DB-level circular FK)
    primary_evidence_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    first_observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    last_observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    remarks: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    maintenance_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    merged_into_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("pothole_entities.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    events: Mapped[list["DetectionEvent"]] = relationship(
        back_populates="pothole", foreign_keys="DetectionEvent.pothole_id"
    )
    images: Mapped[list["DetectionImage"]] = relationship(
        back_populates="pothole", foreign_keys="DetectionImage.pothole_id"
    )
    status_history: Mapped[list["PotholeStatusHistory"]] = relationship(
        back_populates="pothole", order_by="PotholeStatusHistory.changed_at.desc()"
    )


class DetectionEvent(Base):
    __tablename__ = "detection_events"
    __table_args__ = (
        Index("ix_detection_events_pothole_id", "pothole_id"),
        Index("ix_detection_events_device_id", "device_id"),
        Index("ix_detection_events_captured_at", "captured_at"),
        Index("ix_detection_events_lat_lon", "latitude", "longitude"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    idempotency_key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    pothole_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("pothole_entities.id"), nullable=True
    )
    device_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("devices.device_id"), nullable=False
    )
    model_version_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("model_versions.id"), nullable=True
    )
    model_version_tag: Mapped[str] = mapped_column(String(64), nullable=False)
    camera_id: Mapped[str] = mapped_column(String(64), nullable=False)
    frame_id: Mapped[int] = mapped_column(Integer, nullable=False)
    track_id: Mapped[int] = mapped_column(Integer, nullable=False)
    detection_class: Mapped[str] = mapped_column(String(32), nullable=False, default="pothole")
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_x1: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_y1: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_x2: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_y2: Mapped[float] = mapped_column(Float, nullable=False)
    frame_width: Mapped[int] = mapped_column(Integer, nullable=False)
    frame_height: Mapped[int] = mapped_column(Integer, nullable=False)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    detection_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="confirmed"
    )
    estimated_visual_severity: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unknown"
    )
    severity_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    severity_basis: Mapped[str] = mapped_column(
        String(32), nullable=False, default="uncalibrated_visual"
    )
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    altitude_m: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    gps_fix_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unavailable"
    )
    hdop: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    satellites_used: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    speed_mps: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    heading_deg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    gps_timestamp: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    location_accuracy_m: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    location_assignment_method: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unavailable"
    )
    imu_accel_z_peak_g: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    pothole: Mapped[Optional["PotholeEntity"]] = relationship(
        back_populates="events", foreign_keys=[pothole_id]
    )
    device: Mapped["Device"] = relationship(back_populates="events")
    model_version: Mapped[Optional["ModelVersion"]] = relationship(back_populates="events")
    images: Mapped[list["DetectionImage"]] = relationship(back_populates="event")


class DetectionImage(Base):
    __tablename__ = "detection_images"
    __table_args__ = (
        UniqueConstraint("event_id", "variant", name="uq_detection_images_event_variant"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    event_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("detection_events.id"), nullable=False
    )
    pothole_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("pothole_entities.id"), nullable=True
    )
    variant: Mapped[str] = mapped_column(String(32), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    file_name: Mapped[str] = mapped_column(String(256), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(64), nullable=False, default="image/jpeg")
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    width_px: Mapped[int] = mapped_column(Integer, nullable=False)
    height_px: Mapped[int] = mapped_column(Integer, nullable=False)
    metadata_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    is_immutable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    event: Mapped["DetectionEvent"] = relationship(back_populates="images")
    pothole: Mapped[Optional["PotholeEntity"]] = relationship(
        back_populates="images", foreign_keys=[pothole_id]
    )


class GPSObservation(Base):
    __tablename__ = "gps_observations"
    __table_args__ = (
        Index("ix_gps_observations_device_observed_at", "device_id", "observed_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    idempotency_key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    device_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("devices.device_id"), nullable=False
    )
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    altitude_m: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    fix_status: Mapped[str] = mapped_column(String(32), nullable=False)
    satellites_used: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    hdop: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    speed_mps: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    heading_deg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="gnss_uart")
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    device: Mapped["Device"] = relationship(back_populates="gps_observations")


class PotholeStatusHistory(Base):
    __tablename__ = "pothole_status_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    pothole_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("pothole_entities.id"), nullable=False
    )
    changed_by_user_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=True
    )
    previous_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    previous_verification: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    new_verification: Mapped[str] = mapped_column(String(32), nullable=False)
    previous_severity: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    new_severity: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    remarks: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    maintenance_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    pothole: Mapped["PotholeEntity"] = relationship(back_populates="status_history")


class DeviceHealthLog(Base):
    __tablename__ = "device_health_logs"
    __table_args__ = (
        Index("ix_device_health_logs_device_recorded_at", "device_id", "recorded_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    device_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("devices.device_id"), nullable=False
    )
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    cpu_usage_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    gpu_usage_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    ram_usage_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    temperature_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    storage_free_mb: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    storage_total_mb: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    camera_status: Mapped[str] = mapped_column(String(32), nullable=False)
    gps_status: Mapped[str] = mapped_column(String(32), nullable=False)
    gps_fix_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    gps_satellites: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    gps_hdop: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    inference_fps: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    inference_latency_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    detection_count_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    upload_queue_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    software_version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    model_version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    last_sync_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    device: Mapped["Device"] = relationship(back_populates="health_logs")


class SystemAuditLog(Base):
    __tablename__ = "system_audit_logs"
    __table_args__ = (
        Index("ix_system_audit_logs_resource", "resource_type", "resource_id"),
        Index("ix_system_audit_logs_created_at", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    actor_type: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(64), nullable=False)
    details_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )


class UploadSynchronizationLog(Base):
    __tablename__ = "upload_synchronization_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    device_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("devices.device_id"), nullable=False
    )
    event_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    evidence_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(64), nullable=False)
    operation: Mapped[str] = mapped_column(String(32), nullable=False)
    sync_status: Mapped[str] = mapped_column(String(32), nullable=False)
    http_status: Mapped[int] = mapped_column(Integer, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
