#!/usr/bin/env python3
"""RTQI Rev2_Prod peripheral examples for Linux on the Jetson Nano B01."""

import argparse
from datetime import datetime, timezone
import math
from queue import Empty, Queue
import struct
import sys
import time


class ISM330DHCX:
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

    # The following registers share addresses with the main bank.
    HUB_OUTPUT = 0x02
    MASTER_CONFIG = 0x14
    SLV0_ADD = 0x15
    SLV0_SUBADD = 0x16
    SLV0_CONFIG = 0x17
    DATAWRITE_SLV0 = 0x21
    MAG_ADDRESS = 0x1E

    def __init__(self, spi):
        self.spi = spi

    def read(self, register, count=1):
        return bytes(self.spi.xfer2([register | 0x80] + [0] * count)[1:])

    def write(self, register, value):
        self.spi.xfer2([register, value])

    def wait_bits(self, register, mask, expected, description, timeout=0.5):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            value = self.read(register)[0]
            if value & mask == expected:
                return value
            time.sleep(0.001)
        raise TimeoutError("Timed out waiting for {}".format(description))

    def select_hub_bank(self, enabled):
        self.write(self.FUNC_CFG_ACCESS, 0x40 if enabled else 0x00)

    def initialize(self):
        self.select_hub_bank(False)
        chip_id = self.read(self.WHO_AM_I)[0]
        if chip_id != 0x6B:
            raise RuntimeError("ISM330DHCX WHO_AM_I = 0x{:02X}, expected 0x6B".format(chip_id))

        # Stop any hub operation left running by an earlier session before SW_RESET.
        self.select_hub_bank(True)
        self.write(self.MASTER_CONFIG, 0x00)
        time.sleep(0.001)  # ST requires at least 300 us after disabling the master.
        self.select_hub_bank(False)
        self.write(self.CTRL3_C, 0x01)
        self.wait_bits(self.CTRL3_C, 0x01, 0, "IMU software reset")
        self.write(self.CTRL4_C, self.read(self.CTRL4_C)[0] | 0x04)  # Disable host I2C.
        self.write(self.CTRL9_XL, self.read(self.CTRL9_XL)[0] | 0x02)  # DEVICE_CONF.
        self.write(self.CTRL3_C, 0x44)  # Block data update and address increment.
        self.write(self.CTRL1_XL, 0x40)  # 104 Hz, ±2 g.
        self.write(self.CTRL2_G, 0x40)  # 104 Hz, ±250 degrees/s.

    def magnetometer_transfer(self, register, count=0, value=0):
        """Perform an IIS2MDC register access through sensor-hub slave 0."""
        self.select_hub_bank(True)
        try:
            read_bit = int(count > 0)
            self.write(self.SLV0_ADD, (self.MAG_ADDRESS << 1) | read_bit)
            self.write(self.SLV0_SUBADD, register | 0x80 if count > 1 else register)
            self.write(self.SLV0_CONFIG, count)
            if not count:
                self.write(self.DATAWRITE_SLV0, value)
            try:
                # WRITE_ONCE + MASTER_ON. The HAT has external hub pull-ups.
                self.write(self.MASTER_CONFIG, 0x44)
                self.select_hub_bank(False)
                if count:
                    self.read(self.OUTX_L_A, 6)  # Clear XLDA without leaving a BDU pair half read.
                    self.wait_bits(self.STATUS_REG, 0x01, 0x01, "accelerometer data-ready")
                complete = 0x01 if count else 0x80  # ENDOP or WR_ONCE_DONE.
                status = self.wait_bits(self.STATUS_MASTER_MAINPAGE, complete, complete,
                                        "IIS2MDC sensor-hub transfer")
                if status & 0x08:
                    raise RuntimeError("IIS2MDC did not acknowledge at sensor-hub address 0x1E")
            finally:
                self.select_hub_bank(True)
                self.write(self.MASTER_CONFIG, 0x00)
                time.sleep(0.001)
            if count:
                return self.read(self.HUB_OUTPUT, count)
        finally:
            self.select_hub_bank(False)

    def initialize_magnetometer(self):
        chip_id = self.magnetometer_transfer(0x4F, count=1)[0]
        if chip_id != 0x40:
            raise RuntimeError("IIS2MDC WHO_AM_I = 0x{:02X}, expected 0x40".format(chip_id))
        self.magnetometer_transfer(0x62, value=0x10)  # BDU, leave I2C enabled.
        self.magnetometer_transfer(0x60, value=0x84)  # Temp compensation, continuous 20 Hz.
        time.sleep(0.1)

    def read_motion(self):
        self.wait_bits(self.STATUS_REG, 0x03, 0x03, "accelerometer and gyroscope data-ready")
        channels = struct.unpack("<6h", self.read(self.OUTX_L_G, 12))
        gyro = tuple(raw * 0.00875 for raw in channels[:3])
        accel = tuple(raw * 0.000061 for raw in channels[3:])
        return accel, gyro

    def read_magnetic_field(self):
        raw_axes = struct.unpack("<3h", self.magnetometer_transfer(0x68, count=6))
        return tuple(raw * 0.15 for raw in raw_axes)


def show_imu(args):
    import spidev

    spi = spidev.SpiDev()
    try:
        spi.open(args.spi_bus, args.chip_select)
        spi.mode = 3
        spi.max_speed_hz = 1000000
        imu = ISM330DHCX(spi)
        imu.initialize()
        if not args.no_mag:
            imu.initialize_magnetometer()
        for index in range(args.count):
            accel, gyro = imu.read_motion()
            line = "accel [g] ({:.4f}, {:.4f}, {:.4f})".format(*accel)
            line += "  gyro [deg/s] ({:.3f}, {:.3f}, {:.3f})".format(*gyro)
            if not args.no_mag:
                line += "  mag [uT] ({:.2f}, {:.2f}, {:.2f})".format(*imu.read_magnetic_field())
            print(line)
            if index + 1 < args.count:
                time.sleep(0.1)
    finally:
        spi.close()


RTC_ADDRESS = 0x68
RTC_STATUS = 0x0F
RTC_OSF = 0x80


def from_bcd(value):
    high, low = value >> 4, value & 0x0F
    if high > 9 or low > 9:
        raise ValueError("Invalid DS3231 BCD byte 0x{:02X}".format(value))
    return high * 10 + low


def to_bcd(value):
    return (value // 10 << 4) | (value % 10)


def read_rtc(bus):
    data = bus.read_i2c_block_data(RTC_ADDRESS, 0x00, 7)
    hours = from_bcd(data[2] & 0x1F if data[2] & 0x40 else data[2] & 0x3F)
    if data[2] & 0x40:  # Convert 12-hour mode to 24-hour time.
        hours = hours % 12 + (12 if data[2] & 0x20 else 0)
    year = 2000 + from_bcd(data[6]) + (100 if data[5] & 0x80 else 0)
    return datetime(year, from_bcd(data[5] & 0x1F), from_bcd(data[4] & 0x3F),
                    hours, from_bcd(data[1] & 0x7F), from_bcd(data[0] & 0x7F),
                    tzinfo=timezone.utc)


def set_rtc(bus, now):
    if not 2000 <= now.year <= 2099:
        raise ValueError("RTC example supports setting years 2000–2099")
    # Clear EOSC so the oscillator can run when the board is on backup power.
    control = bus.read_byte_data(RTC_ADDRESS, 0x0E)
    bus.write_byte_data(RTC_ADDRESS, 0x0E, control & 0x7F)
    fields = (now.second, now.minute, now.hour, now.isoweekday(),
              now.day, now.month, now.year - 2000)
    bus.write_i2c_block_data(RTC_ADDRESS, 0x00, [to_bcd(field) for field in fields])
    status = bus.read_byte_data(RTC_ADDRESS, RTC_STATUS)
    # Clear OSF, preserve EN32kHz and leave the clear-on-zero alarm flags alone.
    bus.write_byte_data(RTC_ADDRESS, RTC_STATUS, (status & 0x08) | 0x03)


def show_rtc(args):
    from smbus2 import SMBus

    with SMBus(args.i2c_bus) as bus:
        if args.command == "rtc-set":
            set_rtc(bus, datetime.now(timezone.utc).replace(microsecond=0))
        status = bus.read_byte_data(RTC_ADDRESS, RTC_STATUS)
        if status & RTC_OSF:
            raise RuntimeError("DS3231 oscillator-stop flag is set. Set the RTC from trusted UTC.")
        print("RTC UTC: {}".format(read_rtc(bus).isoformat()))
        temperature = bytes(bus.read_i2c_block_data(RTC_ADDRESS, 0x11, 2))
        quarter_degrees = struct.unpack(">h", temperature)[0] >> 6
        print("RTC internal temperature: {:.2f} C".format(quarter_degrees / 4))


def nmea_fields(sentence):
    if not sentence.startswith("$"):
        return None
    body, marker, checksum = sentence[1:].partition("*")
    if not marker or len(checksum) != 2:
        return None
    calculated = 0
    for character in body:
        calculated ^= ord(character)
    if "{:02X}".format(calculated) != checksum.upper():
        return None
    return body.split(",")


def coordinate(value, hemisphere, positive, negative, limit):
    whole = value.split(".", 1)[0]
    degrees_width = len(str(limit))
    if len(whole) != degrees_width + 2 or not whole.isdigit():
        raise ValueError("Invalid NMEA coordinate")
    degrees = int(value[:degrees_width])
    minutes = float(value[degrees_width:])
    decimal = degrees + minutes / 60
    if hemisphere not in (positive, negative) or not 0 <= minutes < 60 or decimal > limit:
        raise ValueError("Invalid NMEA coordinate")
    return -decimal if hemisphere == negative else decimal


def format_gga(fields):
    if len(fields) < 10 or not fields[0].endswith("GGA"):
        return None
    try:
        fix_quality = int(fields[6])
        satellites = int(fields[7] or 0)
        if fix_quality == 0:
            return "UTC {}  no fix  satellites used {}".format(fields[1] or "unavailable", satellites)
        lat = coordinate(fields[2], fields[3], "N", "S", 90)
        lon = coordinate(fields[4], fields[5], "E", "W", 180)
    except ValueError:
        return None
    altitude = "{} m".format(fields[9]) if fields[9] else "unavailable"
    return "UTC {}  lat {:.7f}  lon {:.7f}  altitude {}  quality {}  satellites used {}".format(
        fields[1], lat, lon, altitude, fix_quality, satellites)


def show_gnss(args):
    import serial

    with serial.Serial(args.port, baudrate=args.baud, timeout=0.25,
                       bytesize=serial.EIGHTBITS, parity=serial.PARITY_NONE,
                       stopbits=serial.STOPBITS_ONE, rtscts=False) as port:
        deadline = time.monotonic() + args.timeout
        received = 0
        while received < args.count and time.monotonic() < deadline:
            raw = port.read_until(size=256)
            try:
                sentence = raw.decode("ascii").strip()
            except UnicodeDecodeError:
                continue
            fields = nmea_fields(sentence)
            if fields is None:
                continue
            line = sentence if args.raw else format_gga(fields)
            if line is not None:
                print(line)
                received += 1
        if received < args.count:
            raise TimeoutError("Received {} of {} requested {} sentences in {} s".format(
                received, args.count, "NMEA" if args.raw else "GGA", args.timeout))


def show_pps(args):
    import Jetson.GPIO as GPIO

    pps_pin = 32
    pulses = Queue()

    def record_edge(_channel):
        pulses.put((time.monotonic(), datetime.now(timezone.utc)))

    GPIO.setmode(GPIO.BOARD)
    GPIO.setup(pps_pin, GPIO.IN)
    try:
        GPIO.add_event_detect(pps_pin, GPIO.RISING, callback=record_edge)
        previous = None
        for _ in range(args.count):
            try:
                timestamp, utc = pulses.get(timeout=args.timeout)
            except Empty:
                raise TimeoutError("No GNSS PPS rising edge on physical pin 32 within {} s".format(args.timeout))
            interval = "" if previous is None else "  interval {:.6f} s".format(timestamp - previous)
            print("PPS observed at {}{}".format(utc.isoformat(), interval), flush=True)
            previous = timestamp
    finally:
        GPIO.cleanup(pps_pin)


def positive_int(value):
    parsed = int(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return parsed


def positive_seconds(value):
    parsed = float(value)
    if not math.isfinite(parsed) or parsed <= 0:
        raise argparse.ArgumentTypeError("expected a positive, finite timeout in seconds")
    return parsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command")

    imu = commands.add_parser("imu", help="read acceleration, angular rate, and magnetic field")
    imu.add_argument("--spi-bus", type=int, default=0)
    imu.add_argument("--chip-select", type=int, default=0)
    imu.add_argument("--count", type=positive_int, default=10)
    imu.add_argument("--no-mag", action="store_true", help="test the accelerometer and gyro only")
    imu.set_defaults(run=show_imu)

    for command, description in (("rtc", "read the clock and its temperature"),
                                 ("rtc-set", "write the Jetson's current UTC to the RTC")):
        rtc = commands.add_parser(command, help=description)
        rtc.add_argument("--i2c-bus", type=int, default=1)
        rtc.set_defaults(run=show_rtc)

    gnss = commands.add_parser("gnss", help="read checksum-verified NMEA from the UART")
    gnss.add_argument("--port", default="/dev/ttyTHS1")
    gnss.add_argument("--baud", type=positive_int, default=38400)
    gnss.add_argument("--count", type=positive_int, default=5)
    gnss.add_argument("--timeout", type=positive_seconds, default=30.0, help="total deadline in seconds")
    gnss.add_argument("--raw", action="store_true", help="print all valid NMEA sentences")
    gnss.set_defaults(run=show_gnss)

    pps = commands.add_parser("pps", help="observe GNSS rising edges on physical pin 32")
    pps.add_argument("--count", type=positive_int, default=5)
    pps.add_argument("--timeout", type=positive_seconds, default=10.0, help="seconds to wait per edge")
    pps.set_defaults(run=show_pps)

    args = parser.parse_args()
    if args.command is None:
        parser.error("choose a command")
    try:
        args.run(args)
    except (ImportError, OSError, RuntimeError, ValueError) as error:
        parser.exit(1, "{}: {}\n".format(args.command, error))
    except KeyboardInterrupt:
        parser.exit(130, "Interrupted\n")


if __name__ == "__main__":
    main()
