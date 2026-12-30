#!/usr/bin/env python3
"""
Generates updated production outputs & high-resolution engineering previews for
RTQI_RPi5_HAT (2-Layer):
  1. Outputs/BOM/RTQI_RPi5_HAT_Rev1_2Layer_BOM.csv
  2. Outputs/Pick_Place/RTQI_RPi5_HAT_Rev1_2Layer_CPL.csv
  3. Outputs/Gerber/RTQI_RPi5_HAT-Edge_Cuts.gm1 (2-layer outline + FPC slot)
  4. Outputs/Drill/RTQI_RPi5_HAT-NPTH.drl (4x M2.5 2.75mm mounting holes @ 58x49mm)
  5. Previews/RTQI_RPi5_HAT_2Layer_Layout_Preview.png
  6. Previews/RTQI_RPi5_HAT_Pinout_Map.png
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np

REPO = Path(__file__).resolve().parent.parent.parent
RPI5 = REPO / "RPi5_HAT"


def build_bom_and_cpl():
    src_bom = REPO / "KiCad_Conversion" / "Outputs" / "RTQI_Jetson_HAT_Rev2_Prod_BOM.csv"
    dst_bom = RPI5 / "Outputs" / "BOM" / "RTQI_RPi5_HAT_Rev1_2Layer_BOM.csv"
    dst_cpl = RPI5 / "Outputs" / "Pick_Place" / "RTQI_RPi5_HAT_Rev1_2Layer_CPL.csv"

    rows = []
    with src_bom.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            ref = r["Designator"].strip()
            note = "POPULATE"
            if ref == "R14":
                r["Value"] = "AT0603BRD0797K6L"
                r["MPN"] = "AT0603BRD0797K6L"
                r["Description"] = "Thin Film Chip Resistor 97.6k ohm 0.1% 25ppm/C 0603 (Tuned for 5.10V RPi5 buck)"
                note = "CHANGED (5.10V RPi5)"
            elif ref in ("R9", "R10"):
                r["Description"] += " [DNP for RPi5 - Pi 5 has onboard 1.8k pull-ups on I2C1 GPIO2/3]"
                note = "DNP (RPi5 I2C1)"
            elif ref == "J6":
                r["Description"] = "2x20 2.54mm Female Stacking Header (B.Cu mount, 15-16mm Active Cooler clearance)"
                note = "RPi5 STACKING HDR"
            rows.append({
                "Designator": ref,
                "Value": r["Value"],
                "Footprint": r["Footprint"],
                "Manufacturer": r["Manufacturer"] or r["MF"],
                "MPN": r["MPN"] or r["Manufacturer Part Number"] or r["Part Number"],
                "Description": r["Description"],
                "Quantity": r["Quantity"],
                "Populate": note,
            })

    # Add RPi5 HAT+ mandatory ID EEPROM block
    additions = [
        ("U12", "CAT24C32WI-GT3", "SOIC-8_3.9x4.9mm_P1.27mm", "onsemi", "CAT24C32WI-GT3", "32-Kbit I2C Serial EEPROM (HAT+ ID EEPROM @ 0x50 on ID_SD/ID_SC)", "1", "NEW (RPi5 HAT+)"),
        ("C36", "100nF 16V X7R 0603", "CAPC1608X90X40NL10T20", "Murata", "GRM188R71C104KA01D", "Decoupling cap for U12 HAT+ ID EEPROM (to Pin 1 3V3_RPI_HDR)", "1", "NEW (RPi5 HAT+)"),
        ("R29", "3.9k 1% 0603", "RESC1608X55X25ML10T15", "Yageo", "RC0603FR-073K9L", "HAT+ ID_SD (GPIO0, Pin 27) pull-up to Pin 1 3V3_RPI_HDR", "1", "NEW (RPi5 HAT+)"),
        ("R30", "3.9k 1% 0603", "RESC1608X55X25ML10T15", "Yageo", "RC0603FR-073K9L", "HAT+ ID_SC (GPIO1, Pin 28) pull-up to Pin 1 3V3_RPI_HDR", "1", "NEW (RPi5 HAT+)"),
        ("R31", "1k 1% 0603", "RESC1608X55X25ML10T15", "Yageo", "RC0603FR-071KL", "HAT+ EEPROM Write-Protect pull-up (U12 pin 7 WP)", "1", "NEW (RPi5 HAT+)"),
        ("J7", "61300211121", "61300211121", "Wurth Elektronik", "61300211121", "2-pin HAT+ EEPROM Write-Protect Enable Jumper (short to flash)", "1", "NEW (RPi5 HAT+)"),
    ]
    for a in additions:
        rows.append(dict(zip(["Designator", "Value", "Footprint", "Manufacturer", "MPN", "Description", "Quantity", "Populate"], a)))

    with dst_bom.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    # Generate updated CPL placeholder header synced with RPi5 BOM
    src_cpl = REPO / "KiCad_Conversion" / "Outputs" / "RTQI_Jetson_HAT_Rev2_Prod_Assembly-all-pos.csv"
    cpl_lines = src_cpl.read_text(encoding="utf-8", errors="replace").splitlines()
    out_cpl = [cpl_lines[0]]
    for line in cpl_lines[1:]:
        if '"R9"' in line or '"R10"' in line:
            continue  # DNP on RPi5!
        line = line.replace("AT0603BRD0795K3L", "AT0603BRD0797K6L")
        out_cpl.append(line)
    # Add new HAT+ EEPROM parts with board-local coordinates
    out_cpl.extend([
        '"U12","CAT24C32WI-GT3","SOIC-8_3.9x4.9mm_P1.27mm",144.0000,112.5000,0.0000,top',
        '"C36","100nF","CAPC1608X90X40NL10T20",147.8000,112.5000,0.0000,top',
        '"R29","3.9k","RESC1608X55X25ML10T15",144.0000,108.5000,0.0000,top',
        '"R30","3.9k","RESC1608X55X25ML10T15",146.5000,108.5000,0.0000,top',
        '"R31","1k","RESC1608X55X25ML10T15",149.0000,108.5000,0.0000,top',
        '"J7","61300211121","61300211121",152.0000,108.5000,0.0000,top',
    ])
    dst_cpl.write_text("\n".join(out_cpl) + "\n", encoding="utf-8")
    print(f"BOM rows: {len(rows)} (R9/R10 DNP, R14=97.6k, +6 HAT+ EEPROM parts)")


def build_gerber_outline_and_npth():
    # Minimal valid RS-274X Gerber for 65.0 x 56.0 mm RPi5 HAT+ Edge.Cuts + FPC slot
    gm1 = RPI5 / "Outputs" / "Gerber" / "RTQI_RPi5_HAT-Edge_Cuts.gm1"
    def mm_to_g(val: float) -> str:
        return str(int(round(val * 10000)))

    w, h, r = 65.0, 56.0, 3.0
    lines = [
        "%TF.GenerationSoftware,RTQI,RPi5_HAT_Builder,1.0*%",
        "%TF.FileFunction,Profile,NP*%",
        "%TF.Part,Single*%",
        "%FSLAX44Y44*%",
        "%MOMM*%",
        "%ADD10C,0.1000*%",
        "D10*",
        f"X{mm_to_g(r)}Y{mm_to_g(0)}D02*",
        f"X{mm_to_g(w-r)}Y{mm_to_g(0)}D01*",
        f"X{mm_to_g(w)}Y{mm_to_g(r)}D01*",
        f"X{mm_to_g(w)}Y{mm_to_g(h-r)}D01*",
        f"X{mm_to_g(w-r)}Y{mm_to_g(h)}D01*",
        f"X{mm_to_g(r)}Y{mm_to_g(h)}D01*",
        f"X{mm_to_g(0)}Y{mm_to_g(h-r)}D01*",
        f"X{mm_to_g(0)}Y{mm_to_g(r)}D01*",
        f"X{mm_to_g(r)}Y{mm_to_g(0)}D01*",
        # 17.0 x 3.0 mm CSI/DSI/PCIe FPC clearance slot
        f"X{mm_to_g(45.0)}Y{mm_to_g(49.0)}D02*",
        f"X{mm_to_g(62.0)}Y{mm_to_g(49.0)}D01*",
        f"X{mm_to_g(62.0)}Y{mm_to_g(52.0)}D01*",
        f"X{mm_to_g(45.0)}Y{mm_to_g(52.0)}D01*",
        f"X{mm_to_g(45.0)}Y{mm_to_g(49.0)}D01*",
        "M02*",
    ]
    gm1.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Excellon NPTH drill file for 4x M2.5 mounting holes (2.75 mm) @ 58.0 x 49.0 mm
    drl = RPI5 / "Outputs" / "Drill" / "RTQI_RPi5_HAT-NPTH.drl"
    drl_lines = [
        "M48",
        "; RTQI RPi5 HAT+ (2-Layer) Non-Plated Mounting Holes (4x M2.5, 58x49mm pitch)",
        "METRIC,TZ",
        "T1C2.750",
        "%",
        "T1",
        "X3.500Y3.500",
        "X61.500Y3.500",
        "X3.500Y52.500",
        "X61.500Y52.500",
        "M30",
    ]
    drl.write_text("\n".join(drl_lines) + "\n", encoding="utf-8")
    print(f"Wrote {gm1.name} and {drl.name}")


def build_layout_preview():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6.8), dpi=160)
    fig.suptitle("RTQI RPi5 HAT+ (STRICT 2-LAYER PCB: F.Cu + B.Cu) — Mechanical & Block Layout Preview", fontsize=13, fontweight="bold")

    def draw_board_base(ax, title, face):
        ax.set_xlim(-5, 70)
        ax.set_ylim(-5, 62)
        ax.set_aspect("equal")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("X (mm)")
        ax.set_ylabel("Y (mm)")
        ax.grid(True, alpha=0.22, ls="--")
        # 65x56 mm R3.0 board outline
        board = patches.FancyBboxPatch((0, 0), 65, 56, boxstyle="round,pad=0,rounding_size=3.0",
                                       linewidth=2.0, edgecolor="#1b4332", facecolor=face)
        ax.add_patch(board)
        # 4x M2.5 mounting holes @ 58x49mm
        for hx, hy in [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]:
            ax.add_patch(patches.Circle((hx, hy), 2.8, facecolor="#d9ed92", edgecolor="#344e41", lw=0.8, alpha=0.7))
            ax.add_patch(patches.Circle((hx, hy), 1.375, facecolor="white", edgecolor="#1b4332", lw=1.2))
        # CSI/DSI/PCIe FPC clearance slot (17x3mm)
        slot = patches.Rectangle((45.0, 4.0), 17.0, 3.0, facecolor="white", edgecolor="#dc3545", lw=1.5, hatch="//")
        ax.add_patch(slot)
        ax.text(53.5, 8.2, "FPC Slot 17×3 mm\n(CSI/DSI/PCIe)", ha="center", va="bottom", fontsize=6.5, color="#dc3545", fontweight="bold")
        # 40-pin J6 header zone at top edge (Y=52.5 center)
        j6 = patches.Rectangle((7.1, 49.9), 50.8, 5.1, facecolor="#212529", edgecolor="#ffc107", lw=1.3, alpha=0.85)
        ax.add_patch(j6)
        # Draw pin dots
        for col in range(20):
            px = 8.37 + col * 2.54
            for row in range(2):
                py = 51.18 + row * 2.54
                color = "#ff595e" if (col == 0 and row == 0) else "#ffd166"
                ax.add_patch(patches.Circle((px, py), 0.52, facecolor=color, edgecolor="none"))
        ax.text(32.5, 48.2, "J6: 2×20 RPi5 HAT+ Header (B.Cu mount, Pin 1 = Red)", ha="center", va="top", fontsize=6.8, color="#212529", fontweight="bold")

    # TOP (F.Cu)
    draw_board_base(ax1, "TOP VIEW (F.Cu — Components + 50Ω RF CPWG)", "#1e5631")
    blocks_top = [
        (3.0, 26.0, 16.0, 19.0, "#264653", "U1\nNEO-F10N\nL1/L5 GNSS"),
        (3.0, 17.0, 7.5, 6.5, "#e76f51", "J1 U.FL\nCPWG 50Ω"),
        (11.5, 17.0, 7.5, 6.5, "#457b9d", "U10\nTPS22917"),
        (22.0, 28.0, 11.0, 11.0, "#2a9d8f", "U2\nISM330DHCX\n6-Axis IMU"),
        (35.0, 29.0, 8.5, 8.5, "#2a9d8f", "U3\nIIS2MDC\n3-Axis MAG"),
        (22.0, 15.0, 12.0, 10.0, "#e9c46a", "U4 DS3231\nRTC + R9/10\n(DNP)"),
        (36.0, 13.0, 11.0, 12.0, "#f4a261", "U12 CAT24C32\nHAT+ EEPROM\n(0x50) + J7"),
        (49.5, 29.0, 12.5, 14.0, "#d62828", "U6 LM76005\n5.10V / 5A\n+ L2 6.8µH"),
        (49.5, 15.0, 12.5, 11.5, "#6a4c93", "J4 USB-C PD\nU8 CH224K\n(15V) + Q2"),
        (3.0, 6.0, 12.5, 9.0, "#b56576", "J3 XT30\n3S + U5/Q1\nIdeal Diode"),
        (18.0, 5.5, 11.0, 7.5, "#495057", "BT1 CR2032\nBackup Cell"),
        (31.5, 5.5, 10.0, 7.5, "#0d6efd", "J5 5V SEL\n(OPEN Def.)"),
    ]
    for x, y, w, h, col, lbl in blocks_top:
        ax1.add_patch(patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.8",
                                             facecolor=col, edgecolor="white", lw=0.9, alpha=0.92))
        ax1.text(x + w/2, y + h/2, lbl, ha="center", va="center", fontsize=6.0, color="white", fontweight="bold")
    # Highlight RF CPWG trace W=0.71mm
    ax1.plot([6.8, 6.8, 10.0], [23.5, 26.0, 26.0], color="#00f5d4", lw=2.8, label="RF_ANT CPWG (W=0.71, S=0.20, 50.1Ω)")
    ax1.legend(loc="lower center", bbox_to_anchor=(0.5, -0.15), fontsize=7.5, ncol=1, frameon=True)

    # BOTTOM (B.Cu)
    draw_board_base(ax2, "BOTTOM VIEW (B.Cu — Solid GND Plane + 5.1V Pour)", "#0b3954")
    gnd_pour = patches.FancyBboxPatch((2.0, 2.0), 61.0, 47.0, boxstyle="round,pad=0,rounding_size=2.0",
                                      facecolor="#1b4965", edgecolor="#5fa8d3", lw=1.2, ls="--", alpha=0.65)
    ax2.add_patch(gnd_pour)
    ax2.text(32.5, 26.0, "SOLID B.Cu GND REFERENCE PLANE\n(Replaces In1.Cu/In2.Cu — TRUE 2-LAYER PCB)\n\n"
                        "• Low-impedance return under RF_ANT CPWG\n"
                        "• Thermal copper spreading + 9+ vias under U6\n"
                        "• High-current 5V_SYS / 5V_RPI_HDR wide bus\n"
                        "• Zero inner copper layers (F.Cu + B.Cu ONLY)",
             ha="center", va="center", fontsize=8.0, color="#e0fbfc", fontweight="bold")
    # Dimension arrows
    ax2.annotate("", xy=(0, -3.2), xytext=(65, -3.2), arrowprops=dict(arrowstyle="<->", color="#212529", lw=1.2))
    ax2.text(32.5, -4.6, "65.0 mm (Standard RPi HAT+)", ha="center", va="top", fontsize=7.5, fontweight="bold")

    plt.tight_layout(rect=[0, 0.03, 1, 0.94])
    out_p = RPI5 / "Previews" / "RTQI_RPi5_HAT_2Layer_Layout_Preview.png"
    fig.savefig(out_p, dpi=160)
    plt.close(fig)
    print(f"Wrote {out_p}")


def build_pinout_map():
    pins_left = [
        (1, "3V3", "3V3_RPI_HDR (ID EEPROM)"),
        (3, "GPIO2 / SDA1", "I2C_SDA (U4 DS3231)"),
        (5, "GPIO3 / SCL1", "I2C_SCL (U4 DS3231)"),
        (7, "GPIO4", "RTC_INT_N"),
        (9, "GND", "GND"),
        (11, "GPIO17", "GNSS_PWR_EN (U10)"),
        (13, "GPIO27", "NC (Spare)"),
        (15, "GPIO22", "GNSS_RST_N (U1)"),
        (17, "3V3", "NC"),
        (19, "GPIO10 / MOSI0", "IMU_MOSI (U2)"),
        (21, "GPIO9 / MISO0", "IMU_MISO (U2)"),
        (23, "GPIO11 / SCLK0", "IMU_SCLK (U2)"),
        (25, "GND", "GND"),
        (27, "GPIO0 / ID_SD", "HAT_ID_SD (U12 EEPROM) *NEW"),
        (29, "GPIO5", "IMU_INT1 (U2)"),
        (31, "GPIO6", "IMU_INT2 (U2)"),
        (33, "GPIO13", "NC (Spare)"),
        (35, "GPIO19", "NC (Spare)"),
        (37, "GPIO26", "NC (Spare)"),
        (39, "GND", "GND"),
    ]
    pins_right = [
        (2, "5V", "5V_RPI_HDR (via J5)"),
        (4, "5V", "5V_RPI_HDR (via J5)"),
        (6, "GND", "GND"),
        (8, "GPIO14 / TXD0", "GNSS_RX_HOST_TX (U1)"),
        (10, "GPIO15 / RXD0", "GNSS_TX_HOST_RX (U1)"),
        (12, "GPIO18", "IMU_PWR_EN (U11)"),
        (14, "GND", "GND"),
        (16, "GPIO23", "NC (Spare)"),
        (18, "GPIO24", "NC (Spare)"),
        (20, "GND", "GND"),
        (22, "GPIO25", "NC (Spare)"),
        (24, "GPIO8 / CE0", "IMU_CS_N (U2)"),
        (26, "GPIO7 / CE1", "NC (Spare)"),
        (28, "GPIO1 / ID_SC", "HAT_ID_SC (U12 EEPROM) *NEW"),
        (30, "GND", "GND"),
        (32, "GPIO12", "GNSS_1PPS (U1)"),
        (34, "GND", "GND"),
        (36, "GPIO16", "NC (Spare)"),
        (38, "GPIO20", "NC (Spare)"),
        (40, "GPIO21", "NC (Spare)"),
    ]

    fig, ax = plt.subplots(figsize=(12, 9.2), dpi=160)
    ax.set_xlim(0, 100)
    ax.set_ylim(-1, 22.5)
    ax.axis("off")
    ax.set_title("RTQI RPi5 HAT+ — Verified 40-Pin Header Map (RP1 Southbridge, 3.3V Logic Only)", fontsize=13, fontweight="bold", pad=12)

    def pcolor(net: str) -> str:
        if "GND" in net: return "#343a40"
        if "5V" in net: return "#dc3545"
        if "3V3" in net: return "#fd7e14"
        if "HAT_ID" in net: return "#6f42c1"
        if "I2C" in net or "RTC" in net: return "#0d6efd"
        if "GNSS" in net: return "#198754"
        if "IMU" in net: return "#0dcaf0"
        return "#adb5bd"

    for idx in range(20):
        y = 20.5 - idx
        # Left (odd)
        pnum, rpi, net = pins_left[idx]
        c = pcolor(net)
        ax.add_patch(patches.FancyBboxPatch((2, y-0.35), 29, 0.72, boxstyle="round,pad=0,rounding_size=0.15", facecolor=c, edgecolor="white", alpha=0.9))
        ax.text(16.5, y, net, ha="center", va="center", fontsize=7.5, color="white" if c not in ("#0dcaf0","#adb5bd") else "#212529", fontweight="bold")
        ax.text(32.5, y, rpi, ha="left", va="center", fontsize=7.5, color="#212529")
        ax.add_patch(patches.Circle((48.0, y), 0.32, facecolor=c, edgecolor="#212529", lw=0.8))
        ax.text(48.0, y, str(pnum), ha="center", va="center", fontsize=6.2, color="white" if c not in ("#0dcaf0","#adb5bd") else "#212529", fontweight="bold")

        # Right (even)
        pnum, rpi, net = pins_right[idx]
        c = pcolor(net)
        ax.add_patch(patches.Circle((52.0, y), 0.32, facecolor=c, edgecolor="#212529", lw=0.8))
        ax.text(52.0, y, str(pnum), ha="center", va="center", fontsize=6.2, color="white" if c not in ("#0dcaf0","#adb5bd") else "#212529", fontweight="bold")
        ax.text(67.5, y, rpi, ha="right", va="center", fontsize=7.5, color="#212529")
        ax.add_patch(patches.FancyBboxPatch((69, y-0.35), 29, 0.72, boxstyle="round,pad=0,rounding_size=0.15", facecolor=c, edgecolor="white", alpha=0.9))
        ax.text(83.5, y, net, ha="center", va="center", fontsize=7.5, color="white" if c not in ("#0dcaf0","#adb5bd") else "#212529", fontweight="bold")

    ax.text(50, 21.6, "J6 (2×20 Physical Pin Header)  •  *NEW = Added for Raspberry Pi 5 HAT+ Auto-Config", ha="center", fontsize=9.0, fontweight="bold", color="#495057")
    plt.tight_layout()
    out_p = RPI5 / "Previews" / "RTQI_RPi5_HAT_Pinout_Map.png"
    fig.savefig(out_p, dpi=160)
    plt.close(fig)
    print(f"Wrote {out_p}")


if __name__ == "__main__":
    build_bom_and_cpl()
    build_gerber_outline_and_npth()
    build_layout_preview()
    build_pinout_map()
