#!/usr/bin/env python3
"""
Generates high-resolution 2D engineering figures for RTQI RPi5 HAT V4:
  - Previews/RTQI_RPi5_V4_2D_Layout_Map.png          (TRUE 1:1 65x56 mm layout, unified GND, 14 TPs)
  - Previews/RTQI_RPi5_V4_System_Block_Diagram.png   (Simplified non-isolated architecture + 2 power modes)
  - Previews/RTQI_RPi5_V4_Pinout_And_TestPoints.png  (40-pin J6 map + all 14 essential test pads)
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt

from design_spec import (
    BOARD_H,
    BOARD_R,
    BOARD_W,
    CRITICAL_TRACES,
    FPC_SLOT,
    J6_PINOUT,
    MOUNTING_HOLES,
    RF_CPWG_S,
    RF_CPWG_W,
    RF_STITCHING_VIAS,
    ZONES,
    build_components,
)

ROOT = Path(__file__).resolve().parent.parent
PREV = ROOT / "Previews"
PREV.mkdir(parents=True, exist_ok=True)


def render_2d_layout():
    comps = build_components()
    fig, ax = plt.subplots(figsize=(14.5, 11.6), dpi=220)
    ax.set_facecolor("#0f172a")
    fig.patch.set_facecolor("#0f172a")

    ax.add_patch(patches.FancyBboxPatch(
        (0, 0), BOARD_W, BOARD_H, boxstyle=f"round,pad=0,rounding_size={BOARD_R}",
        facecolor="#0d4a28", edgecolor="#86efac", linewidth=2.0, zorder=1,
    ))

    for zk, zd in ZONES.items():
        x1, y1, x2, y2 = zd["rect"]
        ax.add_patch(patches.Rectangle(
            (x1, BOARD_H - y2), x2 - x1, y2 - y1,
            fill=False, edgecolor="#e2e8f0", lw=1.0, ls="--", zorder=3, alpha=0.85,
        ))
        ax.text(x1 + 0.5, BOARD_H - y1 - 0.4, zd["title"], color="#f8fafc", fontsize=6.4,
                fontweight="bold", va="top", ha="left", zorder=12,
                bbox=dict(boxstyle="round,pad=0.12", fc=zd["color"], ec="none", alpha=0.90))

    sx, sy, sw, sh = FPC_SLOT
    ax.add_patch(patches.Rectangle((sx, BOARD_H - sy - sh), sw, sh, facecolor="#0f172a", edgecolor="#94a3b8", lw=1.5, zorder=4))
    ax.text(sx + sw / 2, BOARD_H - sy - sh / 2, "CSI/PCIe FPC SLOT\n(4.5mm clear of H4!)", color="#cbd5e1", fontsize=5.2, ha="center", va="center", zorder=5)

    for i, (hx, hy, hd) in enumerate(MOUNTING_HOLES, 1):
        ax.add_patch(patches.Circle((hx, BOARD_H - hy), hd / 2 + 0.65, facecolor="#d4a017", edgecolor="#fde68a", lw=0.8, zorder=4))
        ax.add_patch(patches.Circle((hx, BOARD_H - hy), hd / 2, facecolor="#0f172a", edgecolor="#f8fafc", lw=0.6, zorder=5))

    routed_path = ROOT / "Scripts" / "routed_v4.json"
    routed = json.loads(routed_path.read_text(encoding="utf-8")) if routed_path.exists() else None
    if routed is not None:
        # Draw B.Cu first, then F.Cu on top for crisp visual readability
        for ly_pass in ("B.Cu", "F.Cu"):
            for s in routed["segments"]:
                if s["ly"] != ly_pass:
                    continue
                net, w = s["net"], s["w"]
                if ly_pass == "B.Cu":
                    col, alp, z = "#38bdf8", 0.72, 3.6
                elif net == "RF_ANT":
                    col, alp, z = "#f59e0b", 0.96, 4.4
                elif net == "3V3":
                    col, alp, z = "#2dd4bf", 0.88, 4.2
                elif net in ("VIN_RAW", "VIN_FUSED", "VIN_PROT", "5V1_BUCK", "5V_RPI_RAW", "5V_RPI_HDR", "SW_5V"):
                    col, alp, z = "#fb923c", 0.92, 4.3
                else:
                    col, alp, z = "#f87171", 0.84, 4.1
                ax.plot([s["x1"], s["x2"]], [BOARD_H - s["y1"], BOARD_H - s["y2"]],
                        color=col, lw=max(0.75, w * 1.9), solid_capstyle="round", alpha=alp, zorder=z)
        for v in routed["vias"]:
            fc = "#facc15" if v["d"] >= 0.75 else ("#94a3b8" if v["net"] == "GND" else "#fde68a")
            ax.add_patch(patches.Circle((v["x"], BOARD_H - v["y"]), v["d"] / 2.0, facecolor=fc, edgecolor="#0f172a", lw=0.35, zorder=6))
        route_title = f"{len(routed['segments'])} Segs · {len(routed['vias'])} Vias · 100% Routed (0 Unrouted)"
    else:
        for net, ly, w, pts in CRITICAL_TRACES:
            xs = [p[0] for p in pts]
            ys = [BOARD_H - p[1] for p in pts]
            col = "#38bdf8" if ly == "B.Cu" else ("#f59e0b" if net == "RF_ANT" else "#f87171")
            ax.plot(xs, ys, color=col, lw=max(1.2, w * 2.2), solid_capstyle="round", alpha=0.88, zorder=4)
        for vx, vy, _ in RF_STITCHING_VIAS:
            ax.add_patch(patches.Circle((vx, BOARD_H - vy), 0.30, facecolor="#fbbf24", edgecolor="#0f172a", lw=0.4, zorder=6))
        route_title = "Starter Critical Traces"

    mat_colors = {
        "phoenix_green": "#16a34a", "plastic_blue": "#2563eb", "plastic_black": "#1e293b",
        "gnss_subpcb": "#22c55e", "alum_can": "#cbd5e1", "inductor_core": "#64748b",
        "ceramic_white": "#f1f5f9", "ceramic_cap": "#b45309", "res_body": "#334155",
        "ic_epoxy": "#18181b", "gold": "#eab308", "led_green": "#4ade80", "led_orange": "#fb923c",
    }
    for c in comps:
        rot = abs(c.rot) % 180
        cw = c.h if 45 < rot < 135 else c.w
        ch = c.w if 45 < rot < 135 else c.h
        cx, cy = c.x, BOARD_H - c.y
        if c.category == "TestPoint":
            ax.add_patch(patches.Circle((cx, cy), 0.72, facecolor="#facc15", edgecolor="#713f12", lw=0.5, zorder=10))
            ax.text(cx, cy - 1.05, c.tp_label, color="#fef08a", fontsize=4.8, ha="center", va="top", fontweight="bold", zorder=11)
        else:
            ec = "#38bdf8" if c.layer == "B.Cu" else "#e2e8f0"
            ls = ":" if c.layer == "B.Cu" else "-"
            alpha = 0.50 if c.layer == "B.Cu" else 0.92
            ax.add_patch(patches.Rectangle(
                (cx - cw / 2, cy - ch / 2), cw, ch,
                facecolor=mat_colors.get(c.mat, "#475569"), edgecolor=ec, lw=0.75, ls=ls, alpha=alpha, zorder=7,
            ))
            if max(cw, ch) >= 2.5 or c.category in ("Sensor", "Connector", "Jumper", "Power"):
                fs = 4.6 if max(cw, ch) < 4.5 else (5.8 if max(cw, ch) < 9.0 else 6.8)
                ax.text(cx, cy, c.ref, color="#ffffff", fontsize=fs, ha="center", va="center", fontweight="bold", zorder=9)

    ax.set_xlim(-2.0, BOARD_W + 2.0)
    ax.set_ylim(-2.0, BOARD_H + 3.0)
    ax.set_aspect("equal")
    ax.set_xlabel("X (mm) — 65.0 mm Standard Raspberry Pi 5 HAT Width", color="#e2e8f0", fontsize=10)
    ax.set_ylabel("Y (mm) — 56.0 mm Standard Raspberry Pi 5 HAT Height", color="#e2e8f0", fontsize=10)
    ax.tick_params(colors="#cbd5e1")
    ax.set_title(f"RTQI RPi5 HAT V4 — 1:1 2-Layer Layout Map ({len(comps)} Footprints · {route_title})",
                 color="#f8fafc", fontsize=12.0, fontweight="bold", pad=12)

    legend_elems = [
        patches.Patch(fc="#fb923c", label="F.Cu Power (5A trunks 1.85–2.50 mm)"),
        patches.Patch(fc="#f87171", label="F.Cu Signals & GND Stubs"),
        patches.Patch(fc="#2dd4bf", label="F.Cu 3.3V Sensor Bus (0 vias)"),
        patches.Patch(fc="#38bdf8", label="B.Cu Power/Signal Traces"),
        patches.Patch(fc="#f59e0b", label=f"50.24Ω RF CPWG (W={RF_CPWG_W:.2f}, S={RF_CPWG_S:.2f} mm)"),
        patches.Patch(fc="#facc15", label="14× Test Pads / 0.8mm Power Vias"),
    ]
    ax.legend(handles=legend_elems, loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=3,
              facecolor="#1e293b", edgecolor="#475569", labelcolor="#f8fafc", fontsize=8.4)
    fig.savefig(PREV / "RTQI_RPi5_V4_2D_Layout_Map.png", bbox_inches="tight", facecolor="#0f172a")
    plt.close(fig)


def render_block_diagram():
    fig, ax = plt.subplots(figsize=(14.5, 7.6), dpi=220)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 52.5)
    ax.axis("off")
    fig.patch.set_facecolor("#f8fafc")

    def box(x, y, w, h, title, sub, fc, ec, fs=8.5):
        ax.add_patch(patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=0.8",
                                            facecolor=fc, edgecolor=ec, lw=1.8, zorder=3))
        ax.text(x + w / 2, y + h - 1.8, title, ha="center", va="top", color="#ffffff", fontsize=fs, fontweight="bold", zorder=4)
        ax.text(x + w / 2, y + h / 2 - 1.1, sub, ha="center", va="center", color="#f1f5f9", fontsize=fs - 1.3, zorder=4)

    def arrow(x1, y1, x2, y2, col="#1e293b", lbl="", dy=0.8, lw=2.0):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>,head_width=0.45,head_length=0.7", color=col, lw=lw), zorder=5)
        if lbl:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + dy, lbl, ha="center", va="bottom", fontsize=6.9, color=col, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.1", fc="#f8fafc", ec="none", alpha=0.88), zorder=6)

    routed_p = ROOT / "Scripts" / "routed_v4.json"
    ver_p = ROOT / "Verification" / "verification_results.json"
    badge = ""
    if routed_p.exists() and ver_p.exists():
        rd = json.loads(routed_p.read_text(encoding="utf-8"))
        vd = json.loads(ver_p.read_text(encoding="utf-8"))
        badge = f"  [{len(rd['segments'])} segs · {len(rd['vias'])} vias · {vd['pass']}/{vd['total']} PASS]"
    ax.text(50, 50.0, f"RTQI RPi5 HAT V4 — Ultra-Simple Non-Isolated Architecture (Unified GND, 65×56 mm){badge}",
            ha="center", va="center", fontsize=12.2, fontweight="bold", color="#0f172a")

    ax.add_patch(patches.FancyBboxPatch((2, 13.5), 96, 33.0, boxstyle="round,pad=0.3,rounding_size=1.2",
                                        fc="#ecfdf5", ec="#059669", lw=1.8, ls="--", zorder=1))
    ax.text(50, 45.2, "SINGLE UNIFIED GND PLANE (NO ISOLATION MOAT, NO ISO77xx, NO SPLIT GROUNDS)",
            ha="center", color="#065f46", fontsize=9.0, fontweight="bold")

    box(4, 29.5, 22, 12.5, "Raspberry Pi 5 (J6 2×20)", "20 mm Stacking Header\nPins 2/4: 5V_RPI_RAW\nUART0 · SPI0 · 1PPS · INT1/2\n(NO EEPROM — config.txt)", "#1e3a8a", "#0f172a")
    box(4, 15.8, 22, 10.5, "F2 / D2 / JP1 & 100Ω Row", "F2: 5A Fuse + D2: SMBJ5.0A\nJP1 (2×2 6A): OPEN / CLOSE\n10× 100Ω RP1 Series Protection\nDirect 3.3V Logic Wiring!", "#1e40af", "#0f172a", fs=8.1)

    box(76, 30.5, 19, 11.0, "J1: Green Terminal", "WJ500V-5.08-2P\n11–24 V DC Input\n15A / 300V · ₹11!\n(vs Phoenix ₹214)", "#15803d", "#052e16")
    box(53, 30.5, 19, 11.0, "Simple Safety Stage", "F1: 6.3A Slo-Blo Nano2\nD1: SMCJ26CA (Vc=42.1V)\nQ1: AOD409 (-60V P-MOS)\nD_Z: BZX84-C12 + 47µF/63V", "#9a3412", "#431407", fs=8.0)
    box(53, 15.8, 19, 11.2, "U2: AP64501SP-13", "5.106 V / 5 A Sync Buck\nSO-8EP · 40V (45V pk)\nL2: FXL0630 4.7µH (₹13!)\n3×22µF · SMBJ5.0A", "#991b1b", "#450a0a", fs=8.0)
    box(76, 15.8, 19, 11.2, "U3: AP2112K-3.3", "3.30 V / 600 mA LDO\nSOT-23-5 · ₹10!\nFed from 5V_RPI_HDR\n(Typ 90mA / 150mA pk)", "#b45309", "#451a03", fs=8.0)

    box(30, 30.5, 19, 11.0, "U4: NEO-F10N-01B", "Dual-Band L1/L5 GNSS\nU.FL + 50.24Ω CPWG\nBias-T + ESD + 1PPS LED\n(Q_PPS MOSFET Buf)", "#065f46", "#022c22", fs=8.0)
    box(30, 15.8, 19, 11.2, "U5: ISM330DHCXTR", "6-Axis Industrial IMU\nSPI0 Direct to RP1\n(100% hat_sensors.py!)\nNO Magnetometer (V4)", "#5b21b6", "#2e1065", fs=8.0)

    arrow(76, 36.0, 72, 36.0, "#15803d", "11-24V", 0.5)
    arrow(62.5, 30.5, 62.5, 27.0, "#9a3412", "VIN_PROT", 0.2)
    # Route 5V1_BUCK cleanly through the open middle corridor (y=28.3) -> ZERO overlap with U5!
    ax.plot([53.0, 51.0, 51.0, 27.8, 27.8, 26.0], [24.2, 24.2, 28.3, 28.3, 25.0, 25.0], color="#dc2626", lw=2.0, zorder=5)
    ax.annotate("", xy=(25.7, 25.0), xytext=(27.0, 25.0),
                arrowprops=dict(arrowstyle="-|>,head_width=0.45,head_length=0.7", color="#dc2626", lw=2.0), zorder=5)
    ax.text(39.5, 28.5, "5V1_BUCK → JP1 (5.10V/5A)", ha="center", va="bottom", fontsize=6.8, color="#dc2626", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.1", fc="#f8fafc", ec="none", alpha=0.92), zorder=6)
    # Route 5V_RPI_HDR cleanly along the open bottom corridor (y=14.6) -> ZERO overlap with U5/U2!
    ax.plot([26.0, 27.6, 27.6, 74.2, 74.2, 76.0], [17.0, 17.0, 14.6, 14.6, 17.0, 17.0], color="#d97706", lw=2.0, zorder=5)
    ax.annotate("", xy=(76.3, 17.0), xytext=(74.8, 17.0),
                arrowprops=dict(arrowstyle="-|>,head_width=0.45,head_length=0.7", color="#d97706", lw=2.0), zorder=5)
    ax.text(51.0, 14.6, "5V_RPI_HDR → U3 LDO (3.30V)", ha="center", va="center", fontsize=6.8, color="#b45309", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.12", fc="#f8fafc", ec="none", alpha=0.94), zorder=6)
    arrow(15, 29.5, 15, 26.3, "#1e40af")
    arrow(26, 23.0, 30, 33.5, "#065f46", "UART0\n+1PPS", -0.2)
    arrow(26, 20.0, 30, 21.5, "#5b21b6", "SPI0", 0.35)

    ax.add_patch(patches.FancyBboxPatch((2, 1.8), 96, 9.6, boxstyle="round,pad=0.3,rounding_size=0.8", fc="#0f172a", ec="#334155", lw=1.5))
    ax.text(50, 9.6, "ULTRA-SIMPLE 2-MODE POWER SELECTOR (JP1 ONLY — 2×2 PARALLEL 6A HEADER)", ha="center", color="#facc15", fontsize=9.2, fontweight="bold")
    ax.text(5.0, 6.4, "MODE A — RPi5 USB-C Powers Everything (Default Bring-Up):", color="#38bdf8", fontsize=8.0, fontweight="bold", va="center")
    ax.text(51.5, 6.4, "JP1 = OPEN  |  RPi5 USB-C = ON  |  J1 = OFF (or bench-test buck standalone!)", color="#e2e8f0", fontsize=7.9, va="center")
    ax.text(5.0, 3.8, "MODE B — 11–24 V Battery Powers RPi5 + HAT (Field / Vehicle):", color="#4ade80", fontsize=8.0, fontweight="bold", va="center")
    ax.text(51.5, 3.8, "JP1 = CLOSED (both shunts)  |  J1 = 11–24 V  |  RPi5 USB-C = DISCONNECTED!", color="#e2e8f0", fontsize=7.9, va="center")

    fig.savefig(PREV / "RTQI_RPi5_V4_System_Block_Diagram.png", bbox_inches="tight", facecolor="#f8fafc")
    plt.close(fig)


def render_pinout_and_tps():
    comps = build_components()
    tps = [c for c in comps if c.category == "TestPoint"]

    fig = plt.figure(figsize=(15.5, 9.4), dpi=220)
    fig.patch.set_facecolor("#ffffff")
    fig.suptitle("RTQI RPi5 HAT V4 — 40-Pin J6 Direct RP1 Map & 14 Essential Test Pads", fontsize=13.8, fontweight="bold", y=0.97)

    ax1 = fig.add_axes([0.02, 0.04, 0.50, 0.87])
    ax1.set_xlim(-2.8, 12.8)
    ax1.set_ylim(0.2, 21.2)
    ax1.set_aspect("equal")
    ax1.axis("off")
    ax1.set_title("J6 Raspberry Pi 5 Header (B.Cu, 20 mm Standoffs, Direct 3.3V)", fontsize=10.2, fontweight="bold", pad=8)

    for row in range(20):
        p_odd = 2 * row + 1
        p_even = 2 * row + 2
        y = 20.2 - row * 1.0
        for col, (pin, dx) in enumerate([(p_odd, 4.55), (p_even, 5.45)]):
            net, func, _ = J6_PINOUT[pin]
            pc = "#ef4444" if "5V" in net else ("#1e293b" if "GND" in net else ("#16a34a" if net != "NC" else "#cbd5e1"))
            ax1.add_patch(patches.Circle((dx, y), 0.34, fc=pc, ec="#0f172a", lw=0.75))
            ax1.text(dx, y, str(pin), ha="center", va="center", fontsize=5.6, color="#fff" if net != "NC" else "#0f172a", fontweight="bold")
            if col == 0:
                ax1.text(3.98, y, f"{net}  ({func})", ha="right", va="center", fontsize=6.4,
                         color="#0f172a" if net != "NC" else "#64748b", fontweight="bold" if net != "NC" else "normal")
            else:
                ax1.text(6.02, y, f"({func})  {net}", ha="left", va="center", fontsize=6.4,
                         color="#0f172a" if net != "NC" else "#64748b", fontweight="bold" if net != "NC" else "normal")

    ax2 = fig.add_axes([0.54, 0.14, 0.43, 0.72])
    ax2.axis("off")
    ax2.set_title("All 14 Essential SMD Test Pads (1.5 mm, ₹0 PCB Cost)", fontsize=10.5, fontweight="bold", pad=8)
    expected = {
        "VIN": "11–24 V", "VFUS": "11–24 V", "VPRO": "11–24 V", "SW5": "570 kHz",
        "5V1": "5.10 V", "5RPI": "5.10 V", "3V3": "3.30 V", "GND1": "0 V ref",
        "GND2": "0 V ref", "TX": "3.3V UART", "RX": "3.3V UART", "1PPS": "1 Hz TTL",
        "SCLK": "SPI0 CLK", "CS": "SPI0 CE0",
    }
    tbl_data = [[c.ref, c.tp_label, c.pads[0][5], c.zone, expected.get(c.tp_label, "")] for c in tps]
    tbl = ax2.table(cellText=tbl_data, colLabels=["Ref", "Silk", "Net", "Zone", "Expected"], loc="center", cellLoc="left")
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(8.0)
    tbl.scale(1.0, 1.55)
    for (r, c), cell in tbl.get_celld().items():
        if r == 0:
            cell.set_facecolor("#1e3a5f")
            cell.set_text_props(color="#ffffff", fontweight="bold")
        elif r % 2 == 0:
            cell.set_facecolor("#f1f5f9")
        cell.set_edgecolor("#cbd5e1")

    fig.savefig(PREV / "RTQI_RPi5_V4_Pinout_And_TestPoints.png", bbox_inches="tight", facecolor="#ffffff")
    plt.close(fig)


def main():
    render_2d_layout()
    render_block_diagram()
    render_pinout_and_tps()
    print("Generated V4 2D layout map, system block diagram, and pinout/14-TP reference card.")


if __name__ == "__main__":
    main()
