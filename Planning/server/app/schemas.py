"""Pydantic v2 request and response schemas aligned with SPEC.md Section 2."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

DetectionClass = Literal["pothole", "crack", "surface_damage"]
DetectionStatus = Literal["candidate", "confirmed", "rejected", "duplicate_suppressed"]
VerificationStatus = Literal["unverified", "verified", "rejected", "disputed"]
PotholeStatus = Literal["new", "open", "in_progress", "resolved", "reopened", "rejected"]
SeverityLevel = Literal["unknown", "low", "medium", "high", "critical"]
SeverityBasis = Literal[
    "uncalibrated_visual", "calibrated_area", "human_verified", "sensor_fused"
]
GpsFixStatus = Literal[
    "no_fix", "2d_fix", "3d_fix", "dgps", "rtk_float", "rtk_fixed", "unavailable"
]
LocationAssignmentMethod = Literal[
    "exact_sync", "interpolated", "nearest_within_window", "unavailable"
]
DeviceStatus = Literal["online", "offline", "degraded", "maintenance", "unregistered"]
UserRole = Literal["admin", "reviewer", "operator", "viewer"]
EvidenceVariant = Literal["original", "annotated", "thumbnail"]


# --- Auth & Users ---


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=256)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    last_login_at: Optional[datetime] = None
    created_at: datetime


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class UserCreateRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=64, pattern=r"^[a-zA-Z0-9._-]+$")
    email: str = Field(..., min_length=3, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=128)
    password: str = Field(..., min_length=8, max_length=256)
    role: UserRole = "viewer"


class UserUpdateRequest(BaseModel):
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=128)
    password: Optional[str] = Field(default=None, min_length=8, max_length=256)


class UserListResponse(BaseModel):
    items: List[UserOut]
    total: int


# --- Devices & Health ---


class DeviceRegisterRequest(BaseModel):
    device_id: str = Field(..., min_length=4, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    name: str = Field(..., min_length=1, max_length=128)
    hardware_model: str = Field(
        default="Jetson Nano 4GB B01 + RTQI HAT Rev2_Prod", max_length=128
    )
    vehicle_id: Optional[str] = Field(default=None, max_length=64)
    software_version: Optional[str] = Field(default=None, max_length=64)
    active_model_version: Optional[str] = Field(default=None, max_length=64)
    camera_id: Optional[str] = Field(default=None, max_length=64)
    config_json: Optional[str] = None


class DeviceRegisterResponse(BaseModel):
    id: str
    device_id: str
    name: str
    status: str
    api_key: str
    created_at: datetime


class DeviceHeartbeatRequest(BaseModel):
    device_id: str = Field(..., min_length=2, max_length=64)
    recorded_at_utc: datetime
    cpu_usage_pct: Optional[float] = None
    gpu_usage_pct: Optional[float] = None
    ram_usage_pct: Optional[float] = None
    temperature_c: Optional[float] = None
    storage_free_mb: Optional[float] = None
    storage_total_mb: Optional[float] = None
    camera_status: str = Field(default="unknown", max_length=32)
    gps_status: str = Field(default="unknown", max_length=32)
    gps_fix_status: Optional[str] = Field(default=None, max_length=32)
    gps_satellites: Optional[int] = None
    gps_hdop: Optional[float] = None
    inference_fps: Optional[float] = None
    inference_latency_ms: Optional[float] = None
    detection_count_total: int = 0
    upload_queue_size: int = 0
    software_version: Optional[str] = Field(default=None, max_length=64)
    model_version: Optional[str] = Field(default=None, max_length=64)
    last_sync_at_utc: Optional[datetime] = None


class DeviceHeartbeatResponse(BaseModel):
    status: str = "ok"
    device_id: str
    server_time_utc: datetime
    device_status: str


class DeviceHealthSnapshot(BaseModel):
    recorded_at: datetime
    cpu_usage_pct: Optional[float] = None
    gpu_usage_pct: Optional[float] = None
    ram_usage_pct: Optional[float] = None
    temperature_c: Optional[float] = None
    storage_free_mb: Optional[float] = None
    storage_total_mb: Optional[float] = None
    camera_status: str
    gps_status: str
    gps_fix_status: Optional[str] = None
    gps_satellites: Optional[int] = None
    gps_hdop: Optional[float] = None
    inference_fps: Optional[float] = None
    inference_latency_ms: Optional[float] = None
    detection_count_total: int
    upload_queue_size: int


class DeviceOut(BaseModel):
    id: str
    device_id: str
    name: str
    hardware_model: str
    vehicle_id: Optional[str] = None
    status: str
    is_offline: bool
    software_version: Optional[str] = None
    active_model_version: Optional[str] = None
    camera_id: Optional[str] = None
    last_heartbeat_at: Optional[datetime] = None
    last_sync_at: Optional[datetime] = None
    latest_health: Optional[DeviceHealthSnapshot] = None
    created_at: datetime
    updated_at: datetime


class DeviceListResponse(BaseModel):
    items: List[DeviceOut]
    total: int
    offline_threshold_sec: int


# --- Detection Events & GPS Observations ---


class DetectionEventIn(BaseModel):
    event_id: str = Field(..., min_length=8, max_length=36)
    idempotency_key: str = Field(..., min_length=8, max_length=64)
    device_id: str = Field(..., min_length=2, max_length=64)
    camera_id: str = Field(..., min_length=1, max_length=64)
    frame_id: int = Field(..., ge=0)
    track_id: int = Field(..., ge=0)
    detection_class: str = Field(default="pothole", max_length=32)
    confidence: float = Field(..., ge=0.0, le=1.0)
    bbox_x1: float
    bbox_y1: float
    bbox_x2: float
    bbox_y2: float
    frame_width: int = Field(..., gt=0)
    frame_height: int = Field(..., gt=0)
    captured_at_utc: datetime
    capture_monotonic_ns: Optional[int] = None
    model_version: str = Field(..., min_length=1, max_length=64)
    detection_status: DetectionStatus = "confirmed"
    estimated_visual_severity: SeverityLevel = "unknown"
    severity_score: Optional[float] = None
    severity_basis: Optional[SeverityBasis] = "uncalibrated_visual"
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    altitude_m: Optional[float] = None
    gps_fix_status: GpsFixStatus = "unavailable"
    hdop: Optional[float] = Field(default=None, ge=0.0)
    satellites_used: Optional[int] = Field(default=None, ge=0)
    speed_mps: Optional[float] = Field(default=None, ge=0.0)
    heading_deg: Optional[float] = Field(default=None, ge=0.0, le=360.0)
    gps_timestamp_utc: Optional[datetime] = None
    location_accuracy_m: Optional[float] = Field(default=None, ge=0.0)
    location_assignment_method: LocationAssignmentMethod = "unavailable"
    imu_accel_z_peak_g: Optional[float] = None


class DetectionEventIngestResponse(BaseModel):
    event_id: str
    pothole_id: str
    pothole_code: str
    idempotency_status: Literal["created", "duplicate_ignored"]


class DetectionEventBatchRequest(BaseModel):
    items: List[DetectionEventIn] = Field(..., max_length=500)


class DetectionEventBatchItemResult(BaseModel):
    event_id: str
    pothole_id: Optional[str] = None
    pothole_code: Optional[str] = None
    idempotency_status: Literal["created", "duplicate_ignored", "error"]
    error: Optional[str] = None


class DetectionEventBatchResponse(BaseModel):
    results: List[DetectionEventBatchItemResult]


class DetectionEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    idempotency_key: str
    pothole_id: Optional[str] = None
    device_id: str
    model_version_id: Optional[str] = None
    model_version_tag: str
    camera_id: str
    frame_id: int
    track_id: int
    detection_class: str
    confidence: float
    bbox_x1: float
    bbox_y1: float
    bbox_x2: float
    bbox_y2: float
    frame_width: int
    frame_height: int
    captured_at: datetime
    detection_status: str
    estimated_visual_severity: str
    severity_score: Optional[float] = None
    severity_basis: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    altitude_m: Optional[float] = None
    gps_fix_status: str
    hdop: Optional[float] = None
    satellites_used: Optional[int] = None
    speed_mps: Optional[float] = None
    heading_deg: Optional[float] = None
    gps_timestamp: Optional[datetime] = None
    location_accuracy_m: Optional[float] = None
    location_assignment_method: str
    imu_accel_z_peak_g: Optional[float] = None
    received_at: datetime


class DetectionEventListResponse(BaseModel):
    items: List[DetectionEventOut]
    total: int
    limit: int
    offset: int


class EvidenceUploadResponse(BaseModel):
    evidence_id: str
    event_id: str
    pothole_id: Optional[str] = None
    variant: EvidenceVariant
    sha256_checksum: str
    file_size_bytes: int
    width_px: int
    height_px: int
    idempotency_status: Literal["created", "duplicate_ignored"]


class DetectionImageOut(BaseModel):
    id: str
    event_id: str
    pothole_id: Optional[str] = None
    variant: str
    file_name: str
    mime_type: str
    file_size_bytes: int
    sha256_checksum: str
    width_px: int
    height_px: int
    uploaded_at: datetime
    file_url: str


class GPSObservationIn(BaseModel):
    idempotency_key: str = Field(..., min_length=8, max_length=64)
    device_id: str = Field(..., min_length=2, max_length=64)
    observed_at_utc: datetime
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    altitude_m: Optional[float] = None
    fix_status: GpsFixStatus = "unavailable"
    satellites_used: Optional[int] = Field(default=None, ge=0)
    hdop: Optional[float] = Field(default=None, ge=0.0)
    speed_mps: Optional[float] = Field(default=None, ge=0.0)
    heading_deg: Optional[float] = Field(default=None, ge=0.0, le=360.0)
    source: str = Field(default="gnss_uart", max_length=32)


class GPSObservationBatchRequest(BaseModel):
    items: List[GPSObservationIn] = Field(..., max_length=2000)


class GPSObservationBatchItemResult(BaseModel):
    idempotency_key: str
    status: Literal["created", "duplicate_ignored"]


class GPSObservationBatchResponse(BaseModel):
    accepted: int
    duplicate_ignored: int
    results: List[GPSObservationBatchItemResult]


# --- Pothole Entities & Management ---


class PotholeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    pothole_code: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_accuracy_m: Optional[float] = None
    road_segment: Optional[str] = None
    area_zone: Optional[str] = None
    status: str
    verification_status: str
    estimated_visual_severity: str
    verified_physical_severity: str
    severity_basis: str
    max_confidence: float
    observation_count: int
    primary_device_id: str
    primary_evidence_id: Optional[str] = None
    first_observed_at: datetime
    last_observed_at: datetime
    remarks: Optional[str] = None
    maintenance_notes: Optional[str] = None
    merged_into_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class PotholeListResponse(BaseModel):
    items: List[PotholeOut]
    total: int
    limit: int
    offset: int


class PotholeStatusHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    pothole_id: str
    changed_by_user_id: Optional[str] = None
    previous_status: Optional[str] = None
    new_status: str
    previous_verification: Optional[str] = None
    new_verification: str
    previous_severity: Optional[str] = None
    new_severity: Optional[str] = None
    remarks: Optional[str] = None
    maintenance_notes: Optional[str] = None
    changed_at: datetime


class ModelVersionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    version_tag: str
    architecture: str
    framework: str
    input_width: int
    input_height: int
    is_active: bool


class DeviceSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    device_id: str
    name: str
    hardware_model: str
    vehicle_id: Optional[str] = None
    status: str
    software_version: Optional[str] = None
    active_model_version: Optional[str] = None
    last_heartbeat_at: Optional[datetime] = None


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    actor_type: str
    actor_id: str
    action: str
    resource_type: str
    resource_id: str
    details_json: str
    ip_address: Optional[str] = None
    created_at: datetime


class AuditLogListResponse(BaseModel):
    items: List[AuditLogOut]
    total: int
    limit: int
    offset: int


class PotholeDetailResponse(BaseModel):
    pothole: PotholeOut
    events: List[DetectionEventOut]
    evidence: List[DetectionImageOut]
    status_history: List[PotholeStatusHistoryOut]
    audit_logs: List[AuditLogOut]
    device: Optional[DeviceSummary] = None
    model_versions: List[ModelVersionSummary]


class PotholeStatusUpdateRequest(BaseModel):
    status: Optional[PotholeStatus] = None
    verification_status: Optional[VerificationStatus] = None
    verified_physical_severity: Optional[SeverityLevel] = None
    remarks: Optional[str] = None
    maintenance_notes: Optional[str] = None


class PotholeStatusUpdateResponse(BaseModel):
    pothole: PotholeOut
    history_entry: PotholeStatusHistoryOut


class PotholeMergeRequest(BaseModel):
    source_pothole_ids: List[str] = Field(..., min_length=1)
    target_pothole_id: str = Field(..., min_length=8, max_length=36)
    remarks: Optional[str] = None


class PotholeMergeResponse(BaseModel):
    target_pothole: PotholeOut
    merged_source_ids: List[str]
    reassigned_events: int


class PotholeSplitRequest(BaseModel):
    event_ids: List[str] = Field(..., min_length=1)
    remarks: Optional[str] = None


class PotholeSplitResponse(BaseModel):
    original_pothole: PotholeOut
    new_pothole: PotholeOut
    moved_events: int


# --- Analytics & System Health ---


class DailyCountPoint(BaseModel):
    date: str
    events: int
    potholes: int


class MonthlyTrendPoint(BaseModel):
    month: str
    events: int
    potholes: int


class DevicePerformancePoint(BaseModel):
    device_id: str
    name: str
    status: str
    is_offline: bool
    event_count: int
    avg_confidence: Optional[float] = None
    last_heartbeat_at: Optional[datetime] = None
    upload_queue_size: int


class ConfidenceBucket(BaseModel):
    bucket: str
    count: int


class RepeatObservationItem(BaseModel):
    pothole_id: str
    pothole_code: str
    observation_count: int
    status: str
    area_zone: Optional[str] = None


class AreaStatItem(BaseModel):
    area_zone: str
    total_potholes: int
    verified: int
    resolved: int
    high_critical: int


class AnalyticsSummaryResponse(BaseModel):
    total_unique_potholes: int
    total_detection_events: int
    verified_potholes: int
    unverified_potholes: int
    resolved_potholes: int
    new_detections: int
    new_potholes: int
    active_devices: int
    offline_devices: int
    pending_uploads: int
    evidence_count: int
    daily_counts: List[DailyCountPoint]
    monthly_trends: List[MonthlyTrendPoint]
    device_performance: List[DevicePerformancePoint]
    confidence_histogram: List[ConfidenceBucket]
    repeat_observations: List[RepeatObservationItem]
    verified_vs_unverified: Dict[str, int]
    resolved_vs_unresolved: Dict[str, int]
    area_stats: List[AreaStatItem]


class GeoPointItem(BaseModel):
    pothole_id: str
    pothole_code: str
    latitude: float
    longitude: float
    weight: float
    status: str
    verification_status: str
    severity: str
    observation_count: int


class GeoAreaAggregation(BaseModel):
    area_zone: str
    count: int
    center_lat: Optional[float] = None
    center_lon: Optional[float] = None


class GeoDistributionResponse(BaseModel):
    points: List[GeoPointItem]
    areas: List[GeoAreaAggregation]


class SystemHealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    database: Dict[str, Any]
    storage: Dict[str, Any]
    devices: Dict[str, int]
    heartbeat_offline_threshold_sec: int
    server_time_utc: datetime
