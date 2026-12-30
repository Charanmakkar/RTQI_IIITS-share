"""RTQI HAT Rev2_Prod hardware sensor adapters and mock provider.

Matches register constants and bus interfaces from examples/rtqi_hat.py:
- U2 ISM330DHCX 6-axis IMU on SPI0 (/dev/spidev0.0, mode 3, WHO_AM_I=0x6B)
- U3 IIS2MDC 3-axis magnetometer via ISM330DHCX sensor hub (0x1E, WHO_AM_I=0x40)
- U4 DS3231SN# RTC on I2C-1 (0x68)
- U1 NEO-F10N TIMEPULSE (1PPS) on Jetson J41 physical pin 32

All hardware libraries (spidev, smbus2, Jetson.GPIO) are imported lazily.
"""

from datetime import datetime, timezone
import logging
import math
import struct
import time
from typing import Any, Callable, Dict, Optional, Tuple

from rtqi_edge import monotonic_ns

logger = logging.getLogger("rtqi_edge.hat_sensors")

RTC_ADDRESS = 0x68
RTC_STATUS = 0x0F
RTC_OSF = 0x80
PPS_PHYSICAL_PIN = 32


class ISM330DHCX(object):
    """Driver for ST ISM330DHCX 6-axis IMU + IIS2MDC magnetometer sensor hub."""

    FUNC_CFG_ACCESS = 0x01
    WHO_AM_I = 0x0F
    CTRL1_XL = 0x10
    CTRL2_G = 0x11
    CTRL3_C = 0x12
    CTRL4_C = 0x13
    CTRL9_XL = 0x18
    STATUS_REG = 0x1E
    OUTX_L_G = 0x22
    OUTX_L_A = 0x28
    STATUS_MASTER_MAINPAGE = 0x39

    HUB_OUTPUT = 0x02
    MASTER_CONFIG = 0x14
    SLV0_ADD = 0x15
    SLV0_SUBADD = 0x16
    SLV0_CONFIG = 0x17
    DATAWRITE_SLV0 = 0x21
    MAG_ADDRESS = 0x1E

    def __init__(self, spi):
        # type: (Any) -> None
        self.spi = spi

    def read(self, register, count=1):
        # type: (int, int) -> bytes
        return bytes(self.spi.xfer2([register | 0x80] + [0] * count)[1:])

    def write(self, register, value):
        # type: (int, int) -> None
        self.spi.xfer2([register, value])

    def wait_bits(self, register, mask, expected, description, timeout=0.5):
        # type: (int, int, int, str, float) -> int
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            value = self.read(register)[0]
            if (value & mask) == expected:
                return value
            time.sleep(0.001)
        raise TimeoutError("Timed out waiting for {}".format(description))

    def select_hub_bank(self, enabled):
        # type: (bool) -> None
        self.write(self.FUNC_CFG_ACCESS, 0x40 if enabled else 0x00)

    def initialize(self):
        # type: () -> None
        self.select_hub_bank(False)
        chip_id = self.read(self.WHO_AM_I)[0]
        if chip_id != 0x6B:
            raise RuntimeError("ISM330DHCX WHO_AM_I = 0x{:02X}, expected 0x6B".format(chip_id))

        self.select_hub_bank(True)
        self.write(self.MASTER_CONFIG, 0x00)
        time.sleep(0.001)
        self.select_hub_bank(False)
        self.write(self.CTRL3_C, 0x01)
        self.wait_bits(self.CTRL3_C, 0x01, 0, "IMU software reset")
        self.write(self.CTRL4_C, self.read(self.CTRL4_C)[0] | 0x04)
        self.write(self.CTRL9_XL, self.read(self.CTRL9_XL)[0] | 0x02)
        self.write(self.CTRL3_C, 0x44)
        self.write(self.CTRL1_XL, 0x40)  # 104 Hz, +/-2 g
        self.write(self.CTRL2_G, 0x40)  # 104 Hz, +/-250 deg/s

    def magnetometer_transfer(self, register, count=0, value=0):
        # type: (int, int, int) -> Optional[bytes]
        self.select_hub_bank(True)
        try:
            read_bit = int(count > 0)
            self.write(self.SLV0_ADD, (self.MAG_ADDRESS << 1) | read_bit)
            self.write(self.SLV0_SUBADD, register | 0x80 if count > 1 else register)
            self.write(self.SLV0_CONFIG, count)
            if not count:
                self.write(self.DATAWRITE_SLV0, value)
            try:
                self.write(self.MASTER_CONFIG, 0x44)
                self.select_hub_bank(False)
                if count:
                    self.read(self.OUTX_L_A, 6)
                    self.wait_bits(self.STATUS_REG, 0x01, 0x01, "accelerometer data-ready")
                complete = 0x01 if count else 0x80
                status = self.wait_bits(
                    self.STATUS_MASTER_MAINPAGE,
                    complete,
                    complete,
                    "IIS2MDC sensor-hub transfer",
                )
                if status & 0x08:
                    raise RuntimeError("IIS2MDC did not acknowledge at sensor-hub address 0x1E")
            finally:
                self.select_hub_bank(True)
                self.write(self.MASTER_CONFIG, 0x00)
                time.sleep(0.001)
            if count:
                return self.read(self.HUB_OUTPUT, count)
            return None
        finally:
            self.select_hub_bank(False)

    def initialize_magnetometer(self):
        # type: () -> None
        data = self.magnetometer_transfer(0x4F, count=1)
        chip_id = data[0] if data else 0
        if chip_id != 0x40:
            raise RuntimeError("IIS2MDC WHO_AM_I = 0x{:02X}, expected 0x40".format(chip_id))
        self.magnetometer_transfer(0x62, value=0x10)
        self.magnetometer_transfer(0x60, value=0x84)
        time.sleep(0.1)

    def read_motion(self):
        # type: () -> Tuple[Tuple[float, float, float], Tuple[float, float, float]]
        self.wait_bits(self.STATUS_REG, 0x03, 0x03, "accelerometer and gyroscope data-ready")
        channels = struct.unpack("<6h", self.read(self.OUTX_L_G, 12))
        gyro = tuple(raw * 0.00875 for raw in channels[:3])
        accel = tuple(raw * 0.000061 for raw in channels[3:])
        return accel, gyro  # type: ignore

    def read_magnetic_field(self):
        # type: () -> Tuple[float, float, float]
        raw = self.magnetometer_transfer(0x68, count=6)
        if not raw:
            raise RuntimeError("Empty magnetometer read")
        raw_axes = struct.unpack("<3h", raw)
        return tuple(val * 0.15 for val in raw_axes)  # type: ignore


def from_bcd(value):
    # type: (int) -> int
    high, low = value >> 4, value & 0x0F
    if high > 9 or low > 9:
        raise ValueError("Invalid DS3231 BCD byte 0x{:02X}".format(value))
    return high * 10 + low


def to_bcd(value):
    # type: (int) -> int
    return ((value // 10) << 4) | (value % 10)


class DS3231RTC(object):
    """Driver for Analog Devices / Maxim DS3231SN# I2C RTC at 0x68."""

    def __init__(self, bus, address=RTC_ADDRESS):
        # type: (Any, int) -> None
        self.bus = bus
        self.address = address

    def is_oscillator_stopped(self):
        # type: () -> bool
        status = self.bus.read_byte_data(self.address, RTC_STATUS)
        return bool(status & RTC_OSF)

    def read_utc(self):
        # type: () -> datetime
        if self.is_oscillator_stopped():
            raise RuntimeError("DS3231 oscillator-stop flag (OSF) is set; RTC time untrusted")
        data = self.bus.read_i2c_block_data(self.address, 0x00, 7)
        hours = from_bcd(data[2] & 0x1F if data[2] & 0x40 else data[2] & 0x3F)
        if data[2] & 0x40:
            hours = hours % 12 + (12 if data[2] & 0x20 else 0)
        year = 2000 + from_bcd(data[6]) + (100 if data[5] & 0x80 else 0)
        return datetime(
            year,
            from_bcd(data[5] & 0x1F),
            from_bcd(data[4] & 0x3F),
            hours,
            from_bcd(data[1] & 0x7F),
            from_bcd(data[0] & 0x7F),
            tzinfo=timezone.utc,
        )

    def set_utc(self, now):
        # type: (datetime) -> None
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        else:
            now = now.astimezone(timezone.utc)
        if not 2000 <= now.year <= 2099:
            raise ValueError("DS3231 supports setting years 2000-2099")
        control = self.bus.read_byte_data(self.address, 0x0E)
        self.bus.write_byte_data(self.address, 0x0E, control & 0x7F)
        fields = (
            now.second,
            now.minute,
            now.hour,
            now.isoweekday(),
            now.day,
            now.month,
            now.year - 2000,
        )
        self.bus.write_i2c_block_data(self.address, 0x00, [to_bcd(f) for f in fields])
        status = self.bus.read_byte_data(self.address, RTC_STATUS)
        self.bus.write_byte_data(self.address, RTC_STATUS, (status & 0x08) | 0x03)

    def read_temperature_c(self):
        # type: () -> float
        raw = bytes(self.bus.read_i2c_block_data(self.address, 0x11, 2))
        quarter_degrees = struct.unpack(">h", raw)[0] >> 6
        return quarter_degrees / 4.0


class IMUSample(object):
    """Single IMU + optional magnetometer measurement."""

    def __init__(self, accel_g, gyro_dps, mag_ut=None, sampled_monotonic_ns=0):
        # type: (Tuple[float, float, float], Tuple[float, float, float], Optional[Tuple[float, float, float]], int) -> None
        self.accel_g = accel_g
        self.gyro_dps = gyro_dps
        self.mag_ut = mag_ut
        self.sampled_monotonic_ns = sampled_monotonic_ns or monotonic_ns()

    @property
    def accel_z_g(self):
        # type: () -> float
        return float(self.accel_g[2])

    @property
    def accel_magnitude_g(self):
        # type: () -> float
        ax, ay, az = self.accel_g
        return math.sqrt(ax * ax + ay * ay + az * az)


class MockHATProvider(object):
    """Deterministic software-only HAT sensor provider for testing and development."""

    def __init__(
        self,
        accel_g=(0.0, 0.0, 1.0),
        gyro_dps=(0.0, 0.0, 0.0),
        mag_ut=(25.0, 0.0, -40.0),
        rtc_time_fn=None,
        pps_available=True,
    ):
        # type: (Tuple[float, float, float], Tuple[float, float, float], Optional[Tuple[float, float, float]], Optional[Callable[[], datetime]], bool) -> None
        self._accel_g = accel_g
        self._gyro_dps = gyro_dps
        self._mag_ut = mag_ut
        self._rtc_time_fn = rtc_time_fn or (lambda: datetime.now(timezone.utc))
        self._pps_available = pps_available
        self._last_pps_ns = None  # type: Optional[int]

    def set_motion(self, accel_g, gyro_dps=(0.0, 0.0, 0.0)):
        # type: (Tuple[float, float, float], Tuple[float, float, float]) -> None
        self._accel_g = accel_g
        self._gyro_dps = gyro_dps

    def read_imu(self):
        # type: () -> IMUSample
        return IMUSample(
            accel_g=self._accel_g,
            gyro_dps=self._gyro_dps,
            mag_ut=self._mag_ut,
            sampled_monotonic_ns=monotonic_ns(),
        )

    def read_rtc_utc(self):
        # type: () -> datetime
        return self._rtc_time_fn()

    def trigger_pps(self):
        # type: () -> int
        ts = monotonic_ns()
        self._last_pps_ns = ts
        return ts

    def get_last_pps_monotonic_ns(self):
        # type: () -> Optional[int]
        return self._last_pps_ns


class HATSensorsManager(object):
    """High-level injectable coordinator for HAT IMU, RTC, and 1PPS signals."""

    def __init__(
        self,
        mode="mock",
        spi_bus=0,
        spi_chip_select=0,
        i2c_bus=1,
        pps_pin=PPS_PHYSICAL_PIN,
        enable_magnetometer=False,
        mock_provider=None,
        spi_factory=None,
        smbus_factory=None,
        gpio_module=None,
    ):
        # type: (str, int, int, int, int, bool, Optional[MockHATProvider], Optional[Callable[[], Any]], Optional[Callable[[int], Any]], Any) -> None
        self.mode = mode
        self.spi_bus = spi_bus
        self.spi_chip_select = spi_chip_select
        self.i2c_bus = i2c_bus
        self.pps_pin = pps_pin
        self.enable_magnetometer = enable_magnetometer
        self._mock = mock_provider or MockHATProvider()
        self._spi_factory = spi_factory
        self._smbus_factory = smbus_factory
        self._gpio_module = gpio_module

        self._spi = None  # type: Any
        self._imu = None  # type: Optional[ISM330DHCX]
        self._bus = None  # type: Any
        self._rtc = None  # type: Optional[DS3231RTC]
        self._pps_active = False
        self._last_pps_monotonic_ns = None  # type: Optional[int]
        self._started = False

    def start(self):
        # type: () -> None
        if self._started:
            return
        if self.mode in ("mock", "disabled"):
            self._started = True
            return

        # Hardware mode with lazy imports
        try:
            if self._spi_factory is not None:
                spi = self._spi_factory()
            else:
                import spidev  # type: ignore

                spi = spidev.SpiDev()
                spi.open(self.spi_bus, self.spi_chip_select)
                spi.mode = 3
                spi.max_speed_hz = 1000000
            self._spi = spi
            self._imu = ISM330DHCX(spi)
            self._imu.initialize()
            if self.enable_magnetometer:
                self._imu.initialize_magnetometer()
        except Exception as exc:
            logger.warning("IMU initialization failed (%s); IMU unavailable", exc)
            self._imu = None

        try:
            if self._smbus_factory is not None:
                bus = self._smbus_factory(self.i2c_bus)
            else:
                from smbus2 import SMBus  # type: ignore

                bus = SMBus(self.i2c_bus)
            self._bus = bus
            self._rtc = DS3231RTC(bus)
        except Exception as exc:
            logger.warning("DS3231 RTC initialization failed (%s); RTC unavailable", exc)
            self._rtc = None

        try:
            gpio = self._gpio_module
            if gpio is None:
                import Jetson.GPIO as gpio  # type: ignore
            gpio.setmode(gpio.BOARD)
            gpio.setup(self.pps_pin, gpio.IN)
            gpio.add_event_detect(self.pps_pin, gpio.RISING, callback=self._on_pps_edge)
            self._gpio_module = gpio
            self._pps_active = True
        except Exception as exc:
            logger.warning("PPS GPIO initialization failed (%s); PPS unavailable", exc)
            self._pps_active = False

        self._started = True

    def _on_pps_edge(self, _channel):
        # type: (Any) -> None
        self._last_pps_monotonic_ns = monotonic_ns()

    def read_imu(self):
        # type: () -> Optional[IMUSample]
        if self.mode == "disabled":
            return None
        if self.mode == "mock":
            try:
                return self._mock.read_imu()
            except Exception as exc:
                logger.warning("Mock IMU read failed: %s", exc)
                return None
        if self._imu is None:
            return None
        try:
            accel, gyro = self._imu.read_motion()
            mag = None
            if self.enable_magnetometer:
                try:
                    mag = self._imu.read_magnetic_field()
                except Exception:
                    mag = None
            return IMUSample(
                accel_g=accel,
                gyro_dps=gyro,
                mag_ut=mag,
                sampled_monotonic_ns=monotonic_ns(),
            )
        except Exception as exc:
            logger.warning("ISM330DHCX IMU read failed: %s", exc)
            return None

    def read_rtc_utc(self):
        # type: () -> Optional[datetime]
        if self.mode == "disabled":
            return None
        if self.mode == "mock":
            return self._mock.read_rtc_utc()
        if self._rtc is None:
            return None
        try:
            return self._rtc.read_utc()
        except Exception as exc:
            logger.warning("DS3231 RTC read failed: %s", exc)
            return None

    def get_last_pps_monotonic_ns(self):
        # type: () -> Optional[int]
        if self.mode == "disabled":
            return None
        if self.mode == "mock":
            return self._mock.get_last_pps_monotonic_ns()
        return self._last_pps_monotonic_ns

    def stop(self):
        # type: () -> None
        if self._pps_active and self._gpio_module is not None:
            try:
                self._gpio_module.cleanup(self.pps_pin)
            except Exception:
                pass
            self._pps_active = False
        if self._spi is not None:
            try:
                self._spi.close()
            except Exception:
                pass
            self._spi = None
        if self._bus is not None:
            try:
                self._bus.close()
            except Exception:
                pass
            self._bus = None
        self._started = False
