"""Time synchronization and timestamp-aligned GPS location assignment."""

from datetime import datetime, timezone
import logging
from typing import List, Optional, Tuple

from rtqi_edge import format_utc_iso, monotonic_ns, utc_now
from rtqi_edge.gps_manager import GPSFix

logger = logging.getLogger("rtqi_edge.time_sync")


class AssignedLocation(object):
    """Result of associating a detection timestamp with buffered GPS observations."""

    def __init__(
        self,
        latitude=None,
        longitude=None,
        altitude_m=None,
        gps_fix_status="unavailable",
        hdop=None,
        satellites_used=None,
        speed_mps=None,
        heading_deg=None,
        gps_timestamp_utc=None,
        location_accuracy_m=None,
        location_assignment_method="unavailable",
    ):
        # type: (Optional[float], Optional[float], Optional[float], str, Optional[float], Optional[int], Optional[float], Optional[float], Optional[str], Optional[float], str) -> None
        self.latitude = latitude
        self.longitude = longitude
        self.altitude_m = altitude_m
        self.gps_fix_status = gps_fix_status
        self.hdop = hdop
        self.satellites_used = satellites_used
        self.speed_mps = speed_mps
        self.heading_deg = heading_deg
        self.gps_timestamp_utc = gps_timestamp_utc
        self.location_accuracy_m = location_accuracy_m
        self.location_assignment_method = location_assignment_method


class TimeSyncManager(object):
    """Maintains UTC + monotonic clock alignment, RTC/PPS hooks, and GPS assignment."""

    def __init__(
        self,
        exact_sync_tolerance_sec=0.25,
        max_sync_age_sec=5.0,
        hat_sensors=None,
    ):
        # type: (float, float, Optional[object]) -> None
        self.exact_sync_tolerance_ns = int(float(exact_sync_tolerance_sec) * 1000000000)
        self.max_sync_age_ns = int(float(max_sync_age_sec) * 1000000000)
        self.hat_sensors = hat_sensors
        self._last_clock_source = "system_utc"

    def current_timestamps(self):
        # type: () -> Tuple[str, int, str]
        """Return (utc_iso, monotonic_ns, source) using system UTC or DS3231 RTC fallback."""
        mono = monotonic_ns()
        now = utc_now()
        # Check if system clock appears unsynchronized (pre-2023) and RTC fallback is available
        if now.year < 2023 and self.hat_sensors is not None:
            rtc_dt = self.hat_sensors.read_rtc_utc()  # type: ignore
            if rtc_dt is not None:
                self._last_clock_source = "rtc_fallback"
                return format_utc_iso(rtc_dt), mono, "rtc_fallback"
        self._last_clock_source = "system_utc"
        return format_utc_iso(now), mono, "system_utc"

    def last_pps_monotonic_ns(self):
        # type: () -> Optional[int]
        if self.hat_sensors is None:
            return None
        return self.hat_sensors.get_last_pps_monotonic_ns()  # type: ignore

    @staticmethod
    def _estimate_accuracy_m(hdop, fix_status):
        # type: (Optional[float], str) -> Optional[float]
        if fix_status == "rtk_fixed":
            return 0.05
        if fix_status == "rtk_float":
            return 0.5
        if hdop is None:
            return None
        base = 2.0 if fix_status == "dgps" else 4.0
        return round(max(0.5, float(hdop) * base), 2)

    def assign_location(self, target_monotonic_ns, observations):
        # type: (int, List[GPSFix]) -> AssignedLocation
        """Assign GPS coordinates strictly within defensible timestamp bounds.

        Never fabricates coordinates or silently assigns stale fixes outside max_sync_age_ns.
        """
        if not observations:
            return AssignedLocation(
                gps_fix_status="unavailable",
                location_assignment_method="unavailable",
            )

        valid = [obs for obs in observations if obs.is_valid]
        if not valid:
            # Check if there is a recent observation indicating explicit no_fix
            nearest_any = min(
                observations,
                key=lambda obs: abs(obs.observed_monotonic_ns - target_monotonic_ns),
            )
            if abs(nearest_any.observed_monotonic_ns - target_monotonic_ns) <= self.max_sync_age_ns:
                return AssignedLocation(
                    gps_fix_status=nearest_any.fix_status,
                    satellites_used=nearest_any.satellites_used,
                    hdop=nearest_any.hdop,
                    gps_timestamp_utc=nearest_any.observed_at_utc,
                    location_assignment_method="unavailable",
                )
            return AssignedLocation(
                gps_fix_status="unavailable",
                location_assignment_method="unavailable",
            )

        valid_sorted = sorted(valid, key=lambda obs: obs.observed_monotonic_ns)

        # 1. Exact sync check
        nearest = min(
            valid_sorted,
            key=lambda obs: abs(obs.observed_monotonic_ns - target_monotonic_ns),
        )
        nearest_delta = abs(nearest.observed_monotonic_ns - target_monotonic_ns)
        if nearest_delta <= self.exact_sync_tolerance_ns:
            return AssignedLocation(
                latitude=nearest.latitude,
                longitude=nearest.longitude,
                altitude_m=nearest.altitude_m,
                gps_fix_status=nearest.fix_status,
                hdop=nearest.hdop,
                satellites_used=nearest.satellites_used,
                speed_mps=nearest.speed_mps,
                heading_deg=nearest.heading_deg,
                gps_timestamp_utc=nearest.observed_at_utc,
                location_accuracy_m=self._estimate_accuracy_m(nearest.hdop, nearest.fix_status),
                location_assignment_method="exact_sync",
            )

        # 2. Linear interpolation between straddling valid samples within window
        before = None  # type: Optional[GPSFix]
        after = None  # type: Optional[GPSFix]
        for obs in valid_sorted:
            if obs.observed_monotonic_ns <= target_monotonic_ns:
                before = obs
            elif obs.observed_monotonic_ns > target_monotonic_ns and after is None:
                after = obs
                break

        if (
            before is not None
            and after is not None
            and after.observed_monotonic_ns > before.observed_monotonic_ns
            and (target_monotonic_ns - before.observed_monotonic_ns) <= self.max_sync_age_ns
            and (after.observed_monotonic_ns - target_monotonic_ns) <= self.max_sync_age_ns
        ):
            span = float(after.observed_monotonic_ns - before.observed_monotonic_ns)
            alpha = float(target_monotonic_ns - before.observed_monotonic_ns) / span
            lat = before.latitude + alpha * (after.latitude - before.latitude)  # type: ignore
            lon = before.longitude + alpha * (after.longitude - before.longitude)  # type: ignore
            alt = None
            if before.altitude_m is not None and after.altitude_m is not None:
                alt = before.altitude_m + alpha * (after.altitude_m - before.altitude_m)
            speed = None
            if before.speed_mps is not None and after.speed_mps is not None:
                speed = before.speed_mps + alpha * (after.speed_mps - before.speed_mps)
            ref = before if alpha < 0.5 else after
            hdop = max(x for x in (before.hdop, after.hdop) if x is not None) if (before.hdop is not None or after.hdop is not None) else None
            return AssignedLocation(
                latitude=round(lat, 7),
                longitude=round(lon, 7),
                altitude_m=round(alt, 2) if alt is not None else None,
                gps_fix_status=ref.fix_status,
                hdop=hdop,
                satellites_used=ref.satellites_used,
                speed_mps=round(speed, 2) if speed is not None else ref.speed_mps,
                heading_deg=ref.heading_deg,
                gps_timestamp_utc=ref.observed_at_utc,
                location_accuracy_m=self._estimate_accuracy_m(hdop, ref.fix_status),
                location_assignment_method="interpolated",
            )

        # 3. Nearest within window
        if nearest_delta <= self.max_sync_age_ns:
            return AssignedLocation(
                latitude=nearest.latitude,
                longitude=nearest.longitude,
                altitude_m=nearest.altitude_m,
                gps_fix_status=nearest.fix_status,
                hdop=nearest.hdop,
                satellites_used=nearest.satellites_used,
                speed_mps=nearest.speed_mps,
                heading_deg=nearest.heading_deg,
                gps_timestamp_utc=nearest.observed_at_utc,
                location_accuracy_m=self._estimate_accuracy_m(nearest.hdop, nearest.fix_status),
                location_assignment_method="nearest_within_window",
            )

        # 4. Stale GPS beyond max_sync_age_ns -> do NOT silently assign stale coordinates
        return AssignedLocation(
            gps_fix_status="unavailable",
            location_assignment_method="unavailable",
        )
