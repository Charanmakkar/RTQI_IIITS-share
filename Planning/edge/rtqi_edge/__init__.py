"""RTQI Edge Application package (Jetson Nano B01 + RTQI HAT Rev2_Prod).

All modules maintain strict Python 3.6.9+ compatibility and lazy/injectable
hardware imports so tests and development execute cleanly on non-Jetson hosts.
"""

from datetime import datetime, timezone
import time
import uuid

__version__ = "1.0.0"

DETECTION_CLASSES = ("pothole", "crack", "surface_damage")
DETECTION_STATUSES = ("candidate", "confirmed", "rejected", "duplicate_suppressed")
SEVERITY_LEVELS = ("unknown", "low", "medium", "high", "critical")
SEVERITY_BASES = (
    "uncalibrated_visual",
    "calibrated_area",
    "human_verified",
    "sensor_fused",
)
GPS_FIX_STATUSES = (
    "no_fix",
    "2d_fix",
    "3d_fix",
    "dgps",
    "rtk_float",
    "rtk_fixed",
    "unavailable",
)
LOCATION_ASSIGNMENT_METHODS = (
    "exact_sync",
    "interpolated",
    "nearest_within_window",
    "unavailable",
)
UPLOAD_SYNC_STATUSES = (
    "pending",
    "uploading",
    "event_synced",
    "completed",
    "failed",
    "retry_scheduled",
)
EVIDENCE_VARIANTS = ("original", "annotated", "thumbnail")


def new_uuid():
    # type: () -> str
    """Return a canonical UUIDv4 string."""
    return str(uuid.uuid4())


def monotonic_ns():
    # type: () -> int
    """Return monotonic clock nanoseconds using Python 3.6-safe time.monotonic()."""
    return int(time.monotonic() * 1000000000)


def format_utc_iso(dt):
    # type: (datetime) -> str
    """Format a datetime as UTC ISO-8601 ending with 'Z'."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def utc_now():
    # type: () -> datetime
    """Return current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def utc_now_iso():
    # type: () -> str
    """Return current UTC timestamp as ISO-8601 string."""
    return format_utc_iso(utc_now())


def parse_utc_iso(value):
    # type: (str) -> datetime
    """Parse an ISO-8601 UTC timestamp string without using Python 3.7+ fromisoformat()."""
    if not value or not isinstance(value, str):
        raise ValueError("Invalid UTC timestamp string: {!r}".format(value))
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1]
    elif text.endswith("+00:00"):
        text = text[:-6]
    elif text.endswith("-00:00"):
        text = text[:-6]
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            dt = datetime.strptime(text, fmt)
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    raise ValueError("Unsupported ISO-8601 timestamp format: {!r}".format(value))
