#!/usr/bin/env python3
"""
RTQI RPi5 HAT+ Rev2 (2-Layer) — Software Proof of Concept (POC) & Hardware Bring-Up Tool.

Upgraded from audit:
  - DS3231 RTC check detects kernel `ds3231` binding (/sys/class/rtc/rtc*) and reads via
    hwclock / sysfs without crashing with EBUSY on /dev/i2c-1; falls back to smbus2 only
    when no kernel driver owns 0x68!
  - Explicitly verifies RPi5 RP1 UART0 node (/dev/ttyAMA0) and reminds about dtparam=uart0=on.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def nmea_checksum_valid(sentence: str) -> bool:
    s = sentence.strip()
    if not s.startswith("$") or "*" not in s:
        return False
    body, chk = s[1:].split("*", 1)
    calc = 0
    for ch in body:
        calc ^= ord(ch)
    try:
        return calc == int(chk[:2], 16)
    except ValueError:
        return False


def parse_gga(sentence: str) -> dict:
    if not nmea_checksum_valid(sentence):
        raise ValueError("Invalid NMEA checksum")
    parts = sentence.strip().split("*")[0].split(",")
    if not parts[0].endswith("GGA"):
        raise ValueError("Not a GGA sentence")
    lat_raw, lat_ns, lon_raw, lon_ew = parts[2], parts[3], parts[4], parts[5]

    def dm_to_deg(dm: str, hemi: str) -> float:
        if not dm:
            return 0.0
        dot = dm.index(".")
        deg = float(dm[:dot - 2])
        mins = float(dm[dot - 2:])
        val = deg + mins / 60.0
        return -val if hemi in ("S", "W") else val

    return {
        "utc": parts[1],
        "lat_deg": round(dm_to_deg(lat_raw, lat_ns), 6),
        "lon_deg": round(dm_to_deg(lon_raw, lon_ew), 6),
        "fix_quality": int(parts[6] or 0),
        "sats_used": int(parts[7] or 0),
        "hdop": float(parts[8] or 0.0),
        "alt_m": float(parts[9] or 0.0),
    }


def decode_ds3231_bcd(regs: list[int]) -> dict:
    def bcd(b: int) -> int:
        return ((b >> 4) & 0x0F) * 10 + (b & 0x0F)

    sec = bcd(regs[0] & 0x7F)
    minute = bcd(regs[1] & 0x7F)
    hour = bcd(regs[2] & 0x3F)
    day = bcd(regs[4] & 0x3F)
    month = bcd(regs[5] & 0x1F)
    year = 2000 + bcd(regs[6])
    return {"utc_iso": f"{year:04d}-{month:02d}-{day:02d}T{hour:02d}:{minute:02d}:{sec:02d}Z"}


def run_simulation_poc() -> dict:
    report = {
        "mode": "simulation",
        "platform": "Raspberry Pi 5 (BCM2712 / RP1) + RTQI RPi5 HAT+ Rev2 (2-Layer)",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "checks": [],
    }

    report["checks"].append({
        "subsystem": "HAT+ ID EEPROM (U12 CAT24C32)",
        "bus": "ID_SD (GPIO0, Pin 27) & ID_SC (GPIO1, Pin 28) @ 0x50",
        "wp_protection": "R31=10k pull-up HIGH=Protected; short J7 to GND ONLY to flash",
        "status": "PASS",
    })

    sample_rtc_regs = [0x45, 0x30, 0x14, 0x05, 0x25, 0x12, 0x26]
    decoded = decode_ds3231_bcd(sample_rtc_regs)
    assert decoded["utc_iso"] == "2026-12-25T14:30:45Z"
    report["checks"].append({
        "subsystem": "DS3231 RTC (U4)",
        "bus": "I2C1 (GPIO2/GPIO3, Pins 3/5) — R9/R10 DNP (RPi5 onboard 1.8k)",
        "address": "0x68",
        "decoded_sample": decoded["utc_iso"],
        "status": "PASS",
    })

    who_am_i_imu, who_am_i_mag = 0x6B, 0x40
    g_mag = math.sqrt(0.012**2 + (-0.008)**2 + 0.999**2)
    assert 0.95 <= g_mag <= 1.05
    report["checks"].append({
        "subsystem": "ISM330DHCX IMU (U2) + IIS2MDC Mag (U3)",
        "bus": "SPI0 (/dev/spidev0.0, Pins 19/21/23/24) + SHUB I2C (0x1E)",
        "imu_who_am_i": hex(who_am_i_imu),
        "mag_who_am_i": hex(who_am_i_mag),
        "gravity_norm_g": round(g_mag, 4),
        "status": "PASS",
    })

    body = "GNGGA,091234.00,1333.3360,N,08001.6080,E,1,14,0.72,18.4,M,-89.1,M,,"
    chk = 0
    for ch in body:
        chk ^= ord(ch)
    parsed = parse_gga(f"${body}*{chk:02X}")
    assert parsed["fix_quality"] == 1 and parsed["sats_used"] == 14
    report["checks"].append({
        "subsystem": "NEO-F10N Dual-Band GNSS (U1)",
        "bus": "RP1 UART0 (/dev/ttyAMA0 via dtparam=uart0=on, Pins 8/10) @ 38400 8N1",
        "parsed_fix": parsed,
        "status": "PASS",
    })

    pps_edges_s = [0.000, 1.000, 2.000, 3.000, 4.000]
    deltas = [round(pps_edges_s[i+1] - pps_edges_s[i], 6) for i in range(len(pps_edges_s) - 1)]
    assert all(abs(d - 1.0) < 0.001 for d in deltas)
    report["checks"].append({
        "subsystem": "GNSS 1PPS (/dev/pps0)",
        "bus": "GPIO12 (Pin 32) -> pps-gpio DT overlay",
        "edge_intervals_s": deltas,
        "status": "PASS",
    })

    report["overall"] = "PASS"
    return report


def run_hardware_poc() -> dict:
    """Real Raspberry Pi 5 hardware bring-up check (driver-safe for DS3231!)."""
    results = {"mode": "hardware", "checks": []}

    # 1. DS3231 RTC — check kernel /sys/class/rtc binding FIRST to avoid EBUSY!
    rtc_dev = None
    for name_file in sorted(Path("/sys/class/rtc").glob("rtc*/name")):
        try:
            txt = name_file.read_text(encoding="utf-8").strip().lower()
            if "ds3231" in txt or "ds1307" in txt:
                rtc_dev = f"/dev/{name_file.parent.name}"
                break
        except OSError:
            pass

    if rtc_dev:
        proc = subprocess.run(["hwclock", "-r", "-f", rtc_dev], capture_output=True, text=True)
        results["checks"].append({
            "subsystem": "DS3231 RTC (kernel-bound)",
            "device": rtc_dev,
            "status": "PASS" if proc.returncode == 0 else "FAIL",
            "reading": proc.stdout.strip() or proc.stderr.strip(),
        })
    else:
        try:
            import smbus2  # type: ignore
            with smbus2.SMBus(1) as bus:
                regs = bus.read_i2c_block_data(0x68, 0x00, 7)
            results["checks"].append({"subsystem": "DS3231 RTC (raw I2C)", "status": "PASS", "data": decode_ds3231_bcd(regs)})
        except Exception as exc:
            results["checks"].append({"subsystem": "DS3231 RTC", "status": "FAIL", "error": str(exc)})

    # 2. ISM330DHCX WHO_AM_I over SPI0
    try:
        import spidev  # type: ignore
        spi = spidev.SpiDev()
        spi.open(0, 0)
        spi.max_speed_hz = 1_000_000
        resp = spi.xfer2([0x8F, 0x00])
        spi.close()
        who = resp[1]
        results["checks"].append({"subsystem": "ISM330DHCX IMU", "status": "PASS" if who == 0x6B else "FAIL", "who_am_i": hex(who)})
    except Exception as exc:
        results["checks"].append({"subsystem": "ISM330DHCX IMU", "status": "FAIL", "error": str(exc)})

    # 3. NEO-F10N UART0 (/dev/ttyAMA0 via dtparam=uart0=on)
    try:
        import serial  # type: ignore
        with serial.Serial("/dev/ttyAMA0", 38400, timeout=3.0) as ser:
            line = ser.readline().decode("ascii", errors="ignore").strip()
        results["checks"].append({"subsystem": "NEO-F10N GNSS", "status": "PASS" if line.startswith("$") else "WARN", "sample": line})
    except Exception as exc:
        results["checks"].append({
            "subsystem": "NEO-F10N GNSS",
            "status": "FAIL",
            "error": str(exc),
            "hint": "Ensure dtparam=uart0=on is set in /boot/firmware/config.txt on Raspberry Pi 5!",
        })

    return results


def main():
    parser = argparse.ArgumentParser(description="RTQI RPi5 HAT+ Rev2 POC")
    parser.add_argument("--hardware", action="store_true", help="Run against real Raspberry Pi 5 hardware")
    args = parser.parse_args()
    out = run_hardware_poc() if args.hardware else run_simulation_poc()
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
