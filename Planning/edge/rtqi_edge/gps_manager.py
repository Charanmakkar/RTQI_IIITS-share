"""GPS/GNSS NMEA parser and UART/mock acquisition manager.

Targets u-blox NEO-F10N-01B on Jetson Nano B01 UART (/dev/ttyTHS1, 38400 8N1).
Never fabricates coordinates when fix is absent or hardware is unavailable.
"""

from collections import deque
from datetime import date, datetime, timedelta, timezone
import logging
import threading
import time
from typing import Any, Callable, Deque, Dict, List, Optional, Tuple

from rtqi_edge import format_utc_iso, monotonic_ns, new_uuid, utc_now

logger = logging.getLogger("rtqi_edge.gps_manager")


class GPSFix(object):
    """Canonical GPS observation matching edge_gps_observations and wire schema."""

    def __init__(
        self,
        observation_id=None,
        observed_at_utc="",
        observed_monotonic_ns=0,
        latitude=None,
        longitude=None,
        altitude_m=None,
        fix_status="unavailable",
        satellites_used=None,
        hdop=None,
        speed_mps=None,
        heading_deg=None,
        source="gnss_uart",
    ):
        # type: (Optional[str], str, int, Optional[float], Optional[float], Optional[float], str, Optional[int], Optional[float], Optional[float], Optional[float], str) -> None
        self.observation_id = observation_id or new_uuid()
        self.observed_at_utc = observed_at_utc
        self.observed_monotonic_ns = int(observed_monotonic_ns or monotonic_ns())
        self.latitude = latitude
        self.longitude = longitude
        self.altitude_m = altitude_m
        self.fix_status = fix_status
        self.satellites_used = satellites_used
        self.hdop = hdop
        self.speed_mps = speed_mps
        self.heading_deg = heading_deg
        self.source = source

    @property
    def is_valid(self):
        # type: () -> bool
        return (
            self.fix_status not in ("no_fix", "unavailable")
            and self.latitude is not None
            and self.longitude is not None
        )

    def to_dict(self):
        # type: () -> Dict[str, Any]
        return {
            "observation_id": self.observation_id,
            "observed_at_utc": self.observed_at_utc,
            "monotonic_ns": self.observed_monotonic_ns,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "altitude_m": self.altitude_m,
            "fix_status": self.fix_status,
            "satellites_used": self.satellites_used,
            "hdop": self.hdop,
            "speed_mps": self.speed_mps,
            "heading_deg": self.heading_deg,
            "source": self.source,
        }


class NMEAParser(object):
    """Checksum-verified NMEA-0183 parser for GGA, RMC, and GSA sentences."""

    def __init__(self):
        # type: () -> None
        self._last_gsa_mode = None  # type: Optional[int]
        self._last_gsa_hdop = None  # type: Optional[float]
        self._last_speed_mps = None  # type: Optional[float]
        self._last_heading_deg = None  # type: Optional[float]
        self._last_date = None  # type: Optional[Tuple[int, int, int]]
        self._last_utc_seconds_of_day = None  # type: Optional[float]
        self._rollover_active = False

    @staticmethod
    def verify_and_split(sentence):
        # type: (str) -> Optional[List[str]]
        if not sentence or not isinstance(sentence, str):
            return None
        text = sentence.strip()
        if not text.startswith("$"):
            return None
        body, marker, checksum = text[1:].partition("*")
        if not marker or len(checksum) != 2:
            return None
        calculated = 0
        for character in body:
            calculated ^= ord(character)
        if "{:02X}".format(calculated) != checksum.upper():
            return None
        return body.split(",")

    @staticmethod
    def parse_coordinate(value, hemisphere, positive, negative, limit):
        # type: (str, str, str, str, int) -> float
        if not value or not hemisphere:
            raise ValueError("Missing NMEA coordinate field")
        whole = value.split(".", 1)[0]
        degrees_width = len(str(limit))
        if len(whole) != degrees_width + 2 or not whole.isdigit():
            raise ValueError("Invalid NMEA coordinate format: {!r}".format(value))
        degrees = int(value[:degrees_width])
        minutes = float(value[degrees_width:])
        decimal = degrees + minutes / 60.0
        if hemisphere not in (positive, negative) or not (0.0 <= minutes < 60.0) or decimal > limit:
            raise ValueError("Out-of-range NMEA coordinate: {!r} {}".format(value, hemisphere))
        return -decimal if hemisphere == negative else decimal

    @staticmethod
    def _parse_hhmmss_seconds(hhmmss):
        # type: (str) -> Optional[float]
        if not hhmmss or len(hhmmss) < 6:
            return None
        try:
            hour = int(hhmmss[0:2])
            minute = int(hhmmss[2:4])
            sec_float = float(hhmmss[4:])
            if not (0 <= hour <= 23 and 0 <= minute <= 59 and 0.0 <= sec_float < 60.0):
                return None
            return hour * 3600.0 + minute * 60.0 + sec_float
        except ValueError:
            return None

    @staticmethod
    def _parse_utc_time(hhmmss, date_tuple=None):
        # type: (str, Optional[Tuple[int, int, int]]) -> Optional[datetime]
        if not hhmmss or len(hhmmss) < 6:
            return None
        try:
            hour = int(hhmmss[0:2])
            minute = int(hhmmss[2:4])
            sec_float = float(hhmmss[4:])
            second = int(sec_float)
            microsecond = int(round((sec_float - second) * 1000000))
            if microsecond >= 1000000:
                microsecond = 999999
            if date_tuple is not None:
                year, month, day = date_tuple
            else:
                now = utc_now()
                year, month, day = now.year, now.month, now.day
            return datetime(year, month, day, hour, minute, second, microsecond, tzinfo=timezone.utc)
        except ValueError:
            return None

    @staticmethod
    def _map_gga_quality(fix_quality, gsa_mode):
        # type: (int, Optional[int]) -> str
        if fix_quality == 0:
            return "no_fix"
        if fix_quality == 2:
            return "dgps"
        if fix_quality == 4:
            return "rtk_fixed"
        if fix_quality == 5:
            return "rtk_float"
        if fix_quality == 1:
            if gsa_mode == 2:
                return "2d_fix"
            return "3d_fix"
        return "3d_fix"

    def parse_sentence(self, sentence, source="gnss_uart"):
        # type: (str, str) -> Optional[GPSFix]
        fields = self.verify_and_split(sentence)
        if fields is None or not fields:
            return None
        msg_type = fields[0]

        if msg_type.endswith("GSA") and len(fields) >= 16:
            try:
                self._last_gsa_mode = int(fields[2]) if fields[2] else None
            except ValueError:
                pass
            try:
                self._last_gsa_hdop = float(fields[16]) if len(fields) > 16 and fields[16] else None
            except ValueError:
                pass
            return None

        if msg_type.endswith("RMC") and len(fields) >= 10:
            date_field = fields[9]
            if len(date_field) == 6 and date_field.isdigit():
                day = int(date_field[0:2])
                month = int(date_field[2:4])
                year = 2000 + int(date_field[4:6])
                self._last_date = (year, month, day)
                self._rollover_active = False
            rmc_sod = self._parse_hhmmss_seconds(fields[1])
            if rmc_sod is not None:
                self._last_utc_seconds_of_day = rmc_sod
            status_char = fields[2]
            if status_char == "A":
                try:
                    self._last_speed_mps = float(fields[7]) * 0.514444 if fields[7] else self._last_speed_mps
                except ValueError:
                    pass
                try:
                    self._last_heading_deg = float(fields[8]) if fields[8] else self._last_heading_deg
                except ValueError:
                    pass
            return None

        if msg_type.endswith("GGA") and len(fields) >= 10:
            try:
                fix_quality = int(fields[6] or 0)
            except ValueError:
                return None
            try:
                satellites = int(fields[7] or 0)
            except ValueError:
                satellites = 0
            try:
                hdop = float(fields[8]) if fields[8] else self._last_gsa_hdop
            except ValueError:
                hdop = self._last_gsa_hdop

            gga_sod = self._parse_hhmmss_seconds(fields[1])
            effective_date = self._last_date
            if gga_sod is not None:
                if self._last_utc_seconds_of_day is not None:
                    if (self._last_utc_seconds_of_day - gga_sod) > 43200.0:
                        self._rollover_active = True
                    elif (gga_sod - self._last_utc_seconds_of_day) > 43200.0:
                        self._rollover_active = False
                self._last_utc_seconds_of_day = gga_sod
                if self._rollover_active and self._last_date is not None:
                    next_d = date(*self._last_date) + timedelta(days=1)
                    effective_date = (next_d.year, next_d.month, next_d.day)

            obs_dt = self._parse_utc_time(fields[1], effective_date) or utc_now()
            obs_iso = format_utc_iso(obs_dt)
            fix_status = self._map_gga_quality(fix_quality, self._last_gsa_mode)

            if fix_quality == 0:
                return GPSFix(
                    observed_at_utc=obs_iso,
                    observed_monotonic_ns=monotonic_ns(),
                    latitude=None,
                    longitude=None,
                    altitude_m=None,
                    fix_status="no_fix",
                    satellites_used=satellites,
                    hdop=hdop,
                    speed_mps=None,
                    heading_deg=None,
                    source=source,
                )

            try:
                lat = self.parse_coordinate(fields[2], fields[3], "N", "S", 90)
                lon = self.parse_coordinate(fields[4], fields[5], "E", "W", 180)
            except ValueError:
                return None

            try:
                altitude_m = float(fields[9]) if fields[9] else None
            except ValueError:
                altitude_m = None

            return GPSFix(
                observed_at_utc=obs_iso,
                observed_monotonic_ns=monotonic_ns(),
                latitude=lat,
                longitude=lon,
                altitude_m=altitude_m,
                fix_status=fix_status,
                satellites_used=satellites,
                hdop=hdop,
                speed_mps=self._last_speed_mps,
                heading_deg=self._last_heading_deg,
                source=source,
            )

        return None


class MockGPSStream(object):
    """Deterministic NMEA or GPSFix generator for software tests."""

    def __init__(self, fixes=None, sentences=None):
        # type: (Optional[List[GPSFix]], Optional[List[str]]) -> None
        self._fixes = list(fixes) if fixes else []
        self._sentences = list(sentences) if sentences else []
        self._index = 0
        self._parser = NMEAParser()

    def next_fix(self):
        # type: () -> Optional[GPSFix]
        if self._fixes:
            fix = self._fixes[self._index % len(self._fixes)]
            self._index += 1
            return GPSFix(
                observed_at_utc=format_utc_iso(utc_now()),
                observed_monotonic_ns=monotonic_ns(),
                latitude=fix.latitude,
                longitude=fix.longitude,
                altitude_m=fix.altitude_m,
                fix_status=fix.fix_status,
                satellites_used=fix.satellites_used,
                hdop=fix.hdop,
                speed_mps=fix.speed_mps,
                heading_deg=fix.heading_deg,
                source=fix.source,
            )
        if self._sentences:
            for _ in range(len(self._sentences)):
                sentence = self._sentences[self._index % len(self._sentences)]
                self._index += 1
                parsed = self._parser.parse_sentence(sentence, source="gnss_uart")
                if parsed is not None:
                    return parsed
        return None


class GPSManager(object):
    """Manages GNSS acquisition from UART or mock/replay stream with thread-safe buffer."""

    def __init__(
        self,
        mode="mock",
        port="/dev/ttyTHS1",
        baudrate=38400,
        read_timeout_sec=0.25,
        buffer_size=300,
        serial_factory=None,
        mock_stream=None,
        reconnect_backoff_sec=5.0,
    ):
        # type: (str, str, int, float, int, Optional[Callable[[], Any]], Optional[MockGPSStream], float) -> None
        self.mode = mode
        self.port = port
        self.baudrate = int(baudrate)
        self.read_timeout_sec = float(read_timeout_sec)
        self._serial_factory = serial_factory
        self._mock_stream = mock_stream
        self.reconnect_backoff_sec = float(reconnect_backoff_sec)
        self._parser = NMEAParser()
        self._buffer = deque(maxlen=max(10, int(buffer_size)))  # type: Deque[GPSFix]
        self._lock = threading.Lock()
        self._serial_port = None  # type: Any
        self._last_open_attempt_monotonic = None  # type: Optional[float]
        self._running = False
        self._thread = None  # type: Optional[threading.Thread]
        self._status = "unavailable" if mode == "disabled" else "initializing"
        self._last_error = None  # type: Optional[str]

    def start(self, background=False):
        # type: (bool) -> None
        if self.mode == "disabled":
            self._status = "unavailable"
            return
        if self.mode == "uart":
            self._open_uart()
        else:
            self._status = "online"
        self._running = True
        if background and self._thread is None:
            self._thread = threading.Thread(target=self._poll_loop, daemon=True)
            self._thread.start()

    def _open_uart(self):
        # type: () -> None
        self._last_open_attempt_monotonic = time.monotonic()
        try:
            if self._serial_factory is not None:
                self._serial_port = self._serial_factory()
            else:
                import serial  # type: ignore

                self._serial_port = serial.Serial(
                    self.port,
                    baudrate=self.baudrate,
                    timeout=self.read_timeout_sec,
                    bytesize=serial.EIGHTBITS,
                    parity=serial.PARITY_NONE,
                    stopbits=serial.STOPBITS_ONE,
                    rtscts=False,
                )
            self._status = "online"
            self._last_error = None
        except Exception as exc:
            self._serial_port = None
            self._status = "degraded"
            self._last_error = str(exc)
            logger.warning("Failed to open GNSS UART %s: %s", self.port, exc)

    def _poll_loop(self):
        # type: () -> None
        while self._running:
            self.poll_once()
            time.sleep(0.05)

    def poll_once(self):
        # type: () -> Optional[GPSFix]
        """Poll a single fix/sentence from UART or mock stream and buffer it."""
        if self.mode == "disabled":
            return None

        if self.mode == "mock":
            if self._mock_stream is None:
                return None
            fix = self._mock_stream.next_fix()
            if fix is not None:
                self.record_observation(fix)
                self._status = "online"
            return fix

        if self._serial_port is None:
            now = time.monotonic()
            if (
                self._last_open_attempt_monotonic is None
                or (now - self._last_open_attempt_monotonic) >= self.reconnect_backoff_sec
            ):
                self._open_uart()
            if self._serial_port is None:
                return None

        try:
            raw = self._serial_port.read_until(size=256)
            if not raw:
                return None
            sentence = raw.decode("ascii", errors="ignore").strip()
            fix = self._parser.parse_sentence(sentence, source="gnss_uart")
            if fix is not None:
                self.record_observation(fix)
                self._status = "online"
            return fix
        except Exception as exc:
            try:
                self._serial_port.close()
            except Exception:
                pass
            self._serial_port = None
            self._last_open_attempt_monotonic = time.monotonic()
            self._status = "degraded"
            self._last_error = str(exc)
            logger.warning("GNSS UART read error: %s", exc)
            return None

    def inject_nmea(self, sentence):
        # type: (str) -> Optional[GPSFix]
        """Parse and buffer an NMEA sentence directly (useful for replay/testing)."""
        fix = self._parser.parse_sentence(sentence, source="gnss_uart")
        if fix is not None:
            self.record_observation(fix)
            self._status = "online"
        return fix

    def record_observation(self, fix):
        # type: (GPSFix) -> None
        with self._lock:
            self._buffer.append(fix)

    def get_latest(self):
        # type: () -> Optional[GPSFix]
        with self._lock:
            return self._buffer[-1] if self._buffer else None

    def get_observations(self):
        # type: () -> List[GPSFix]
        with self._lock:
            return list(self._buffer)

    def get_status(self):
        # type: () -> str
        latest = self.get_latest()
        if self.mode == "disabled":
            return "unavailable"
        if self._status == "degraded":
            return "degraded"
        if latest is None:
            return "no_fix" if self._status == "online" else self._status
        return "online" if latest.is_valid else "no_fix"

    def stop(self):
        # type: () -> None
        self._running = False
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            self._thread = None
        if self._serial_port is not None:
            try:
                self._serial_port.close()
            except Exception:
                pass
            self._serial_port = None
