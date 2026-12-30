#!/usr/bin/env python3
"""
RTQI RPi5 HAT V4 (Ultra-Simple, Cost-Optimized, Non-Isolated 2-Layer PCB)
Single Source of Truth: Board geometry, zones, power modes, components,
footprints, pads, nets, routing geometry, essential test points, and pricing.

Key Changes vs V3 (per user requirements):
  - ZERO galvanic isolation: removes ISO7742, ISO7763, JP2, 2.5mm moat, split GND.
    Single solid GND plane on B.Cu + direct 3.3V RP1 connection via 100R series protection.
  - Ultra-simple power tree:
      * 11-24V generic green screw terminal (WJ500V-5.08-2P, Rs 11 vs Phoenix Rs 214)
      * Simple P-MOSFET reverse polarity (AOD409 -60V + BZX84-C12 Zener, vs LM74700+SQJA60EP)
      * Low-cost 40V/5A sync buck AP64501SP-13 (SO-8EP, ~Rs 135 vs LM76005 Rs 567) + FXL0630-4R7-M (Rs 13)
      * 3.3V 600mA LDO AP2112K-3.3TRG1 (~Rs 10 vs LM76003+L3 buck ~Rs 530!)
      * 1x 2x2 shunt JP1 (OPEN = RPi5 USB-C powers HAT; CLOSED = Battery powers RPi5+HAT)
  - Sensors: KEPT NEO-F10N-01B (L1/L5 + 1PPS) & ISM330DHCXTR (6-axis IMU).
             DROPPED IIS2MDC magnetometer (unused by default in hat_sensors.py), TPS22917 load switches,
             and JP_G / JP_I enable jumpers.
  - Standard RPi5 65.0 x 56.0 mm outline (down from 85x64 mm, -33% area!), 1 oz Cu + Lead-Free HASL
    baseline (ENIG optional upgrade).
  - Exact 1 oz Cu 50-Ohm CPWG RF feed: W=0.95 mm, S=0.25 mm -> 50.24 Ohm (VSWR = 1.005:1!).
  - Clean FPC slot (41.0, 49.0, 16.0, 3.0) with full clearance from H4 M2.5 mounting hole (61.5, 52.5)!
  - 14 essential labeled 1.5mm SMD test pads (down from 60 TPs + 3 DuPont tap headers).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# =============================================================================
# BOARD MECHANICAL CONSTANTS (KiCad board-local coords: origin top-left (0,0), Y down)
# =============================================================================
BOARD_OX = 100.0
BOARD_OY = 100.0
BOARD_W = 65.0
BOARD_H = 56.0
BOARD_T = 1.60
BOARD_R = 3.0
FX_USD_INR = 92.90

# 1 oz Cu (H=1.53 mm, t=0.035 mm, er=4.4) -> Z0 = 50.24 Ohm!
RF_CPWG_W = 0.95
RF_CPWG_S = 0.25

MOUNTING_HOLES: list[tuple[float, float, float]] = [
    (3.5, 3.5, 2.75),
    (61.5, 3.5, 2.75),
    (3.5, 52.5, 2.75),
    (61.5, 52.5, 2.75),
]
TOOLING_MARKS: list[tuple[float, float, float]] = [
    (62.2, 34.0, 1.0),
    (62.2, 47.0, 1.0),
]
# Fixed vs legacy 45..62 slot that clipped H4 at (61.5, 52.5)! Now 4.5 mm clear of H4 center!
FPC_SLOT = (41.0, 49.0, 16.0, 3.0)

# Functional Zones (for F.SilkS boxes & diagrams — single unified GND!)
ZONES: dict[str, dict[str, Any]] = {
    "HOST": {
        "rect": (1.0, 0.8, 64.0, 12.6),
        "title": "ZONE A: RPI5 40-PIN, F2/D2, JP1 & 100R PROTECTION",
        "color": "#1E6091",
    },
    "PWR_IN": {
        "rect": (35.5, 13.4, 64.0, 32.8),
        "title": "ZONE B: 11-24V IN & P-MOSFET SAFETY",
        "color": "#B54A1B",
    },
    "BUCK": {
        "rect": (29.2, 33.4, 64.0, 48.2),
        "title": "ZONE C: 5.1V/5A BUCK + 3.3V LDO",
        "color": "#9E2A2B",
    },
    "GNSS": {
        "rect": (1.0, 13.4, 34.4, 35.6),
        "title": "ZONE D1: GNSS + 1PPS (NEO-F10N, 50Ω CPWG)",
        "color": "#1B7A4B",
    },
    "IMU": {
        "rect": (1.0, 36.4, 28.4, 54.8),
        "title": "ZONE D2: IMU (ISM330DHCX) & TEST PADS",
        "color": "#5B3E96",
    },
}

# =============================================================================
# RASPBERRY PI 5 40-PIN HEADER MAP (J6, 2x20, B.Cu mount, 20 mm stacking)
# Direct 3.3 V RP1 connection (NO isolators, NO HAT+ EEPROM — config.txt overlay)
# =============================================================================
J6_PINOUT: dict[int, tuple[str, str, str]] = {
    1:  ("NC",          "3V3",              "Unused (V4 powers sensors from 5V -> U3 LDO)"),
    2:  ("5V_RPI_RAW",  "5V",               "Host 5V rail -> F2 5A fuse -> 5V_RPI_HDR -> JP1"),
    3:  ("NC",          "GPIO2/I2C1_SDA",   "Spare"),
    4:  ("5V_RPI_RAW",  "5V",               "Host 5V rail -> F2 5A fuse -> 5V_RPI_HDR -> JP1"),
    5:  ("NC",          "GPIO3/I2C1_SCL",   "Spare"),
    6:  ("GND",         "GND",              "Unified system ground plane"),
    7:  ("NC",          "GPIO4",            "Spare"),
    8:  ("H_UART_TX",   "GPIO14/UART0_TX",  "-> R_S1 100R -> GNSS_RX"),
    9:  ("GND",         "GND",              "Unified system ground plane"),
    10: ("H_UART_RX",   "GPIO15/UART0_RX",  "<- R_S2 100R <- GNSS_TX"),
    11: ("NC",          "GPIO17",           "Spare"),
    12: ("NC",          "GPIO18",           "Spare"),
    13: ("NC",          "GPIO27",           "Spare"),
    14: ("GND",         "GND",              "Unified system ground plane"),
    15: ("H_RST_N",     "GPIO22",           "-> R_S4 100R -> GNSS_RST_N"),
    16: ("NC",          "GPIO23",           "Spare"),
    17: ("NC",          "3V3",              "Unused"),
    18: ("NC",          "GPIO24",           "Spare"),
    19: ("H_SPI_MOSI",  "GPIO10/SPI0_MOSI", "-> R_S6 100R -> IMU_MOSI"),
    20: ("GND",         "GND",              "Unified system ground plane"),
    21: ("H_SPI_MISO",  "GPIO9/SPI0_MISO",  "<- R_S7 100R <- IMU_MISO"),
    22: ("NC",          "GPIO25",           "Spare"),
    23: ("H_SPI_SCLK",  "GPIO11/SPI0_SCLK", "-> R_S5 100R -> IMU_SCLK"),
    24: ("H_SPI_CS_N",  "GPIO8/SPI0_CE0",   "-> R_S8 100R -> IMU_CS_N"),
    25: ("GND",         "GND",              "Unified system ground plane"),
    26: ("NC",          "GPIO7/SPI0_CE1",   "Spare"),
    27: ("NC",          "GPIO0/ID_SD",      "Reserved HAT+ ID_SD (NC, no EEPROM)"),
    28: ("NC",          "GPIO1/ID_SC",      "Reserved HAT+ ID_SC (NC, no EEPROM)"),
    29: ("H_INT1",      "GPIO5",            "<- R_S9 100R <- IMU_INT1"),
    30: ("GND",         "GND",              "Unified system ground plane"),
    31: ("H_INT2",      "GPIO6",            "<- R_S10 100R <- IMU_INT2"),
    32: ("H_1PPS",      "GPIO12",           "<- R_S3 100R <- GNSS_1PPS"),
    33: ("NC",          "GPIO13",           "Spare"),
    34: ("GND",         "GND",              "Unified system ground plane"),
    35: ("NC",          "GPIO19",           "Spare"),
    36: ("NC",          "GPIO16",           "Spare"),
    37: ("NC",          "GPIO26",           "Spare"),
    38: ("NC",          "GPIO20",           "Spare"),
    39: ("GND",         "GND",              "Unified system ground plane"),
    40: ("NC",          "GPIO21",           "Spare"),
}

POWER_MODES = [
    {
        "mode": "Mode A — RPi5 USB-C Powers Everything (Bench / Bring-Up Default)",
        "jp1": "OPEN (No shunts)",
        "batt_j1": "DISCONNECTED (or test buck standalone @ TP5!)",
        "rpi_usbc": "ON (Official 5.1V / 5A PD)",
        "notes": "RPi5 5V feeds 5V_RPI_HDR -> U3 AP2112K-3.3 -> 3V3 -> GNSS + IMU. Zero conflict even while testing J1 buck!",
    },
    {
        "mode": "Mode B — 11–24 V Battery Powers RPi5 + HAT (Field / Vehicle)",
        "jp1": "CLOSED (Both shunts on 2x2 JP1)",
        "batt_j1": "11–24 V DC (3S–6S LiPo / 12V / 24V)",
        "rpi_usbc": "DISCONNECTED (DO NOT plug!)",
        "notes": "AP64501 5.10V/5A feeds 5V_RPI_HDR (via JP1 & F2) -> powers RPi5 + U3 LDO -> GNSS + IMU.",
    },
]

# =============================================================================
# VERIFIED 1+ UNIT PRICING (USD) — LCSC, DigiKey, Mouser, India Domestic
# FX = Rs 92.90 / USD (matches RTQI_HW baseline)
# =============================================================================
PRICE_USD: dict[str, tuple[float, float, float, float, str]] = {
    "NEO-F10N-01B":       (13.90, 15.50, 16.22, 18.20, "DigiKey/Mouser 1+ (matches V3)"),
    "ISM330DHCXTR":       (8.60,  9.80,  10.80, 11.50, "DigiKey India ~Rs841 (matches V3)"),
    "AP64501SP-13":       (1.45,  1.10,  1.28,  1.85,  "Web-checked LCSC $1.45 / DK ~$1.10 (SO-8EP)"),
    "FXL0630-4R7-M":      (0.14,  0.38,  0.42,  0.32,  "Web-checked LCSC cjiang $0.08-$0.17 (6A/9A Isat)"),
    "AOD409":             (0.34,  0.65,  0.72,  0.55,  "Web-checked LCSC -60V 40mR TO-252"),
    "BZX84-C12":          (0.015, 0.08,  0.10,  0.06,  "Web-checked LCSC 12V Zener SOT-23"),
    "AP2112K-3.3TRG1":    (0.11,  0.34,  0.38,  0.22,  "Web-checked LCSC 600mA SOT-23-5"),
    "WJ500V-5.08-2P":     (0.12,  0.35,  0.40,  0.24,  "Web-checked LCSC Kangnex 2-pos green"),
    "SSQ-120-02-G-D-EXT": (1.25,  2.80,  3.10,  2.40,  "Generic 20mm elevated 2x20 stacking hdr"),
    "SMCJ26CA":           (0.22,  0.87,  0.98,  0.55,  "Web-checked LCSC generic 1.5kW 26V bi-dir TVS"),
    "SMBJ5.0A":           (0.12,  0.48,  0.55,  0.35,  "5.0V TVS DO-214AA 600W"),
    "045206.3MRL":        (0.52,  0.72,  0.79,  0.98,  "Littelfuse Nano2 6.3A Slo-Blo"),
    "0452005.MRL":        (0.48,  0.68,  0.75,  0.95,  "Littelfuse Nano2 5.0A Slo-Blo"),
    "EEEFK1J470P":        (0.52,  0.72,  0.78,  0.95,  "47uF 63V SMD electrolytic"),
    "GRM32ER71H106KA12L": (0.22,  0.52,  0.58,  0.75,  "10uF 50V X7R 1210"),
    "CL31A226KAHNNNE":    (0.06,  0.22,  0.26,  0.18,  "22uF 25V/16V X5R 1206 bulk MLCC"),
    "GRM21BR61C106KE15L": (0.04,  0.14,  0.16,  0.15,  "10uF 16V X5R 0805"),
    "U.FL-R-SMT-1(10)":   (0.12,  0.40,  0.45,  0.35,  "Hirose U.FL 50R RF jack"),
    "LQG15HS47NJ02J":     (0.05,  0.14,  0.16,  0.20,  "47nH RF bias inductor 0402"),
    "PESD0402-140":       (0.08,  0.24,  0.28,  0.35,  "RF ESD diode 0402"),
    "CRCW080510R0FKEAHP": (0.04,  0.14,  0.16,  0.20,  "10R 1% 0.5W 0805 RF bias"),
    "2N7002KW":           (0.03,  0.12,  0.15,  0.12,  "60V N-MOSFET SOT-323 1PPS LED buf"),
    "61300421121":        (0.18,  0.45,  0.50,  0.30,  "2x2 2.54mm 6A parallel power jumper"),
    "AT0603BRD0761K9L":   (0.06,  0.22,  0.25,  0.25,  "61.9k 0.1% 25ppm 0603 (5.106V FB top)"),
    "AT0603BRD0711K5L":   (0.06,  0.22,  0.25,  0.25,  "11.5k 0.1% 25ppm 0603 (5.106V FB bot)"),
    "LTST-C191KGKT":      (0.04,  0.14,  0.16,  0.12,  "Green 0603 LED"),
    "LTST-C191KFKT":      (0.04,  0.14,  0.16,  0.12,  "Orange 0603 LED"),
    "TP_SMD_1.5MM":       (0.00,  0.00,  0.00,  0.00,  "PCB copper test pad (free on fab)"),
}


def get_price(mpn: str, val: str = "") -> tuple[float, float, float, float, str]:
    if mpn in PRICE_USD:
        return PRICE_USD[mpn]
    v = (val + " " + mpn).lower()
    if "22uf" in v or "22µf" in v:
        return (0.06, 0.22, 0.26, 0.18, "1206 22uF MLCC est.")
    if "10uf" in v or "10µf" in v:
        return (0.04, 0.14, 0.16, 0.15, "0805 10uF MLCC est.")
    if "1uf" in v:
        return (0.02, 0.10, 0.12, 0.10, "0603 1uF MLCC est.")
    if any(k in v for k in ("100nf", "22nf", "10nf", "2.2nf", "1nf", "33pf")):
        return (0.01, 0.08, 0.10, 0.06, "0603 MLCC est.")
    if any(k in v for k in ("0603", "0402", "res")):
        return (0.01, 0.06, 0.08, 0.05, "Thick-film 1% chip resistor est.")
    return (0.08, 0.20, 0.24, 0.20, "Generic passive est.")


@dataclass
class Component:
    ref: str
    value: str
    mpn: str
    mfg: str
    footprint: str
    category: str
    zone: str
    x: float
    y: float
    rot: float = 0.0
    layer: str = "F.Cu"
    w: float = 1.6
    h: float = 0.8
    z_h: float = 0.6
    mat: str = "ic_epoxy"
    desc: str = ""
    populate: str = "POPULATE"
    pads: list[tuple[str, float, float, float, float, str]] = field(default_factory=list)
    tht: bool = False
    drill: float = 0.0
    tp_label: str = ""


def _r_pads(n1: str, n2: str, pitch: float = 1.5, pw: float = 0.75, ph: float = 0.9) -> list:
    return [("1", -pitch / 2, 0.0, pw, ph, n1), ("2", pitch / 2, 0.0, pw, ph, n2)]


def _hdr_2xN(cols: int, nets: list[str], pitch: float = 2.54) -> list:
    pads = []
    x0 = -(cols - 1) * pitch / 2.0
    for c in range(cols):
        px = round(x0 + c * pitch, 3)
        pads.append((str(2 * c + 1), px, -pitch / 2, 1.7, 1.7, nets[2 * c]))
        pads.append((str(2 * c + 2), px, pitch / 2, 1.7, 1.7, nets[2 * c + 1]))
    return pads


def build_components() -> list[Component]:
    comps: list[Component] = []
    add = comps.append

    # =========================================================================
    # ZONE A: HOST / RPI5 40-PIN, F2/D2, JP1 & 100R SERIES PROTECTION (y=0.8..12.6)
    # =========================================================================
    j6_nets = [J6_PINOUT[p][0] for p in range(1, 41)]
    add(Component(
        ref="J6", value="2x20_RPi5_Stacking_20mm", mpn="SSQ-120-02-G-D-EXT", mfg="Generic",
        footprint="RTQI_V4:RPi5_Stacking_2x20_P2.54mm", category="Connector", zone="HOST",
        x=32.5, y=3.5, layer="B.Cu", w=50.8, h=5.08, z_h=12.0, mat="plastic_black",
        desc="40-pin RPi5 female stacking header (B.Cu mount, pair w/ 20mm standoffs)",
        pads=_hdr_2xN(20, j6_nets, 2.54), tht=True, drill=1.0,
    ))
    add(Component(
        ref="F2", value="5A 125V Nano2", mpn="0452005.MRL", mfg="Littelfuse",
        footprint="RTQI_V4:Fuse_Nano2_2410", category="Power", zone="HOST",
        x=10.0, y=9.5, w=6.1, h=2.7, z_h=2.7, mat="ceramic_white",
        desc="RPi5 5V header overcurrent fuse (protects J6 pins 2/4 in BOTH modes)",
        pads=_r_pads("5V_RPI_RAW", "5V_RPI_HDR", 4.8, 1.9, 2.9),
    ))
    add(Component(
        ref="D2", value="SMBJ5.0A", mpn="SMBJ5.0A", mfg="Littelfuse",
        footprint="RTQI_V4:D_SMB_DO214AA", category="Power", zone="HOST",
        x=17.5, y=9.8, w=4.6, h=3.6, z_h=2.2, mat="ic_epoxy",
        desc="600W TVS clamp on 5V_RPI_HDR (clamps surges >6.4V before RPi5)",
        pads=_r_pads("5V_RPI_HDR", "GND", 4.2, 1.8, 2.2),
    ))
    add(Component(
        ref="JP1", value="PWR_LINK (OPEN=USB-C, CLOSE=BATT)", mpn="61300421121", mfg="Wurth Elektronik",
        footprint="RTQI_V4:PinHeader_2x02_P2.54mm_PWR", category="Jumper", zone="HOST",
        x=25.6, y=9.8, w=5.08, h=5.08, z_h=6.0, mat="plastic_blue",
        desc="2x2 parallel 6A power jumper: OPEN=RPi5 USB-C powers HAT; CLOSED=11-24V buck powers RPi5+HAT (NO USB-C!)",
        pads=_hdr_2xN(2, ["5V_RPI_HDR", "5V_RPI_HDR", "5V1_BUCK", "5V1_BUCK"]),
        tht=True, drill=1.0,
    ))

    # Single neat row of 10x 100R RP1 GPIO protection / damping resistors
    # (MOSI/MISO/SCLK ordered to match J6 physical pins 19/21/23 for planar zero-crossing routing!)
    s_res = [
        ("R_S1",  "H_UART_TX",  "GNSS_RX",      31.8, 9.8),
        ("R_S2",  "H_UART_RX",  "GNSS_TX",      34.4, 9.8),
        ("R_S3",  "H_1PPS",     "GNSS_1PPS",    37.0, 9.8),
        ("R_S4",  "H_RST_N",    "GNSS_RST_N",   39.6, 9.8),
        ("R_S5",  "H_SPI_MOSI", "IMU_MOSI",     42.2, 9.8),
        ("R_S6",  "H_SPI_MISO", "IMU_MISO",     44.8, 9.8),
        ("R_S7",  "H_SPI_SCLK", "IMU_SCLK",     47.4, 9.8),
        ("R_S8",  "H_SPI_CS_N", "IMU_CS_N",     50.0, 9.8),
        ("R_S9",  "H_INT1",     "IMU_INT1",     52.6, 9.8),
        ("R_S10", "H_INT2",     "IMU_INT2",     55.2, 9.8),
    ]
    for rref, n1, n2, rx, ry in s_res:
        add(Component(
            ref=rref, value="100R 1% 0603", mpn="RC0603FR-07100RL", mfg="Yageo",
            footprint="RTQI_V4:R_0603", category="Passive", zone="HOST",
            x=rx, y=ry, w=1.6, h=0.8, z_h=0.5, mat="res_body",
            desc="Direct RP1 3.3V GPIO series protection / EMI damping resistor",
            pads=_r_pads(n1, n2),
        ))

    # =========================================================================
    # ZONE B: 11-24V GREEN TERMINAL & SIMPLE P-MOSFET SAFETY (x=35.5..64, y=13.4..32.8)
    # =========================================================================
    add(Component(
        ref="J1", value="11-24V_IN (GREEN)", mpn="WJ500V-5.08-2P", mfg="Kangnex",
        footprint="RTQI_V4:TerminalBlock_5.08mm_2P_Green", category="Connector", zone="PWR_IN",
        x=58.6, y=19.6, w=9.8, h=10.16, z_h=10.0, mat="phoenix_green",
        desc="Budget green 2-pos 5.08mm screw terminal: 11-24V DC Battery Input (15A/300V, 24-12 AWG)",
        pads=[("1", 0.0, -2.54, 2.6, 2.6, "VIN_RAW"), ("2", 0.0, 2.54, 2.6, 2.6, "GND")],
        tht=True, drill=1.3,
    ))
    add(Component(
        ref="F1", value="6.3A Slo-Blo Nano2", mpn="045206.3MRL", mfg="Littelfuse",
        footprint="RTQI_V4:Fuse_Nano2_2410", category="Power", zone="PWR_IN",
        x=49.0, y=16.2, rot=180.0, w=6.1, h=2.7, z_h=2.7, mat="ceramic_white",
        desc="Primary 11-24V input fuse (6.3A time-lag; derated 4.72A @55C > 2.86A max @11V)",
        pads=_r_pads("VIN_RAW", "VIN_FUSED", 4.8, 1.9, 2.9),
    ))
    add(Component(
        ref="D1", value="SMCJ26CA (1.5kW TVS)", mpn="SMCJ26CA", mfg="Generic / Littelfuse",
        footprint="RTQI_V4:D_SMC_DO214AB", category="Power", zone="PWR_IN",
        x=49.0, y=21.8, w=7.9, h=5.9, z_h=2.3, mat="ic_epoxy",
        desc="Bidirectional 26V TVS (Vrwm=26V > 25.2V 6S LiPo; Vc=42.1V < AP64501 45V 400ms & AOD409 60V!)",
        pads=_r_pads("VIN_FUSED", "GND", 6.8, 2.2, 3.2),
    ))
    # Textbook P-MOSFET Reverse-Polarity Protection (D=Input, S=Output, Zener clamps Vgs=-12V!)
    add(Component(
        ref="Q1", value="AOD409 (-60V/26A P-MOS)", mpn="AOD409", mfg="AOS / Slkor",
        footprint="RTQI_V4:TO-252-2_DPAK", category="Power", zone="PWR_IN",
        x=40.4, y=20.0, w=6.5, h=6.2, z_h=2.3, mat="ic_epoxy",
        desc="-60V ~40mOhm P-channel MOSFET reverse polarity block (D=VIN_FUSED, S=VIN_PROT, G=GATE_Q1)",
        pads=[("1", -2.28, 3.2, 1.4, 2.2, "GATE_Q1"),
              ("2", 0.0, -1.3, 5.8, 5.2, "VIN_FUSED"),
              ("3", 2.28, 3.2, 1.4, 2.2, "VIN_PROT")],
    ))
    add(Component(
        ref="D_Z", value="BZX84-C12 (12V Zener)", mpn="BZX84-C12", mfg="Nexperia / Generic",
        footprint="RTQI_V4:SOT-23", category="Power", zone="PWR_IN",
        x=39.4, y=26.6, w=2.9, h=1.4, z_h=1.0, mat="ic_epoxy",
        desc="12V Zener clamp (A=GATE_Q1, K=VIN_PROT) protects Q1 Vgs_max=+/-20V at 24V input!",
        pads=[("1", -0.95, 0.9, 0.6, 0.8, "GATE_Q1"),
              ("2", 0.95, 0.9, 0.6, 0.8, "NC"),
              ("3", 0.0, -0.9, 0.6, 0.8, "VIN_PROT")],
    ))
    add(Component(
        ref="R_G", value="100k 1% 0603", mpn="RC0603FR-07100KL", mfg="Yageo",
        footprint="RTQI_V4:R_0603", category="Passive", zone="PWR_IN",
        x=43.2, y=26.6, w=1.6, h=0.8, z_h=0.5, mat="res_body",
        desc="Q1 gate pull-down to GND (120uA @ 24V -> 1.4mW)",
        pads=_r_pads("GATE_Q1", "GND"),
    ))
    add(Component(
        ref="C_BULK", value="47uF 63V Alum", mpn="EEEFK1J470P", mfg="Panasonic",
        footprint="RTQI_V4:CP_Elec_6.3x7.7", category="Power", zone="PWR_IN",
        x=58.6, y=29.2, w=6.3, h=6.3, z_h=7.7, mat="alum_can",
        desc="Input bulk hold-up & damping electrolytic (63V rated, >2.6x 24V derating)",
        pads=[("1", -2.5, 0.0, 2.6, 1.6, "VIN_PROT"), ("2", 2.5, 0.0, 2.6, 1.6, "GND")],
    ))
    add(Component(ref="D_VIN", value="GREEN 0603 (VIN_OK)", mpn="LTST-C191KGKT", mfg="Lite-On",
        footprint="RTQI_V4:LED_0603", category="LED", zone="PWR_IN", x=48.4, y=28.2, rot=180.0, w=1.6, h=0.8, z_h=0.55,
        mat="led_green", desc="11-24V protected rail active LED", pads=_r_pads("LED_VIN", "GND")))
    add(Component(ref="R_LVIN", value="10k 1% 0603", mpn="RC0603FR-0710KL", mfg="Yageo",
        footprint="RTQI_V4:R_0603", category="Passive", zone="PWR_IN", x=51.4, y=28.2, rot=180.0, w=1.6, h=0.8, z_h=0.5,
        mat="res_body", desc="VIN_OK LED limiter (0.9-2.2mA)", pads=_r_pads("VIN_PROT", "LED_VIN")))

    # =========================================================================
    # ZONE C: SINGLE 5.10V/5A SYNC BUCK (AP64501SP-13) + 3.3V LDO (AP2112K-3.3)
    # =========================================================================
    add(Component(
        ref="U2", value="AP64501SP-13 (5.10V/5A)", mpn="AP64501SP-13", mfg="Diodes Incorporated",
        footprint="RTQI_V4:SO-8EP_3.9x4.9mm_P1.27mm", category="Power", zone="BUCK",
        x=44.2, y=38.6, w=4.9, h=6.0, z_h=1.6, mat="ic_epoxy",
        desc="3.8-40V (45V 400ms), 5A sync buck (45/20 mOhm, 570kHz FSS, SO-8EP, Vref=0.800V)",
        pads=[
            ("1", -1.905,  2.65, 0.65, 1.5, "BOOT_5V"),
            ("2", -0.635,  2.65, 0.65, 1.5, "VIN_PROT"),
            ("3",  0.635,  2.65, 0.65, 1.5, "EN_5V"),
            ("4",  1.905,  2.65, 0.65, 1.5, "SS_5V"),
            ("5",  1.905, -2.65, 0.65, 1.5, "FB_5V"),
            ("6",  0.635, -2.65, 0.65, 1.5, "COMP_5V"),
            ("7", -0.635, -2.65, 0.65, 1.5, "GND"),
            ("8", -1.905, -2.65, 0.65, 1.5, "SW_5V"),
            ("9",  0.0,    0.0,  3.2,  2.4, "GND"),
        ],
    ))
    add(Component(
        ref="L2", value="4.7uH 6A/9AIsat Molded", mpn="FXL0630-4R7-M", mfg="cjiang",
        footprint="RTQI_V4:L_FXL0630_7.0x6.6mm", category="Power", zone="BUCK",
        x=53.0, y=39.2, w=7.0, h=6.6, z_h=3.0, mat="inductor_core",
        desc="Shielded molded inductor (4.7uH, 28mOhm typ DCR, 6A Irms / 9A Isat)",
        pads=[("1", -2.9, 0.0, 2.2, 3.4, "SW_5V"), ("2", 2.9, 0.0, 2.2, 3.4, "5V1_BUCK")],
    ))
    for i, (cx, cy) in enumerate([(37.4, 37.6), (37.4, 41.0)], 1):
        add(Component(ref=f"C_IN{i}", value="10uF 50V X7R 1210", mpn="GRM32ER71H106KA12L", mfg="Murata",
            footprint="RTQI_V4:C_1210", category="Passive", zone="BUCK", x=cx, y=cy, w=3.2, h=2.5, z_h=2.5,
            mat="ceramic_cap", desc="5V buck input MLCC (50V rated)", pads=_r_pads("VIN_PROT", "GND", 2.8, 1.1, 2.5)))
    for i, (cx, cy) in enumerate([(60.6, 36.4), (60.6, 39.4), (60.6, 42.4)], 1):
        add(Component(ref=f"C_O{i}", value="22uF 16V X5R 1206", mpn="CL31A226KAHNNNE", mfg="Samsung",
            footprint="RTQI_V4:C_1206", category="Passive", zone="BUCK", x=cx, y=cy, w=3.2, h=1.6, z_h=1.6,
            mat="ceramic_cap", desc="5.1V buck output MLCC (3x22uF low-cost)", pads=_r_pads("5V1_BUCK", "GND", 2.8, 1.1, 1.7)))
    add(Component(ref="C_BST", value="100nF 50V 0603", mpn="GRM188R71H104KA93D", mfg="Murata",
        footprint="RTQI_V4:C_0603", category="Passive", zone="BUCK", x=48.0, y=38.6, rot=90.0, w=1.6, h=0.8, z_h=0.8,
        mat="ceramic_cap", desc="AP64501 high-side bootstrap cap (BST <-> SW)", pads=_r_pads("BOOT_5V", "SW_5V")))
    for rref, val, mpn, n1, n2, rx, ry, desc in [
        ("R_ENT", "100k 1% 0603",    "RC0603FR-07100KL", "VIN_PROT", "EN_5V",    36.0, 34.8, "EN/UVLO top (V_start=10.26V typ, 10.87V max < 11V!)"),
        ("R_ENB", "13.0k 1% 0603",   "RC0603FR-0713KL",  "EN_5V",    "GND",      38.8, 34.8, "EN/UVLO bot (V_fall=9.47V typ, V_EN@24V=2.76V)"),
        ("R_FBT", "61.9k 0.1% 0603", "AT0603BRD0761K9L", "5V1_BUCK", "FB_5V",    44.4, 34.8, "5.10V FB top (0.1% -> 5.106V nom)"),
        ("R_FBB", "11.5k 0.1% 0603", "AT0603BRD0711K5L", "FB_5V",    "GND",      47.2, 34.8, "5.10V FB bot (0.1% -> Vref=0.800V)"),
        ("R_C",   "15.8k 1% 0603",   "RC0603FR-0715K8L", "COMP_5V",  "COMP_RC",  50.0, 34.8, "AP64501 EVM loop comp resistor"),
        ("R_L5PG","1.5k 1% 0603",    "RC0603FR-071K5L",  "5V1_BUCK", "LED_5PG",  57.6, 45.8, "5.1V ON LED limiter (2.1mA)"),
    ]:
        add(Component(ref=rref, value=val, mpn=mpn, mfg="Yageo", footprint="RTQI_V4:R_0603",
            category="Passive", zone="BUCK", x=rx, y=ry, w=1.6, h=0.8, z_h=0.5, mat="res_body", desc=desc, pads=_r_pads(n1, n2)))
    add(Component(ref="C_SS", value="22nF 16V 0603", mpn="GRM188R71C223KA01D", mfg="Murata",
        footprint="RTQI_V4:C_0603", category="Passive", zone="BUCK", x=41.6, y=34.8, w=1.6, h=0.8, z_h=0.8,
        mat="ceramic_cap", desc="Soft-start cap", pads=_r_pads("SS_5V", "GND")))
    add(Component(ref="C_C", value="2.2nF 50V 0603", mpn="GRM188R71H222KA01D", mfg="Murata",
        footprint="RTQI_V4:C_0603", category="Passive", zone="BUCK", x=52.8, y=34.8, w=1.6, h=0.8, z_h=0.8,
        mat="ceramic_cap", desc="AP64501 EVM loop comp zero cap", pads=_r_pads("COMP_RC", "GND")))
    add(Component(ref="C_P", value="33pF 50V C0G 0603", mpn="GRM1885C1H330JA01D", mfg="Murata",
        footprint="RTQI_V4:C_0603", category="Passive", zone="BUCK", x=55.6, y=34.8, w=1.6, h=0.8, z_h=0.8,
        mat="ceramic_cap", desc="Optional HF noise pole cap on COMP", pads=_r_pads("COMP_5V", "GND")))
    add(Component(ref="D_5V", value="SMBJ5.0A", mpn="SMBJ5.0A", mfg="Littelfuse",
        footprint="RTQI_V4:D_SMB_DO214AA", category="Power", zone="BUCK", x=51.8, y=45.6, w=4.6, h=3.6, z_h=2.2,
        mat="ic_epoxy", desc="5.1V buck output OVP/surge TVS clamp (600W)", pads=_r_pads("5V1_BUCK", "GND", 4.2, 1.8, 2.2)))
    add(Component(ref="D_5PG", value="GREEN 0603 (5V1_OK)", mpn="LTST-C191KGKT", mfg="Lite-On",
        footprint="RTQI_V4:LED_0603", category="LED", zone="BUCK", x=60.6, y=45.8, w=1.6, h=0.8, z_h=0.55,
        mat="led_green", desc="5.1V buck rail active LED", pads=_r_pads("LED_5PG", "GND")))

    # --- 3.3V / 600mA LDO (Replaces V3 LM76003 + L3 + 4x1210 + SMBJ3.3A -> saves ~Rs 513!) ---
    add(Component(
        ref="U3", value="AP2112K-3.3 (600mA LDO)", mpn="AP2112K-3.3TRG1", mfg="Diodes Incorporated",
        footprint="RTQI_V4:SOT-23-5", category="Power", zone="BUCK",
        x=34.4, y=45.4, w=2.9, h=1.6, z_h=1.1, mat="ic_epoxy",
        desc="3.3V/600mA LDO fed from 5V_RPI_HDR (works in BOTH Mode A USB-C & Mode B Battery!)",
        pads=[
            ("1", -0.95, -1.2, 0.6, 0.9, "5V_RPI_HDR"),
            ("2",  0.0,  -1.2, 0.6, 0.9, "GND"),
            ("3",  0.95, -1.2, 0.6, 0.9, "5V_RPI_HDR"),
            ("4",  0.95,  1.2, 0.6, 0.9, "NC"),
            ("5", -0.95,  1.2, 0.6, 0.9, "3V3"),
        ],
    ))
    add(Component(ref="C_LDO1", value="10uF 16V 0805", mpn="GRM21BR61C106KE15L", mfg="Murata",
        footprint="RTQI_V4:C_0805", category="Passive", zone="BUCK", x=31.0, y=44.4, w=2.0, h=1.25, z_h=1.25,
        mat="ceramic_cap", desc="AP2112K input ceramic cap", pads=_r_pads("5V_RPI_HDR", "GND", 1.8, 0.9, 1.3)))
    add(Component(ref="C_LDO2", value="10uF 16V 0805", mpn="GRM21BR61C106KE15L", mfg="Murata",
        footprint="RTQI_V4:C_0805", category="Passive", zone="BUCK", x=31.0, y=46.8, w=2.0, h=1.25, z_h=1.25,
        mat="ceramic_cap", desc="AP2112K output ceramic cap", pads=_r_pads("3V3", "GND", 1.8, 0.9, 1.3)))
    add(Component(ref="D_3V", value="ORANGE 0603 (3V3_OK)", mpn="LTST-C191KFKT", mfg="Lite-On",
        footprint="RTQI_V4:LED_0603", category="LED", zone="BUCK", x=38.2, y=44.8, w=1.6, h=0.8, z_h=0.55,
        mat="led_orange", desc="3.3V sensor rail active LED", pads=_r_pads("LED_3V", "GND")))
    add(Component(ref="R_L3V", value="1k 1% 0603", mpn="RC0603FR-071KL", mfg="Yageo",
        footprint="RTQI_V4:R_0603", category="Passive", zone="BUCK", x=38.2, y=46.8, w=1.6, h=0.8, z_h=0.5,
        mat="res_body", desc="3.3V LED limiter (1.3mA)", pads=_r_pads("3V3", "LED_3V")))

    # =========================================================================
    # ZONE D1: GNSS + 1PPS (NEO-F10N-01B, 1 oz Cu 50.24-Ohm CPWG!)
    # =========================================================================
    gnss_pads = [
        ("1",  -6.1, -6.6, 1.8, 0.8, "NC"),         ("2",  -6.1, -5.5, 1.8, 0.8, "GND"),
        ("3",  -6.1, -4.4, 1.8, 0.8, "GNSS_1PPS"),  ("4",  -6.1, -3.3, 1.8, 0.8, "NC"),
        ("5",  -6.1, -2.2, 1.8, 0.8, "NC"),         ("6",  -6.1, -1.1, 1.8, 0.8, "NC"),
        ("7",  -6.1,  0.0, 1.8, 0.8, "NC"),         ("8",  -6.1,  1.1, 1.8, 0.8, "GNSS_RST_N"),
        ("9",  -6.1,  2.2, 1.8, 0.8, "VCC_RF"),     ("10", -6.1,  3.3, 1.8, 0.8, "GND"),
        ("11", -6.1,  4.4, 1.8, 0.8, "RF_ANT"),     ("12", -6.1,  5.5, 1.8, 0.8, "GND"),
        ("13",  6.1,  5.5, 1.8, 0.8, "GND"),        ("14",  6.1,  4.4, 1.8, 0.8, "NC"),
        ("15",  6.1,  3.3, 1.8, 0.8, "NC"),         ("16",  6.1,  2.2, 1.8, 0.8, "NC"),
        ("17",  6.1,  1.1, 1.8, 0.8, "NC"),         ("18",  6.1,  0.0, 1.8, 0.8, "NC"),
        ("19",  6.1, -1.1, 1.8, 0.8, "NC"),         ("20",  6.1, -2.2, 1.8, 0.8, "GNSS_TX"),
        ("21",  6.1, -3.3, 1.8, 0.8, "GNSS_RX"),    ("22",  6.1, -4.4, 1.8, 0.8, "3V3"),
        ("23",  6.1, -5.5, 1.8, 0.8, "3V3"),        ("24",  6.1, -6.6, 1.8, 0.8, "GND"),
    ]
    add(Component(
        ref="U4", value="NEO-F10N-01B (L1/L5)", mpn="NEO-F10N-01B", mfg="u-blox",
        footprint="RTQI_V4:u-blox_NEO-F10N_LCC24", category="Sensor", zone="GNSS",
        x=18.0, y=24.5, w=12.2, h=16.0, z_h=2.4, mat="gnss_subpcb",
        desc="Dual-band L1/L5 GNSS module (direct 3.3V, 25Hz nav, 1PPS timing)",
        pads=gnss_pads,
    ))
    add(Component(ref="J_RF", value="U.FL 50R L1/L5 ANT", mpn="U.FL-R-SMT-1(10)", mfg="Hirose",
        footprint="RTQI_V4:Hirose_U.FL-R-SMT-1", category="Connector", zone="GNSS",
        x=4.0, y=28.9, w=2.6, h=2.6, z_h=1.25, mat="gold",
        desc="Active L1/L5 GNSS antenna jack (1oz Cu 50.24R CPWG: W=0.95mm, S=0.25mm)",
        pads=[("1", 1.2, 0.0, 1.0, 1.0, "RF_ANT"), ("2", -0.8, -1.2, 1.1, 0.9, "GND"), ("3", -0.8, 1.2, 1.1, 0.9, "GND")]))
    add(Component(ref="D_RF", value="PESD0402-140", mpn="PESD0402-140", mfg="Littelfuse",
        footprint="RTQI_V4:C_0402", category="Passive", zone="GNSS", x=6.8, y=31.0, rot=270.0, w=1.0, h=0.5, z_h=0.5,
        mat="ic_epoxy", desc="Ultra-low-cap RF ESD diode", pads=_r_pads("RF_ANT", "GND", 0.9, 0.5, 0.55)))
    add(Component(ref="L1", value="47nH RF Bias 0402", mpn="LQG15HS47NJ02J", mfg="Murata",
        footprint="RTQI_V4:C_0402", category="Passive", zone="GNSS", x=8.4, y=26.6, rot=90.0, w=1.0, h=0.5, z_h=0.5,
        mat="ceramic_white", desc="Active-antenna bias-T RF choke", pads=_r_pads("RF_ANT", "VCC_RF_FILT", 0.9, 0.5, 0.55)))
    add(Component(ref="R_RF", value="10R 0.5W 0805", mpn="CRCW080510R0FKEAHP", mfg="Vishay Dale",
        footprint="RTQI_V4:R_0805", category="Passive", zone="GNSS", x=6.2, y=24.6, w=2.0, h=1.25, z_h=0.6,
        mat="res_body", desc="Active antenna short limiter (0.5W surge-rated)", pads=_r_pads("VCC_RF", "VCC_RF_FILT", 1.8, 0.9, 1.3)))
    add(Component(ref="C_RF", value="1nF 50V 0603", mpn="CL10B102KB8NNNC", mfg="Samsung",
        footprint="RTQI_V4:C_0603", category="Passive", zone="GNSS", x=6.2, y=22.4, w=1.6, h=0.8, z_h=0.8,
        mat="ceramic_cap", desc="VCC_RF RF bypass cap", pads=_r_pads("VCC_RF_FILT", "GND")))
    add(Component(ref="C_G1", value="10uF 16V 0805", mpn="GRM21BR61C106KE15L", mfg="Murata",
        footprint="RTQI_V4:C_0805", category="Passive", zone="GNSS", x=27.2, y=18.8, w=2.0, h=1.25, z_h=1.25,
        mat="ceramic_cap", desc="GNSS VCC bulk decoupling", pads=_r_pads("3V3", "GND", 1.8, 0.9, 1.3)))
    add(Component(ref="C_G2", value="100nF 16V 0603", mpn="GRM188R71C104KA01D", mfg="Murata",
        footprint="RTQI_V4:C_0603", category="Passive", zone="GNSS", x=27.2, y=21.0, w=1.6, h=0.8, z_h=0.8,
        mat="ceramic_cap", desc="GNSS VCC HF bypass", pads=_r_pads("3V3", "GND")))
    add(Component(ref="Q_PPS", value="2N7002KW (1PPS Buf)", mpn="2N7002KW", mfg="onsemi / Nexperia",
        footprint="RTQI_V4:SOT-323", category="Passive", zone="GNSS", x=27.6, y=25.2, w=2.0, h=1.25, z_h=0.9,
        mat="ic_epoxy", desc="MOSFET buffer so 1PPS LED never loads TIMEPULSE edge",
        pads=[("1", -0.65, 0.85, 0.5, 0.6, "GNSS_1PPS"), ("2", 0.65, 0.85, 0.5, 0.6, "GND"), ("3", 0.0, -0.85, 0.5, 0.6, "LED_PPS_D")]))
    add(Component(ref="D_PPS", value="ORANGE 0603 (1PPS)", mpn="LTST-C191KFKT", mfg="Lite-On",
        footprint="RTQI_V4:LED_0603", category="LED", zone="GNSS", x=31.2, y=25.2, rot=180.0, w=1.6, h=0.8, z_h=0.55,
        mat="led_orange", desc="1PPS lock heartbeat LED (buffered)", pads=_r_pads("LED_PPS_A", "LED_PPS_D")))
    add(Component(ref="R_LPPS", value="680R 1% 0603", mpn="RC0603FR-07680RL", mfg="Yageo",
        footprint="RTQI_V4:R_0603", category="Passive", zone="GNSS", x=31.2, y=27.2, w=1.6, h=0.8, z_h=0.5,
        mat="res_body", desc="1PPS LED limiter (~2mA)", pads=_r_pads("3V3", "LED_PPS_A")))

    # =========================================================================
    # ZONE D2: IMU (ISM330DHCXTR ONLY — IIS2MDC dropped per user selection!)
    # =========================================================================
    imu_pads = [
        ("1", -1.25, -1.0, 0.5, 0.3, "IMU_MISO"), ("2", -1.25, -0.5, 0.5, 0.3, "GND"),
        ("3", -1.25,  0.0, 0.5, 0.3, "GND"),      ("4", -1.25,  0.5, 0.5, 0.3, "IMU_INT1"),
        ("5", -1.25,  1.0, 0.5, 0.3, "3V3"),      ("6",  0.0,   1.3, 0.3, 0.5, "GND"),
        ("7",  0.5,   1.3, 0.3, 0.5, "GND"),      ("8",  1.25,  1.0, 0.5, 0.3, "3V3"),
        ("9",  1.25,  0.5, 0.5, 0.3, "IMU_INT2"), ("10", 1.25,  0.0, 0.5, 0.3, "NC"),
        ("11", 1.25, -0.5, 0.5, 0.3, "NC"),       ("12", 1.25, -1.0, 0.5, 0.3, "IMU_CS_N"),
        ("13", 0.25, -1.3, 0.3, 0.5, "IMU_SCLK"), ("14", -0.25, -1.3, 0.3, 0.5, "IMU_MOSI"),
    ]
    add(Component(ref="U5", value="ISM330DHCXTR (6-Axis IMU)", mpn="ISM330DHCXTR", mfg="STMicroelectronics",
        footprint="RTQI_V4:LGA-14L_2.5x3.0mm_P0.5mm", category="Sensor", zone="IMU",
        x=16.5, y=43.0, w=2.5, h=3.0, z_h=0.83, mat="ic_epoxy",
        desc="Industrial 6-axis accel/gyro on SPI0 (100% existing hat_sensors.py driver match; aux I2C pins grounded)",
        pads=imu_pads))
    add(Component(ref="C_I1", value="100nF 16V 0603", mpn="GRM188R71C104KA01D", mfg="Murata",
        footprint="RTQI_V4:C_0603", category="Passive", zone="IMU", x=16.5, y=46.6, w=1.6, h=0.8, z_h=0.8,
        mat="ceramic_cap", desc="IMU VDD/VDDIO HF bypass", pads=_r_pads("3V3", "GND")))
    add(Component(ref="C_I2", value="1uF 16V 0603", mpn="GRM188R71C105KA12D", mfg="Murata",
        footprint="RTQI_V4:C_0603", category="Passive", zone="IMU", x=19.5, y=46.6, w=1.6, h=0.8, z_h=0.8,
        mat="ceramic_cap", desc="IMU bulk decoupling cap", pads=_r_pads("3V3", "GND")))
    add(Component(ref="R_CS", value="100k 1% 0603", mpn="RC0603FR-07100KL", mfg="Yageo",
        footprint="RTQI_V4:R_0603", category="Passive", zone="IMU", x=20.6, y=42.2, w=1.6, h=0.8, z_h=0.5,
        mat="res_body", desc="SPI0 CS_N pull-up (keeps IMU deselected at boot)", pads=_r_pads("3V3", "IMU_CS_N")))

    # =========================================================================
    # 14 ESSENTIAL TEST POINTS (TP1..TP14 — 1.5mm SMD copper pads, Rs 0 cost!)
    # =========================================================================
    tp_defs: list[tuple[str, str, str, float, float, str]] = [
        # Power & Buck Test Pads (Bottom strip right of H3)
        ("TP1",  "VIN_RAW",    "PWR_IN", 44.2, 30.8, "VIN"),
        ("TP2",  "VIN_FUSED",  "PWR_IN", 47.4, 30.8, "VFUS"),
        ("TP3",  "VIN_PROT",   "PWR_IN", 50.6, 30.8, "VPRO"),
        ("TP4",  "SW_5V",      "BUCK",   44.2, 46.2, "SW5"),
        ("TP5",  "5V1_BUCK",   "BUCK",   57.6, 53.2, "5V1"),
        ("TP6",  "5V_RPI_HDR", "BUCK",   33.0, 52.2, "5RPI"),
        ("TP7",  "3V3",        "BUCK",   29.6, 52.2, "3V3"),
        ("TP8",  "GND",        "IMU",    9.0,  51.8, "GND1"),
        ("TP9",  "GND",        "BUCK",   36.6, 52.2, "GND2"),
        # Key Signal Test Pads
        ("TP10", "GNSS_TX",    "GNSS",   31.2, 30.4, "TX"),
        ("TP11", "GNSS_RX",    "GNSS",   31.2, 33.4, "RX"),
        ("TP12", "GNSS_1PPS",  "GNSS",   6.8,  34.0, "1PPS"),
        ("TP13", "IMU_SCLK",   "IMU",    12.8, 51.8, "SCLK"),
        ("TP14", "IMU_CS_N",   "IMU",    16.5, 51.8, "CS"),
    ]
    for ref, net, zone, tx, ty, lbl in tp_defs:
        add(Component(
            ref=ref, value=f"TP_{lbl}", mpn="TP_SMD_1.5MM", mfg="PCB Copper",
            footprint="RTQI_V4:TestPoint_Pad_D1.5mm", category="TestPoint", zone=zone,
            x=tx, y=ty, w=1.5, h=1.5, z_h=0.06, mat="gold",
            desc=f"Essential test pad {lbl} on net {net}",
            pads=[("1", 0.0, 0.0, 1.5, 1.5, net)],
            tp_label=lbl,
        ))

    return comps


# =============================================================================
# CRITICAL ROUTED 2-LAYER TRACKS (100% ZERO same-layer crossings!)
# =============================================================================
CRITICAL_TRACES: list[tuple[str, str, float, list[tuple[float, float]]]] = [
    # Exact 50.24-Ohm 1 oz Cu CPWG RF feed (W=0.95 mm, S=0.25 mm)
    ("RF_ANT", "F.Cu", RF_CPWG_W, [(5.2, 28.9), (11.9, 28.9)]),

    # High-current 11-24V battery path (wide >= 2.2 mm for 1 oz Cu!)
    ("VIN_RAW",   "F.Cu", 2.50, [(58.6, 17.06), (52.6, 17.06), (51.4, 16.2)]),
    ("VIN_FUSED", "F.Cu", 2.50, [(46.6, 16.2), (45.6, 18.7), (45.6, 21.8)]),
    ("VIN_FUSED", "F.Cu", 2.20, [(45.6, 18.7), (40.4, 18.7)]),
    ("VIN_PROT",  "F.Cu", 2.20, [(42.68, 23.2), (37.4, 23.2), (37.4, 37.6)]),
    ("VIN_PROT",  "F.Cu", 1.80, [(37.4, 37.6), (37.4, 41.0), (43.565, 41.25)]),
    ("VIN_PROT",  "B.Cu", 2.00, [(37.4, 29.2), (56.1, 29.2)]),

    # High-current 5.10V / 5A buck output (2.5 mm wide on 1 oz Cu!)
    ("5V1_BUCK", "F.Cu", 2.50, [(55.9, 39.2), (59.2, 39.4), (60.6, 36.4)]),
    ("5V1_BUCK", "F.Cu", 2.20, [(59.2, 39.4), (60.6, 42.4)]),
    ("5V1_BUCK", "B.Cu", 2.50, [(55.9, 39.2), (55.9, 33.0), (29.8, 33.0), (29.8, 12.2), (26.87, 11.07)]),

    # RPi5 5V bus & LDO feed (stays strictly clear of 5V1_BUCK on B.Cu!)
    ("5V_RPI_RAW", "B.Cu", 2.40, [(10.91, 4.77), (8.37, 4.77), (7.6, 9.5)]),
    ("5V_RPI_HDR", "B.Cu", 2.40, [(12.4, 9.5), (15.4, 9.8), (24.33, 11.07)]),
    ("5V_RPI_HDR", "B.Cu", 1.00, [(24.33, 11.07), (24.33, 35.6), (33.45, 44.2)]),

    # Clean 3.3V sensor distribution bus (F.Cu, stays strictly east of GNSS_1PPS x=27.0!)
    ("3V3", "F.Cu", 0.80, [(33.45, 46.6), (29.2, 46.6), (29.2, 21.0), (27.2, 21.0), (24.1, 20.1)]),
    ("3V3", "F.Cu", 0.60, [(29.2, 46.6), (19.5, 46.6), (16.5, 46.6), (15.25, 44.0)]),

    # Direct RP1 UART0 + SPI0 sample trunks (planar nested Russian-doll routing — ZERO crossings!)
    ("H_SPI_SCLK", "F.Cu", 0.22, [(36.31, 2.23), (36.31, 6.2), (46.65, 6.2), (46.65, 9.8)]),
    ("H_SPI_MISO", "F.Cu", 0.22, [(33.77, 2.23), (33.77, 6.7), (44.05, 6.7), (44.05, 9.8)]),
    ("H_SPI_MOSI", "F.Cu", 0.22, [(31.23, 2.23), (31.23, 7.2), (41.45, 7.2), (41.45, 9.8)]),
    ("H_UART_RX",  "F.Cu", 0.22, [(18.53, 4.77), (18.53, 7.7), (33.65, 7.7), (33.65, 9.8)]),
    ("H_UART_TX",  "F.Cu", 0.22, [(15.99, 4.77), (15.99, 8.2), (31.05, 8.2), (31.05, 9.8)]),

    # GNSS 1PPS to MOSFET LED buffer gate (clean short F.Cu under U4 body, strictly clear of 3V3!)
    ("GNSS_1PPS", "F.Cu", 0.22, [(11.9, 20.1), (22.0, 20.1), (22.0, 26.05), (26.95, 26.05)]),
]

RF_STITCHING_VIAS: list[tuple[float, float, str]] = [
    # CPWG fence vias along 50.24-Ohm RF line (<= 2.2 mm pitch, clear of L1.1 & U4.9!)
    (5.8, 27.5, "GND"), (5.8, 30.3, "GND"),
    (7.0, 27.6, "GND"), (7.8, 30.3, "GND"),
    (9.8, 27.6, "GND"), (9.8, 30.3, "GND"),
    (10.8, 27.7, "GND"), (11.3, 30.3, "GND"),
    # Thermal vias under AP64501 SO-8EP exposed pad
    (43.5, 38.0, "GND"), (44.9, 38.0, "GND"), (43.5, 39.2, "GND"), (44.9, 39.2, "GND"),
    # Thermal vias under AOD409 DPAK drain pad
    (39.4, 18.2, "VIN_FUSED"), (41.4, 18.2, "VIN_FUSED"),
]

if __name__ == "__main__":
    cs = build_components()
    print(f"V4 Total items: {len(cs)} ({sum(1 for c in cs if c.category != 'TestPoint')} populated + {sum(1 for c in cs if c.category == 'TestPoint')} test pads)")
