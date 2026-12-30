#!/usr/bin/env python3
"""Render all 8 RTQI System Architecture Diagrams into diagrams/rendered/*.png.

Uses matplotlib + Pillow (no mmdc/graphviz binary required) to generate crisp,
high-resolution (220 DPI), non-overlapping engineering diagrams strictly aligned
with SPEC.md and Planning/plan-prompt.md.
"""

from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle


REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "diagrams" / "rendered"
DPI = 220

# Consistent engineering color palette
PALETTE = {
    "bg": "#F8FAFC",
    "navy": "#0F172A",
    "slate": "#334155",
    "muted": "#64748B",
    "border": "#CBD5E1",
    "white": "#FFFFFF",
    "blue_bg": "#EFF6FF",
    "blue_bd": "#2563EB",
    "blue_hd": "#1D4ED8",
    "teal_bg": "#F0FDFA",
    "teal_bd": "#0D9488",
    "teal_hd": "#0F766E",
    "indigo_bg": "#EEF2FF",
    "indigo_bd": "#4F46E5",
    "indigo_hd": "#4338CA",
    "emerald_bg": "#ECFDF5",
    "emerald_bd": "#059669",
    "emerald_hd": "#047857",
    "amber_bg": "#FFFBEB",
    "amber_bd": "#D97706",
    "amber_hd": "#B45309",
    "rose_bg": "#FFF1F2",
    "rose_bd": "#E11D48",
    "rose_hd": "#BE123C",
    "purple_bg": "#FAF5FF",
    "purple_bd": "#7C3AED",
    "purple_hd": "#6D28D9",
    "gray_bg": "#F1F5F9",
    "gray_bd": "#64748B",
    "gray_hd": "#475569",
}


def setup_canvas(width_in, height_in, title, subtitle, xlim=(0, 100), ylim=(0, 100)):
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=DPI)
    fig.patch.set_facecolor(PALETTE["bg"])
    ax.set_facecolor(PALETTE["bg"])
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.axis("off")

    x0, x1 = xlim
    y0, y1 = ylim
    w = x1 - x0
    h = y1 - y0

    # Header band
    hdr_h = h * 0.068
    hdr_y = y1 - hdr_h - h * 0.006
    hdr = FancyBboxPatch(
        (x0 + w * 0.01, hdr_y),
        w * 0.98,
        hdr_h,
        boxstyle="round,pad=0.3,rounding_size=0.8",
        facecolor=PALETTE["navy"],
        edgecolor="none",
        zorder=2,
    )
    ax.add_patch(hdr)
    ax.text(
        x0 + w * 0.022,
        hdr_y + hdr_h * 0.63,
        title,
        color="#FFFFFF",
        fontsize=14,
        fontweight="bold",
        va="center",
        ha="left",
        zorder=3,
    )
    ax.text(
        x0 + w * 0.022,
        hdr_y + hdr_h * 0.25,
        subtitle,
        color="#CBD5E1",
        fontsize=9,
        va="center",
        ha="left",
        zorder=3,
    )
    ax.text(
        x1 - w * 0.022,
        hdr_y + hdr_h * 0.5,
        "RTQI Pothole Detection System | Jetson Nano 4GB B01 + HAT Rev2_Prod",
        color="#94A3B8",
        fontsize=8.2,
        va="center",
        ha="right",
        zorder=3,
    )

    # Footer
    ax.text(
        x0 + w * 0.012,
        y0 + h * 0.008,
        "Authoritative Baseline: SPEC.md & Planning/plan-prompt.md | Hardware items marked [UNVERIFIED] require bench/field confirmation.",
        color=PALETTE["muted"],
        fontsize=7.3,
        va="bottom",
        ha="left",
        zorder=3,
    )
    return fig, ax


def draw_group(ax, x, y, w, h, title, facecolor, edgecolor, title_color=None, fontsize=9.8, lw=1.5, ls="-", zorder=1):
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.2,rounding_size=0.7",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        linestyle=ls,
        zorder=zorder,
    )
    ax.add_patch(patch)
    tcol = title_color or edgecolor
    ax.text(
        x + 0.9,
        y + h - 0.85,
        title,
        color=tcol,
        fontsize=fontsize,
        fontweight="bold",
        va="top",
        ha="left",
        zorder=zorder + 1,
    )


def draw_card(
    ax,
    x,
    y,
    w,
    h,
    title,
    body="",
    facecolor="#FFFFFF",
    edgecolor="#334155",
    header_color=None,
    title_color=None,
    body_color="#1E293B",
    title_fs=8.8,
    body_fs=7.3,
    badge=None,
    badge_bg="#FEF3C7",
    badge_fg="#92400E",
    lw=1.3,
    ls="-",
    body_align="center",
    zorder=4,
):
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.15,rounding_size=0.55",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        linestyle=ls,
        zorder=zorder,
    )
    ax.add_patch(patch)

    if header_color:
        hdr_h = min(max(h * 0.28, 2.2), 3.3)
        hdr = FancyBboxPatch(
            (x, y + h - hdr_h),
            w,
            hdr_h,
            boxstyle="round,pad=0.15,rounding_size=0.45",
            facecolor=header_color,
            edgecolor=edgecolor,
            linewidth=lw * 0.8,
            zorder=zorder + 1,
        )
        ax.add_patch(hdr)
        ax.text(
            x + w / 2.0,
            y + h - hdr_h / 2.0,
            title,
            color="#FFFFFF",
            fontsize=title_fs,
            fontweight="bold",
            va="center",
            ha="center",
            zorder=zorder + 2,
        )
        if body:
            tx = x + w / 2.0 if body_align == "center" else x + 0.7
            ax.text(
                tx,
                y + (h - hdr_h) / 2.0,
                body,
                color=body_color,
                fontsize=body_fs,
                va="center",
                ha=body_align,
                linespacing=1.28,
                zorder=zorder + 2,
            )
    else:
        if body:
            ax.text(
                x + w / 2.0,
                y + h * 0.72,
                title,
                color=title_color or edgecolor,
                fontsize=title_fs,
                fontweight="bold",
                va="center",
                ha="center",
                zorder=zorder + 2,
            )
            tx = x + w / 2.0 if body_align == "center" else x + 0.7
            ax.text(
                tx,
                y + h * 0.34,
                body,
                color=body_color,
                fontsize=body_fs,
                va="center",
                ha=body_align,
                linespacing=1.24,
                zorder=zorder + 2,
            )
        else:
            ax.text(
                x + w / 2.0,
                y + h / 2.0,
                title,
                color=title_color or edgecolor,
                fontsize=title_fs,
                fontweight="bold",
                va="center",
                ha="center",
                linespacing=1.25,
                zorder=zorder + 2,
            )

    if badge:
        ax.text(
            x + w - 0.45,
            y + h + 0.15,
            badge,
            color=badge_fg,
            fontsize=6.3,
            fontweight="bold",
            va="center",
            ha="right",
            bbox=dict(boxstyle="round,pad=0.18", facecolor=badge_bg, edgecolor=badge_fg, linewidth=0.6),
            zorder=zorder + 4,
        )


def draw_arrow(
    ax,
    p1,
    p2,
    label="",
    color="#334155",
    lw=1.4,
    arrowstyle="-|>",
    ls="-",
    rad=0.0,
    label_pos=0.5,
    label_dx=0.0,
    label_dy=0.0,
    fontsize=7.0,
    zorder=6,
):
    arr = FancyArrowPatch(
        p1,
        p2,
        arrowstyle=arrowstyle,
        mutation_scale=11,
        linewidth=lw,
        linestyle=ls,
        color=color,
        connectionstyle=f"arc3,rad={rad}",
        zorder=zorder,
    )
    ax.add_patch(arr)
    if label:
        lx = p1[0] + (p2[0] - p1[0]) * label_pos + label_dx
        ly = p1[1] + (p2[1] - p1[1]) * label_pos + label_dy
        ax.text(
            lx,
            ly,
            label,
            color=color,
            fontsize=fontsize,
            fontweight="bold",
            va="center",
            ha="center",
            bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor=color, linewidth=0.55, alpha=0.96),
            zorder=zorder + 1,
        )


def draw_poly_arrow(ax, pts, label="", color="#334155", lw=1.4, ls="-", arrowstyle="-|>", label_pt=None, fontsize=7.0, zorder=6):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if len(pts) > 2:
        ax.plot(xs[:-1], ys[:-1], color=color, linewidth=lw, linestyle=ls, zorder=zorder)
    arr = FancyArrowPatch(
        pts[-2],
        pts[-1],
        arrowstyle=arrowstyle,
        mutation_scale=11,
        linewidth=lw,
        linestyle=ls,
        color=color,
        zorder=zorder,
    )
    ax.add_patch(arr)
    if label and label_pt is not None:
        ax.text(
            label_pt[0],
            label_pt[1],
            label,
            color=color,
            fontsize=fontsize,
            fontweight="bold",
            va="center",
            ha="center",
            bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor=color, linewidth=0.55, alpha=0.96),
            zorder=zorder + 1,
        )


def save_fig(fig, filename):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / filename
    fig.savefig(out_path, dpi=DPI, bbox_inches="tight", pad_inches=0.18, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"Rendered: {out_path}")


# ---------------------------------------------------------------------------
# 1. Overall System Architecture (5 Layers A-E)
# ---------------------------------------------------------------------------
def render_01():
    fig, ax = setup_canvas(
        18.5,
        12.5,
        "01. Overall System Architecture (5-Layer RTQI Architecture)",
        "End-to-end separation: Hardware/Edge (Layer A) -> Edge App (B) -> Central Server (C) -> Web Dashboard (D) -> Admin/Maintenance (E)",
    )

    # Layer A
    draw_group(ax, 1.5, 76.5, 97, 14.5, "LAYER A: Hardware & Edge Computing (Vehicle)", PALETTE["teal_bg"], PALETTE["teal_bd"])
    draw_card(ax, 3.0, 78.2, 16.5, 9.6, "Road Camera", "USB UVC probable\n(/dev/video*) or CSI-2\nModel/FOV/Cal UNVERIFIED",
              edgecolor=PALETTE["amber_bd"], header_color=PALETTE["amber_hd"], badge="UNVERIFIED")
    draw_card(ax, 21.5, 78.2, 15.5, 9.6, "GNSS Antenna L1/L5", "-> J1 U.FL (50 Ohm)\nVCC_RF bias via R2/L1\nModel/Gain UNVERIFIED",
              edgecolor=PALETTE["amber_bd"], header_color=PALETTE["amber_hd"], badge="UNVERIFIED")
    draw_card(ax, 39.0, 78.2, 17.0, 9.6, "Power Input Subsystem", "J3 XT30 (>11.4V, F1 5A)\nJ4 USB-C PD (15V U8 CH224K)\n5V USB will NOT start U6",
              edgecolor=PALETTE["teal_bd"], header_color=PALETTE["teal_hd"], badge="CONFIRMED", badge_bg="#DCFCE7", badge_fg="#166534")
    draw_card(ax, 58.0, 78.2, 19.5, 9.6, "RTQI_Jetson_HAT Rev2_Prod", "U1 NEO-F10N | U2 ISM330DHCX\nU3 IIS2MDCTR | U4 DS3231 RTC\nU6 5V Buck | J5 OPEN default",
              edgecolor=PALETTE["teal_bd"], header_color=PALETTE["teal_hd"], badge="CONFIRMED", badge_bg="#DCFCE7", badge_fg="#166534")
    draw_card(ax, 79.5, 78.2, 17.5, 9.6, "Jetson Nano 4GB B01", "P3449 J41 40-pin Header\nJetPack 4.6.x / Python 3.6.9\nmicroSD + GbE/Wi-Fi/LTE",
              edgecolor=PALETTE["teal_bd"], header_color=PALETTE["teal_hd"], badge="CONFIRMED", badge_bg="#DCFCE7", badge_fg="#166534")
    draw_poly_arrow(ax, [(37.0, 83.0), (37.8, 83.0), (37.8, 77.3), (57.2, 77.3), (57.2, 83.0), (58.0, 83.0)], "RF", PALETTE["teal_hd"], label_pt=(47.5, 77.3), fontsize=6.8)
    draw_arrow(ax, (56.0, 83.0), (58.0, 83.0), "", PALETTE["teal_hd"])
    draw_arrow(ax, (77.5, 83.0), (79.5, 83.0), "", PALETTE["teal_hd"], arrowstyle="<|-|>")

    # Layer B
    draw_group(ax, 1.5, 57.5, 97, 15.0, "LAYER B: Edge Application (systemd: rtqi-edge.service | Python 3.6.9-Safe)", PALETTE["blue_bg"], PALETTE["blue_bd"])
    b_cards = [
        ("Camera & FrameProc", "CameraManager\nFrameProcessor\nROI, 640x640, Blur"),
        ("AIInferenceEngine", "ONNX / TensorRT /\nUltralytics / Mock\nYOLOv8n / YOLO11n"),
        ("Tracker & Validator", "DetectionTracker (IoU)\n>=3 Frames + Cooldown\nSeverityEstimator"),
        ("GPS, Time & HAT", "GPSManager (NMEA)\nTimeSync (UTC/Mono)\nhat_sensors (IMU/RTC)"),
        ("Evidence & Event", "EvidenceManager\nOrig/Annot/Thumb\nSHA-256 + EventMgr"),
        ("Outbox & Sync", "LocalDB (SQLite WAL)\nUploadQueue (Backoff)\nServerClient & Health"),
    ]
    bx = 2.8
    bw = 14.6
    for i, (t, b) in enumerate(b_cards):
        draw_card(ax, bx + i * 16.0, 59.3, bw, 10.0, t, b, edgecolor=PALETTE["blue_bd"], header_color=PALETTE["blue_hd"], title_fs=8.3, body_fs=7.0)
    for i in range(5):
        if i != 3:
            draw_arrow(ax, (bx + bw + i * 16.0, 64.3), (bx + (i + 1) * 16.0, 64.3), "", PALETTE["blue_hd"])
    draw_poly_arrow(ax, [(bx + 3 * 16.0 + bw / 2, 59.3), (bx + 3 * 16.0 + bw / 2, 58.3), (bx + 4 * 16.0 + bw / 2, 58.3), (bx + 4 * 16.0 + bw / 2, 59.3)],
                    "GPS/IMU", PALETTE["blue_hd"], label_pt=(bx + 3.5 * 16.0 + bw / 2, 58.3), fontsize=6.5)

    # Inter A -> B (route through clear right-side/gap channels avoiding Layer B title)
    draw_arrow(ax, (11.2, 78.2), (10.1, 72.5), "UVC/CSI Frames", PALETTE["slate"], label_pos=0.55)
    draw_arrow(ax, (67.7, 78.2), (67.7, 72.5), "J6<->J41 UART/SPI0/I2C1", PALETTE["slate"], label_pos=0.55)
    draw_arrow(ax, (88.2, 78.2), (88.2, 72.5), "Host Runtime", PALETTE["slate"], label_pos=0.55)

    # Layer C
    draw_group(ax, 1.5, 38.5, 97, 14.5, "LAYER C: Central Local Server (Dedicated Mini-PC or Option B Co-Hosted Jetson)", PALETTE["indigo_bg"], PALETTE["indigo_bd"])
    c_cards = [
        ("Nginx Reverse Proxy", "HTTPS TLS 1.2/1.3\nMax Upload 10MB Guard\nRate Limiter Proxy"),
        ("FastAPI (/api/v1/*)", "Auth (JWT + PBKDF2)\n4-Role RBAC Matrix\nDevice Key Validation"),
        ("Association Engine", "Idempotent Ingestion\nHaversine 8m + Track\nPTH-YYYYMMDD-NNNN"),
        ("PostgreSQL 15+ & FS", "11 Relational Tables\nAlembic Migrations\nImmutable Originals FS"),
        ("Analytics & Exports", "10 KPIs Summary\nGeo Heatmap / Stats\nCSV, XLSX, PDF, ZIP"),
    ]
    cx = 2.8
    cw = 17.6
    for i, (t, b) in enumerate(c_cards):
        draw_card(ax, cx + i * 19.2, 40.3, cw, 9.6, t, b, edgecolor=PALETTE["indigo_bd"], header_color=PALETTE["indigo_hd"], title_fs=8.6, body_fs=7.1)
    for i in range(4):
        draw_arrow(ax, (cx + cw + i * 19.2, 45.1), (cx + (i + 1) * 19.2, 45.1), "", PALETTE["indigo_hd"])

    # Inter B -> C (avoid Layer C title on left by ending at Layer C top edge or right channel)
    draw_poly_arrow(
        ax,
        [(90.1, 59.3), (90.1, 55.2), (11.6, 55.2), (11.6, 53.0)],
        "HTTPS REST + X-Device-ID / X-Device-Key (Store-and-Forward Idempotent Sync)",
        PALETTE["rose_hd"],
        label_pt=(50.0, 55.2),
        fontsize=7.6,
    )

    # Layer D
    draw_group(ax, 1.5, 19.5, 97, 14.5, "LAYER D: Web Dashboard (dashboard/ — Vanilla HTML5 / CSS3 / ES6 Modules, No Node Build)", PALETTE["emerald_bg"], PALETTE["emerald_bd"])
    d_cards = [
        ("Interactive GIS Map", "Leaflet 1.9.4 + OSM\nMarkerCluster + Heatmap\nUnlocated (lat IS NULL)"),
        ("Evidence Viewer", "fetch() + Bearer JWT\n-> URL.createObjectURL\nOriginal Guarded by Role"),
        ("Verify & Manage", "Verify / Reject FP\nMerge / Split Entities\nResolve / Reopen / Notes"),
        ("Analytics & Exports", "10 KPI Summary Cards\nChart.js Trends & Hist\nFiltered CSV/XLSX/PDF/ZIP"),
    ]
    dx = 3.2
    dw = 22.0
    for i, (t, b) in enumerate(d_cards):
        draw_card(ax, dx + i * 24.0, 21.3, dw, 9.6, t, b, edgecolor=PALETTE["emerald_bd"], header_color=PALETTE["emerald_hd"], title_fs=8.8, body_fs=7.2)

    draw_arrow(ax, (30.8, 38.5), (30.8, 34.0), "HTTPS JSON + Bearer JWT", PALETTE["emerald_hd"], arrowstyle="<|-|>", label_pos=0.5)
    draw_arrow(ax, (88.4, 38.5), (86.2, 34.0), "Exports & KPIs", PALETTE["emerald_hd"], arrowstyle="<|-|>", label_pos=0.5)

    # Layer E
    draw_group(ax, 1.5, 3.0, 97, 12.8, "LAYER E: Administration, Observability & Maintenance", PALETTE["purple_bg"], PALETTE["purple_bd"])
    e_cards = [
        ("Device Health & Alerts", "CPU/GPU/RAM/Temp/Disk\nUpload Queue Size\nOffline Alert (>120s)"),
        ("Model & SW Registry", "model_versions Table\nAuto-Register Unknown\nONNX/TRT Tooling"),
        ("Audit & Sync Logs", "System_Audit_Logs\nUpload_Sync_Logs\nPothole_Status_History"),
        ("RBAC & Backups", "viewer/operator/rev/admin\nEncrypted pg_dump + Tar\nMaintenance Schedule"),
    ]
    for i, (t, b) in enumerate(e_cards):
        draw_card(ax, dx + i * 24.0, 4.4, dw, 8.6, t, b, edgecolor=PALETTE["purple_bd"], header_color=PALETTE["purple_hd"], title_fs=8.6, body_fs=7.1)

    draw_poly_arrow(ax, [(68.0, 38.5), (68.0, 36.2), (98.9, 36.2), (98.9, 17.5), (62.0, 17.5), (62.0, 15.8)], "", PALETTE["purple_hd"], ls="--", arrowstyle="-|>")
    ax.text(62.0, 17.5, "Governance / RBAC / Health / Backups", color=PALETTE["purple_hd"], fontsize=7.2, fontweight="bold", ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor=PALETTE["purple_hd"], lw=0.55), zorder=7)

    save_fig(fig, "01_overall_system_architecture.png")


# ---------------------------------------------------------------------------
# 2. Physical Hardware Block Diagram
# ---------------------------------------------------------------------------
def render_02():
    fig, ax = setup_canvas(
        19.5,
        13.0,
        "02. Physical Hardware Block Diagram",
        "NVIDIA Jetson Nano 4GB B01 (P3449) + RTQI_Jetson_HAT Rev2_Prod (100x79mm 4-Layer PCB, U1-U11, J1-J6, BT1)",
    )

    # Left: External Inputs & Peripherals
    draw_group(ax, 1.5, 4.0, 22.0, 87.0, "External Inputs & Peripherals", PALETTE["gray_bg"], PALETTE["gray_bd"])
    draw_card(ax, 2.8, 74.5, 19.4, 11.5, "DC Battery / Bench Supply",
              "Voltage: >11.4 V (e.g. 12.5V bench\nor 3S+ Li-ion w/ external BMS)\nSupply model UNVERIFIED",
              edgecolor=PALETTE["amber_bd"], header_color=PALETTE["amber_hd"], badge="UNVERIFIED")
    draw_card(ax, 2.8, 59.5, 19.4, 11.5, "USB-C PD Source",
              "15 V PD required (e.g. PB2030IN)\n5 V-only banks will NOT start U6\nPower bank choice UNVERIFIED",
              edgecolor=PALETTE["amber_bd"], header_color=PALETTE["amber_hd"], badge="UNVERIFIED")
    draw_card(ax, 2.8, 42.5, 19.4, 11.5, "GNSS Antenna (L1/L5)",
              "50 Ohm active/passive RF\nBiased via VCC_RF (R2/L1/D1)\nAntenna model/gain UNVERIFIED",
              edgecolor=PALETTE["amber_bd"], header_color=PALETTE["amber_hd"], badge="UNVERIFIED")
    draw_card(ax, 2.8, 22.5, 19.4, 13.5, "Road Camera",
              "USB UVC (/dev/video*) PROBABLE\nvs MIPI CSI-2\nModel, FPS, lens, shutter,\ncalibration (K, dist) UNVERIFIED",
              edgecolor=PALETTE["amber_bd"], header_color=PALETTE["amber_hd"], badge="UNVERIFIED")
    draw_card(ax, 2.8, 6.5, 19.4, 11.5, "Jetson Separate Supply",
              "5V Barrel Jack / Micro-USB\nUsed when J5 5V SEL is OPEN\n(Default safe bench config)",
              edgecolor=PALETTE["teal_bd"], header_color=PALETTE["teal_hd"], badge="CONFIRMED", badge_bg="#DCFCE7", badge_fg="#166534")

    # Center: RTQI HAT Rev2_Prod
    draw_group(ax, 25.5, 4.0, 47.0, 87.0, "RTQI_Jetson_HAT Rev2_Prod (100 x 79 mm 4-Layer PCB, 92 Assembled + 11 DNP)", PALETTE["teal_bg"], PALETTE["teal_bd"])

    # Power Subgroup
    draw_group(ax, 27.0, 48.0, 44.0, 39.0, "Power Protection, Ideal-Diode ORing & Regulation", PALETTE["rose_bg"], PALETTE["rose_bd"], fontsize=9.0)
    draw_card(ax, 28.2, 74.0, 11.8, 8.8, "J3 XT30PW-M", "VBATT_IN\nF1 5A + D4 28V TVS", edgecolor=PALETTE["rose_bd"], header_color=PALETTE["rose_hd"], title_fs=8.0, body_fs=6.9)
    draw_card(ax, 28.2, 62.5, 11.8, 8.8, "J4 USB4105-GF-A", "Power-Only USB-C\nF2 5A + D10 28V TVS", edgecolor=PALETTE["rose_bd"], header_color=PALETTE["rose_hd"], title_fs=8.0, body_fs=6.9)
    draw_card(ax, 28.2, 50.0, 11.8, 9.2, "U8 CH224K", "USB-C PD Sink\nR24 56k CFG1 -> 15V\nD9 PD_PG_N LED", edgecolor=PALETTE["rose_bd"], header_color=PALETTE["rose_hd"], title_fs=8.0, body_fs=6.8)

    draw_card(ax, 42.2, 74.0, 11.5, 8.8, "U5 LM74700+Q1", "Ideal Diode\nV_FUSED -> V_BUS", edgecolor=PALETTE["rose_bd"], header_color=PALETTE["rose_hd"], title_fs=7.8, body_fs=6.8)
    draw_card(ax, 42.2, 62.5, 11.5, 8.8, "U9 LM74700+Q2", "Ideal Diode\nUSBC_FUSED -> V_BUS", edgecolor=PALETTE["rose_bd"], header_color=PALETTE["rose_hd"], title_fs=7.8, body_fs=6.8)
    draw_card(ax, 42.2, 49.5, 13.0, 10.2, "U6 LM76005RNPR", "3.5-60V 5A Buck + L2\nR12/13 UVLO ~11.38V\n5V_SYS (TP5/6/7)", edgecolor=PALETTE["rose_bd"], header_color=PALETTE["rose_hd"], title_fs=7.8, body_fs=6.7)

    draw_card(ax, 57.0, 74.0, 12.6, 8.8, "J5 2x2 5V SEL", "OPEN BY DEFAULT\nBridges 5V_SYS <->\n5V_JETSON_HDR", edgecolor=PALETTE["amber_bd"], header_color=PALETTE["amber_hd"], title_fs=7.9, body_fs=6.7, badge="OPEN DEFAULT")
    draw_card(ax, 57.0, 62.5, 12.6, 8.8, "U7 TPS7A2033", "3.3V 300mA LDO\n5V_SYS -> 3V3_SENS\nTP8 Test Pad", edgecolor=PALETTE["teal_bd"], header_color=PALETTE["teal_hd"], title_fs=7.9, body_fs=6.8)
    draw_card(ax, 57.0, 49.5, 12.6, 10.2, "U10 & U11 TPS22917", "High-Side Load SWs\n3V3_GNSS & 3V3_IMU\nR25/27 100k PU (ON)", edgecolor=PALETTE["teal_bd"], header_color=PALETTE["teal_hd"], title_fs=7.7, body_fs=6.7)

    # Sensors Subgroup
    draw_group(ax, 27.0, 5.8, 44.0, 39.5, "GNSS, IMU, Magnetometer, RTC & Jetson Interface", PALETTE["blue_bg"], PALETTE["blue_bd"], fontsize=9.0)
    draw_card(ax, 28.2, 32.2, 12.0, 9.2, "J1 U.FL & J2", "J1: RF + R2/L1/D1 bias\nJ2: Safeboot (OPEN)\nNo LNA_EN / ant sup", edgecolor=PALETTE["blue_bd"], header_color=PALETTE["blue_hd"], title_fs=7.9, body_fs=6.8)
    draw_card(ax, 28.2, 19.5, 12.0, 9.8, "BT1 3034TR", "CR2032 Coin Holder\n-> U4.VBAT direct\n-> R11/D3 -> U1.V_BCKP", edgecolor=PALETTE["amber_bd"], header_color=PALETTE["amber_hd"], title_fs=7.9, body_fs=6.7, badge="CELL UNVERIFIED")
    draw_card(ax, 28.2, 7.2, 12.0, 9.5, "TP1-TP9 (DNP)", "Unpopulated Pads:\n1PPS, EXTINT, INT1/2,\nV_BUS, PG_5V, 5V, 3V3", edgecolor=PALETTE["gray_bd"], header_color=PALETTE["gray_hd"], title_fs=7.9, body_fs=6.6, ls="--")

    draw_card(ax, 42.2, 30.8, 13.5, 10.6, "U1 NEO-F10N-01B", "Dual-Band L1/L5 GNSS\nUART 38400 8N1 (R3/4)\nTIMEPULSE -> 1PPS\nFW UNVERIFIED", edgecolor=PALETTE["blue_bd"], header_color=PALETTE["blue_hd"], title_fs=8.0, body_fs=6.7)
    draw_card(ax, 42.2, 18.8, 13.5, 9.6, "U2 ISM330DHCXTR", "6-Axis IMU + Hub\nSPI0 Mode 3 (0x6B)\nINT1/INT2 -> J6.29/31", edgecolor=PALETTE["blue_bd"], header_color=PALETTE["blue_hd"], title_fs=7.9, body_fs=6.7)
    draw_card(ax, 42.2, 7.2, 13.5, 9.2, "U3 IIS2MDCTR", "3-Axis Magnetometer\nAux I2C 0x1E (0x40)\nCal UNVERIFIED", edgecolor=PALETTE["blue_bd"], header_color=PALETTE["blue_hd"], title_fs=7.9, body_fs=6.7)

    draw_card(ax, 57.5, 30.8, 12.2, 10.6, "U4 DS3231SN#", "Precision RTC + Temp\nI2C1 0x68 (R9/10 4.7k)\n~INT/SQW -> J6.7", edgecolor=PALETTE["blue_bd"], header_color=PALETTE["blue_hd"], title_fs=7.9, body_fs=6.8)
    draw_card(ax, 57.5, 7.2, 12.2, 21.2, "J6 ESQ-120-44-G-D", "40-Pin Bottom Header\nMates to Jetson J41\n3.3V Logic Only\n15 NC Pins (No 3V3)\nNo ID EEPROM\n8 GND Pins", edgecolor=PALETTE["indigo_bd"], header_color=PALETTE["indigo_hd"], title_fs=8.0, body_fs=7.0)

    # Right: Jetson Nano 4GB B01
    draw_group(ax, 74.5, 4.0, 24.0, 87.0, "NVIDIA Jetson Nano 4GB B01 (P3449)", PALETTE["indigo_bg"], PALETTE["indigo_bd"])
    draw_card(ax, 76.0, 68.0, 21.0, 14.5, "J41 40-Pin Expansion",
              "UART /dev/ttyTHS1\nSPI0 /dev/spidev0.0 (Jetson-IO)\nI2C1 /dev/i2c-1 (0x68)\nGPIO: PWR_EN, RST_N, INT, 1PPS",
              edgecolor=PALETTE["indigo_bd"], header_color=PALETTE["indigo_hd"], title_fs=8.4, body_fs=7.1)
    draw_card(ax, 76.0, 48.0, 21.0, 14.0, "Jetson SoC & Memory",
              "Quad Cortex-A57 + 128-core\nMaxwell GPU, 4GB LPDDR4\nJetPack 4.6.x / Python 3.6.9\nUnit Serial/Build UNVERIFIED",
              edgecolor=PALETTE["indigo_bd"], header_color=PALETTE["indigo_hd"], title_fs=8.4, body_fs=7.0, badge="UNIT UNVERIFIED")
    draw_card(ax, 76.0, 28.0, 21.0, 14.0, "Camera & Network I/O",
              "USB 3.0 Host / MIPI CSI-2\nGigabit Ethernet / Wi-Fi / LTE\nLocal microSD / NVMe",
              edgecolor=PALETTE["indigo_bd"], header_color=PALETTE["indigo_hd"], title_fs=8.4, body_fs=7.1)
    draw_card(ax, 76.0, 8.0, 21.0, 13.0, "Jetson Power Input",
              "5V Barrel Jack J25 / Micro-USB\nOR J41 Pins 2,4 (when J5 closed)\nMin 4.75V, Loaded sag UNVERIFIED",
              edgecolor=PALETTE["rose_bd"], header_color=PALETTE["rose_hd"], title_fs=8.4, body_fs=7.0)

    # Wiring Arrows
    draw_arrow(ax, (22.2, 79.5), (28.2, 78.5), "VBATT", PALETTE["rose_hd"])
    draw_arrow(ax, (22.2, 65.5), (28.2, 66.5), "15V PD", PALETTE["rose_hd"])
    draw_arrow(ax, (34.1, 62.5), (34.1, 59.2), "CC1/2", PALETTE["rose_hd"], arrowstyle="<|-|>", label_dx=2.5)
    draw_arrow(ax, (40.0, 78.5), (42.2, 78.5), "", PALETTE["rose_hd"])
    draw_arrow(ax, (40.0, 66.5), (42.2, 66.5), "", PALETTE["rose_hd"])
    draw_arrow(ax, (48.0, 74.0), (48.0, 59.7), "", PALETTE["rose_hd"])
    draw_arrow(ax, (53.7, 66.5), (54.8, 66.5), "", PALETTE["rose_hd"])
    draw_poly_arrow(ax, [(53.7, 66.5), (55.5, 66.5), (55.5, 56.5), (55.2, 56.5)], "V_BUS", PALETTE["rose_hd"], label_pt=(55.4, 61.2), fontsize=6.6)
    draw_arrow(ax, (55.2, 54.5), (57.0, 78.4), "5V_SYS", PALETTE["rose_hd"], rad=-0.12, label_pos=0.45)
    draw_arrow(ax, (55.2, 52.5), (57.0, 66.9), "", PALETTE["teal_hd"])
    draw_arrow(ax, (63.3, 62.5), (63.3, 59.7), "3V3_SENS", PALETTE["teal_hd"], label_dx=3.3)

    draw_arrow(ax, (22.2, 48.0), (28.2, 37.5), "50R RF", PALETTE["blue_hd"])
    draw_arrow(ax, (40.2, 36.8), (42.2, 36.8), "RF+SB", PALETTE["blue_hd"])
    draw_arrow(ax, (40.2, 24.5), (42.2, 33.0), "V_BCKP", PALETTE["amber_hd"], label_pos=0.45)
    draw_poly_arrow(ax, [(40.2, 27.0), (41.2, 27.0), (41.2, 29.5), (56.5, 29.5), (57.5, 33.5)], "VBAT", PALETTE["amber_hd"], label_pt=(49.0, 29.5), fontsize=6.8)
    draw_arrow(ax, (49.0, 18.8), (49.0, 16.4), "SHUB I2C", PALETTE["blue_hd"], arrowstyle="<|-|>", label_dx=3.2)

    draw_arrow(ax, (55.7, 36.0), (57.5, 22.0), "UART/1PPS", PALETTE["blue_hd"], arrowstyle="<|-|>", label_pos=0.5)
    draw_arrow(ax, (55.7, 23.6), (57.5, 18.0), "SPI0/INT", PALETTE["blue_hd"], arrowstyle="<|-|>", label_pos=0.5)
    draw_arrow(ax, (63.6, 30.8), (63.6, 28.4), "I2C1", PALETTE["blue_hd"], arrowstyle="<|-|>", label_dx=2.0)

    # Route J5 -> Jetson Power cleanly around right channel & J6 -> J41 cleanly
    draw_poly_arrow(ax, [(69.6, 78.4), (73.4, 78.4), (73.4, 15.5), (76.0, 15.5)], "5V (ONLY IF\nJ5 CLOSED)", PALETTE["amber_hd"], ls="--", label_pt=(73.4, 53.0), fontsize=6.6)
    draw_poly_arrow(ax, [(69.7, 17.8), (72.0, 17.8), (72.0, 74.5), (76.0, 74.5)], "40-Pin Mate\n(3.3V Logic)", PALETTE["indigo_hd"], arrowstyle="<|-|>", lw=2.0, label_pt=(72.0, 62.5), fontsize=6.8)
    # Route Camera -> Jetson cleanly below HAT box along y=2.6
    draw_poly_arrow(ax, [(12.5, 22.5), (12.5, 20.5), (24.5, 20.5), (24.5, 2.7), (74.0, 2.7), (74.0, 34.5), (76.0, 34.5)], "USB 3.0 / CSI-2 Camera", PALETTE["slate"], label_pt=(49.0, 2.7), fontsize=7.0)
    # Route Separate 5V Supply cleanly along y=4.6 -> Jetson Power
    draw_poly_arrow(ax, [(22.2, 6.5), (23.8, 6.5), (23.8, 4.6), (73.8, 4.6), (73.8, 11.0), (76.0, 11.0)], "5V Supply (J5 OPEN)", PALETTE["teal_hd"], label_pt=(49.0, 4.6), fontsize=7.0)

    save_fig(fig, "02_physical_hardware_block.png")


# ---------------------------------------------------------------------------
# 3. Pin Connection Diagram (J6 <-> J41 40-Pin Map)
# ---------------------------------------------------------------------------
def render_03():
    fig, ax = setup_canvas(
        19.5,
        13.5,
        "03. Pin Connection Diagram (HAT J6 ESQ-120-44-G-D <-> Jetson Nano B01 J41)",
        "Complete 40-pin physical mapping, signal direction, pull-ups, 3.3V logic rails, J5 5V SEL (OPEN), and 15 NC pins",
    )

    # Pin data: (pin_no, label, bus_type)
    # bus_type: PWR, GND, I2C, UART, SPI, GPIO, NC
    odd_pins = [
        (1, "NC (No 3.3V HAT draw)", "NC"),
        (3, "I2C_SDA (I/O, 4.7k PU R9)", "I2C"),
        (5, "I2C_SCL (Out, 4.7k PU R10)", "I2C"),
        (7, "RTC_INT_N (In, OD, 100k R8)", "GPIO"),
        (9, "GND", "GND"),
        (11, "GNSS_PWR_EN (Out, 100k R25)", "GPIO"),
        (13, "NC", "NC"),
        (15, "GNSS_RST_N (Out, Active-Low)", "GPIO"),
        (17, "NC (No 3.3V HAT draw)", "NC"),
        (19, "IMU_MOSI (Out, SPI0)", "SPI"),
        (21, "IMU_MISO (In, SPI0)", "SPI"),
        (23, "IMU_SCLK (Out, SPI0)", "SPI"),
        (25, "GND", "GND"),
        (27, "NC (No ID EEPROM)", "NC"),
        (29, "IMU_INT1 (In, U2 TP3)", "GPIO"),
        (31, "IMU_INT2 (In, U2 TP4)", "GPIO"),
        (33, "NC (V3 sibling differs)", "NC"),
        (35, "NC", "NC"),
        (37, "NC (V3 sibling differs)", "NC"),
        (39, "GND", "GND"),
    ]
    even_pins = [
        (2, "5V_JETSON_HDR (via J5 OPEN)", "PWR"),
        (4, "5V_JETSON_HDR (via J5 OPEN)", "PWR"),
        (6, "GND", "GND"),
        (8, "GNSS_RX_HOST_TX (Out, R4 100R)", "UART"),
        (10, "GNSS_TX_HOST_RX (In, R3 100R)", "UART"),
        (12, "IMU_PWR_EN (Out, 100k R27)", "GPIO"),
        (14, "GND", "GND"),
        (16, "NC", "NC"),
        (18, "NC", "NC"),
        (20, "GND", "GND"),
        (22, "NC", "NC"),
        (24, "IMU_CS_N (Out, 100k PU R7)", "SPI"),
        (26, "NC", "NC"),
        (28, "NC (No ID EEPROM)", "NC"),
        (30, "GND", "GND"),
        (32, "GNSS_1PPS (In, R1 100R TP1)", "GPIO"),
        (34, "GND", "GND"),
        (36, "NC (V3 sibling differs)", "NC"),
        (38, "NC", "NC"),
        (40, "NC", "NC"),
    ]

    bus_colors = {
        "PWR": ("#FEE2E2", "#DC2626"),
        "GND": ("#E2E8F0", "#334155"),
        "I2C": ("#DBEAFE", "#2563EB"),
        "UART": ("#CCFBF1", "#0D9488"),
        "SPI": ("#F3E8FF", "#7C3AED"),
        "GPIO": ("#FEF3C7", "#D97706"),
        "NC": ("#F8FAFC", "#94A3B8"),
    }

    # Center 40-pin header block
    draw_group(ax, 30.0, 9.5, 40.0, 81.0, "J6 (HAT) <-> J41 (Jetson Nano B01) 40-Pin Header", PALETTE["white"], PALETTE["navy"], fontsize=9.2)
    row_h = 3.55
    top_y = 83.2
    for idx in range(20):
        ry = top_y - idx * row_h
        p_odd, lbl_odd, b_odd = odd_pins[idx]
        p_ev, lbl_ev, b_ev = even_pins[idx]
        bg_o, bd_o = bus_colors[b_odd]
        bg_e, bd_e = bus_colors[b_ev]

        # Odd cell (left)
        r1 = Rectangle((31.0, ry), 18.6, row_h - 0.35, facecolor=bg_o, edgecolor=bd_o, linewidth=0.9, zorder=4)
        ax.add_patch(r1)
        ax.text(48.9, ry + (row_h - 0.35) / 2, f"{p_odd:2d}", color=bd_o, fontsize=7.6, fontweight="bold", ha="right", va="center", zorder=5)
        ax.text(31.5, ry + (row_h - 0.35) / 2, lbl_odd, color="#0F172A" if b_odd != "NC" else "#64748B", fontsize=6.9, ha="left", va="center", zorder=5)

        # Even cell (right)
        r2 = Rectangle((50.4, ry), 18.6, row_h - 0.35, facecolor=bg_e, edgecolor=bd_e, linewidth=0.9, zorder=4)
        ax.add_patch(r2)
        ax.text(51.1, ry + (row_h - 0.35) / 2, f"{p_ev:2d}", color=bd_e, fontsize=7.6, fontweight="bold", ha="left", va="center", zorder=5)
        ax.text(68.5, ry + (row_h - 0.35) / 2, lbl_ev, color="#0F172A" if b_ev != "NC" else "#64748B", fontsize=6.9, ha="right", va="center", zorder=5)

    # Left Peripheral Cards
    draw_card(ax, 2.0, 74.5, 24.5, 13.5, "U4 DS3231SN# RTC (I2C1)",
              "Addr: 0x68 | /dev/i2c-1\nSDA Pin 3, SCL Pin 5 (R9/R10 4.7k)\n~INT/SQW -> Pin 7 (R8 100k PU)\nPowered by 3V3_SENS & BT1",
              edgecolor=PALETTE["blue_bd"], header_color=PALETTE["blue_hd"], title_fs=8.5, body_fs=7.1)
    draw_card(ax, 2.0, 56.5, 24.5, 14.0, "U10 & U11 Load Switches",
              "TPS22917DBVR High-Side EN\nPin 11: GNSS_PWR_EN -> U10 (3V3_GNSS)\nPin 12: IMU_PWR_EN -> U11 (3V3_IMU)\nR25/R27 100k PU (Default ON)\nKeep undriven unless pin-safe!",
              edgecolor=PALETTE["amber_bd"], header_color=PALETTE["amber_hd"], title_fs=8.5, body_fs=7.0)
    draw_card(ax, 2.0, 41.0, 24.5, 12.0, "U1 GNSS Reset & Safeboot",
              "Pin 15: GNSS_RST_N (Active-Low)\nInternal PU on U1 RESET_N\nJ2.1: SAFEBOOT_N (Leave OPEN)",
              edgecolor=PALETTE["amber_bd"], header_color=PALETTE["amber_hd"], title_fs=8.5, body_fs=7.0)
    draw_card(ax, 2.0, 24.5, 24.5, 13.0, "U2 Programmable Interrupts",
              "Pin 29: IMU_INT1 (In, TP3)\nPin 31: IMU_INT2 (In, TP4)\n3.3V CMOS Input to Jetson\nLogical GPIO sysfs UNVERIFIED",
              edgecolor=PALETTE["amber_bd"], header_color=PALETTE["amber_hd"], title_fs=8.5, body_fs=7.0)
    draw_card(ax, 2.0, 9.5, 24.5, 12.0, "NC & Ground Reference",
              "8 GND Pins: 6, 9, 14, 20, 25, 30, 34, 39\n15 NC Pins: 1, 13, 16-18, 22, 26-28,\n33, 35-38, 40 (No 3V3, No ID EEPROM)",
              edgecolor=PALETTE["gray_bd"], header_color=PALETTE["gray_hd"], title_fs=8.5, body_fs=7.0)

    # Right Peripheral Cards
    draw_card(ax, 73.5, 74.5, 24.5, 13.5, "J5 5V SEL (OPEN DEFAULT)",
              "Pins 2,4: 5V_JETSON_HDR\nJ5 2x2 Shunt OPEN for bench test\nBridge 1-2 & 3-4 ONLY after\nload qualification & unplugging\nJetson other 5V inputs",
              edgecolor=PALETTE["rose_bd"], header_color=PALETTE["rose_hd"], title_fs=8.5, body_fs=6.9, badge="OPEN DEFAULT")
    draw_card(ax, 73.5, 53.5, 24.5, 17.0, "U1 NEO-F10N-01B GNSS",
              "UART -> /dev/ttyTHS1 (38400 8N1)\nPin 8 TX -> R4 100R -> RXD (21)\nPin 10 RX <- R3 100R <- TXD (20)\nVerify nvgetty service stopped!\nPin 32: GNSS_1PPS <- R1 100R <- TP1",
              edgecolor=PALETTE["teal_bd"], header_color=PALETTE["teal_hd"], title_fs=8.5, body_fs=7.0)
    draw_card(ax, 73.5, 29.0, 24.5, 20.5, "U2 ISM330DHCX -> U3 Magnetometer",
              "SPI0 Mode 3 (/dev/spidev0.0)\nJetson-IO pinmux config REQUIRED\nPin 19 MOSI | Pin 21 MISO\nPin 23 SCLK | Pin 24 CS_N (R7 100k)\nWHO_AM_I=0x6B (0x0F)\nAux I2C (SHUB_SCL/SDA R5/6 4.7k)\n-> U3 IIS2MDCTR (0x1E, ID 0x40)",
              edgecolor=PALETTE["purple_bd"], header_color=PALETTE["purple_hd"], title_fs=8.3, body_fs=6.9)
    draw_card(ax, 73.5, 9.5, 24.5, 16.0, "Pin Verification Legend",
              "CONFIRMED: HAT netlist & J6 map\nUNVERIFIED: Logical Tegra/sysfs\nGPIO numbers & bench pinmux\nSibling V3 HAT differs on pins:\n11 (IGN_SENSE), 12, 33, 36, 37",
              edgecolor=PALETTE["slate"], header_color=PALETTE["slate"], title_fs=8.4, body_fs=7.0)

    # Connecting arrows from pins to cards
    draw_arrow(ax, (31.0, 81.2), (26.5, 82.0), "", PALETTE["blue_bd"], arrowstyle="<|-|>")
    draw_arrow(ax, (31.0, 74.2), (26.5, 78.0), "", PALETTE["amber_bd"])
    draw_arrow(ax, (31.0, 67.2), (26.5, 65.5), "", PALETTE["amber_bd"])
    draw_arrow(ax, (31.0, 60.0), (26.5, 47.0), "", PALETTE["amber_bd"])
    draw_arrow(ax, (31.0, 35.0), (26.5, 32.0), "", PALETTE["amber_bd"])

    draw_arrow(ax, (69.0, 83.2), (73.5, 82.0), "", PALETTE["rose_bd"], ls="--", arrowstyle="<|-|>")
    draw_arrow(ax, (69.0, 72.5), (73.5, 65.0), "", PALETTE["teal_bd"], arrowstyle="<|-|>")
    draw_arrow(ax, (69.0, 31.5), (73.5, 57.5), "", PALETTE["teal_bd"], rad=0.1)
    draw_arrow(ax, (69.0, 47.0), (73.5, 41.0), "", PALETTE["purple_bd"], arrowstyle="<|-|>")

    # Bottom caution note
    ax.text(
        50.0,
        5.5,
        "SAFETY RULE (plan-prompt.md Sec 4.2): All J41/J6 signal pins are 3.3V CMOS only. Keep J5 5V SEL OPEN during bench bring-up; verify Tegra pinmux via Jetson-IO & disable nvgetty before enabling UART/SPI.",
        color="#991B1B",
        fontsize=8.0,
        fontweight="bold",
        ha="center",
        va="center",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#FEE2E2", edgecolor="#DC2626", linewidth=1.0),
        zorder=6,
    )

    save_fig(fig, "03_pin_connection_diagram.png")


# ---------------------------------------------------------------------------
# 4. Software Module Diagram
# ---------------------------------------------------------------------------
def render_04():
    fig, ax = setup_canvas(
        19.5,
        13.2,
        "04. Software Module Diagram (Edge 15+1 Modules, Central Server & Dashboard)",
        "Modular software architecture across edge/ (Python 3.6.9-safe), server/app/ (FastAPI + SQLAlchemy 2.0), and dashboard/ (Vanilla ES6)",
    )

    # Column 1: Edge Application (15+1 modules under edge/rtqi_edge/ + edge/main.py + tools)
    draw_group(ax, 1.5, 4.0, 36.5, 87.0, "Edge App (edge/main.py & edge/rtqi_edge/* — Python 3.6.9)", PALETTE["blue_bg"], PALETTE["blue_bd"], fontsize=9.0)
    draw_card(ax, 3.0, 80.5, 33.5, 6.2, "edge/main.py (Pipeline & Lifecycle Orchestrator)",
              "Graceful shutdown, thread/queue coordination, startup self-check",
              edgecolor=PALETTE["navy"], header_color=PALETTE["navy"], title_fs=8.2, body_fs=6.9)

    edge_mods = [
        ("1. rtqi_edge/camera_manager.py", "UVC/CSI/Mock capture"),
        ("2. rtqi_edge/frame_processor.py", "ROI, Letterbox, Blur"),
        ("3. rtqi_edge/ai_inference.py", "ONNX/TRT/Ultra/Mock"),
        ("4. rtqi_edge/detection_tracker.py", "IoU + >=3f + Cooldown"),
        ("5. rtqi_edge/detection_validator.py", "Filter + SeverityEstimator"),
        ("6. rtqi_edge/gps_manager.py", "NMEA GGA/RMC/GSA"),
        ("7. rtqi_edge/time_sync.py", "UTC + Monotonic + Interp"),
        ("8. rtqi_edge/evidence_manager.py", "Orig/Annot/Thumb+SHA256"),
        ("9. rtqi_edge/event_manager.py", "UUIDv4 + GPS/IMU Fusion"),
        ("10. rtqi_edge/local_db.py", "SQLite WAL + FIFO Prune"),
        ("11. rtqi_edge/upload_queue.py", "Retry + Exp Backoff"),
        ("12. rtqi_edge/server_client.py", "HTTPS REST + Device Key"),
        ("13. rtqi_edge/health_monitor.py", "CPU/GPU/RAM/Temp/FPS"),
        ("14. rtqi_edge/logging_manager.py", "Rotating Structured Logs"),
        ("15. rtqi_edge/config_manager.py", "YAML + Env Overrides"),
        ("16. rtqi_edge/hat_sensors.py", "U2 IMU / U3 Mag / U4 RTC"),
    ]
    for idx, (t, b) in enumerate(edge_mods):
        col = idx % 2
        row = idx // 2
        ex = 3.0 + col * 17.0
        ey = 71.5 - row * 7.6
        draw_card(ax, ex, ey, 16.3, 6.5, t, b, edgecolor=PALETTE["blue_bd"], title_color=PALETTE["blue_hd"], title_fs=6.5, body_fs=6.4)

    draw_card(ax, 3.0, 5.5, 33.5, 10.5, "Offline AI Tools & SQL (edge/tools/ & edge/sql/)",
              "prepare_dataset.py (sequence-grouped split) | train_model.py\nexport_onnx.py (opset=12 + trtexec) | evaluate_model.py\nedge/sql/init_edge.sql (WAL 4 tables) | edge/models/model_manifest.yaml",
              edgecolor=PALETTE["teal_bd"], header_color=PALETTE["teal_hd"], title_fs=7.8, body_fs=6.6)

    # Column 2: Central Server
    draw_group(ax, 39.8, 4.0, 32.5, 87.0, "Central Server (server/app/ — FastAPI + SQLAlchemy 2.0)", PALETTE["indigo_bg"], PALETTE["indigo_bd"], fontsize=9.2)
    draw_card(ax, 41.3, 80.5, 29.5, 6.2, "app/main.py & app/bootstrap.py (FastAPI Entrypoint)",
              "CORS, Admin Bootstrap, Mounts ../dashboard at /",
              edgecolor=PALETTE["indigo_bd"], header_color=PALETTE["indigo_hd"], title_fs=8.0, body_fs=6.9)

    draw_group(ax, 41.3, 55.5, 29.5, 23.0, "API v1 Routers (app/routers/* -> /api/v1/*)", PALETTE["white"], PALETTE["indigo_bd"], fontsize=8.3)
    routers = [
        ("auth.py", "JWT Login, /me, Users CRUD"),
        ("devices.py", "Register, Heartbeat, List"),
        ("detections.py", "Events, Batch, Evidence, GPS"),
        ("potholes.py", "List, Detail, Status, Merge/Split, File"),
        ("analytics.py & exports.py", "10 KPIs, Geo, CSV/XLSX/PDF/ZIP"),
        ("system.py", "Health & Audit Logs"),
    ]
    for idx, (t, b) in enumerate(routers):
        col = idx % 2
        row = idx // 2
        rx = 42.3 + col * 14.0
        ry = 69.2 - row * 6.3
        draw_card(ax, rx, ry, 13.4, 5.4, t, b, edgecolor=PALETTE["indigo_bd"], title_color=PALETTE["indigo_hd"], title_fs=7.1, body_fs=6.1)

    draw_group(ax, 41.3, 27.0, 29.5, 26.5, "Security & Services (app/security.py & app/services/)", PALETTE["white"], PALETTE["purple_bd"], fontsize=8.1)
    svcs = [
        ("security.py", "PyJWT + PBKDF2-SHA256 + 4-Role RBAC + Rate Limiter"),
        ("services/association.py", "Haversine 8m + Track/Head | PTH Code + Auto-Model Reg"),
        ("services/evidence_store.py", "Magic Bytes, 10MB Limit, Path Guard, SHA-256 + 409"),
        ("services/analytics, exports, audit", "10 KPIs, CSV/XLSX/PDF/ZIP, System Audit Logs"),
    ]
    for idx, (t, b) in enumerate(svcs):
        draw_card(ax, 42.3, 44.8 - idx * 5.6, 27.5, 4.9, t, b, edgecolor=PALETTE["purple_bd"], title_color=PALETTE["purple_hd"], title_fs=7.2, body_fs=6.2)

    draw_card(ax, 41.3, 5.5, 14.2, 19.0, "PostgreSQL 15+ / SQLite",
              "11 ORM Models\nAlembic Migrations\ninit_postgres.sql\nConcurrency-safe TX",
              edgecolor=PALETTE["emerald_bd"], header_color=PALETTE["emerald_hd"], title_fs=7.8, body_fs=6.7)
    draw_card(ax, 56.6, 5.5, 14.2, 19.0, "Evidence Filesystem",
              "EVIDENCE_STORAGE_ROOT\nYYYY/MM/DD/device/\nImmutable Originals\nPath Traversal Guard",
              edgecolor=PALETTE["emerald_bd"], header_color=PALETTE["emerald_hd"], title_fs=7.8, body_fs=6.7)

    # Column 3: Web Dashboard
    draw_group(ax, 74.0, 4.0, 24.5, 87.0, "Web Dashboard (dashboard/ — Vanilla ES6)", PALETTE["emerald_bg"], PALETTE["emerald_bd"], fontsize=9.2)
    dash_cards = [
        ("index.html & css/styles.css", "Responsive SPA Shell (No Node/npm build)"),
        ("js/app.js", "Tab Router, Login, Role-Aware UI, Exports"),
        ("js/api.js", "fetch() + Authorization: Bearer\n-> URL.createObjectURL(blob) for images"),
        ("js/map.js", "Leaflet 1.9.4 + MarkerCluster + Heatmap\nFilters + Skips lat IS NULL -> Unlocated Drawer"),
        ("js/pothole_detail.js", "Detail Modal, Gallery, Verify/Reject\nMerge, Split, Resolve, Remarks, Audit Log"),
        ("js/analytics.js", "10 KPI Cards, Chart.js 4.4.4 Charts\nDaily/Monthly Trends & Confidence Hist"),
        ("js/devices.js", "Device Health Table, Offline Flags (>120s)\nAdmin User CRUD & Device Registration"),
    ]
    for idx, (t, b) in enumerate(dash_cards):
        draw_card(ax, 75.5, 76.5 - idx * 10.6, 21.5, 8.8, t, b, edgecolor=PALETTE["emerald_bd"], header_color=PALETTE["emerald_hd"], title_fs=7.7, body_fs=6.5)

    # Cross-boundary arrows
    draw_arrow(ax, (38.0, 62.0), (41.3, 62.0), "HTTPS\nREST", PALETTE["rose_hd"], label_pos=0.5, fontsize=6.6)
    draw_arrow(ax, (70.8, 62.0), (75.5, 62.0), "HTTPS\nJSON/Blob", PALETTE["emerald_hd"], arrowstyle="<|-|>", label_pos=0.5, fontsize=6.6)

    save_fig(fig, "04_software_module_diagram.png")


# ---------------------------------------------------------------------------
# 5. Data Flow Diagram
# ---------------------------------------------------------------------------
def render_05():
    fig, ax = setup_canvas(
        19.5,
        11.8,
        "05. End-to-End Data Flow Diagram",
        "Deterministic data pipeline from Camera/GNSS/HAT capture through SQLite WAL offline outbox to Server Association & GIS Map",
    )

    # Stage bands
    draw_group(ax, 1.5, 49.0, 97.0, 41.5, "EDGE PIPELINE (Jetson Nano B01 — Continuous Capture & Offline-First Persistence)", PALETTE["blue_bg"], PALETTE["blue_bd"])
    draw_group(ax, 1.5, 5.0, 97.0, 40.5, "CENTRAL SERVER & GIS DASHBOARD (Validation, Deduplication, Immutable Storage & Review)", PALETTE["indigo_bg"], PALETTE["indigo_bd"])

    # Edge Top Row (Vision)
    draw_card(ax, 3.0, 74.5, 15.0, 11.5, "1. Camera", "UVC / CSI / Mock\nRaw RGB Frame +\nmonotonic_ns", edgecolor=PALETTE["amber_bd"], header_color=PALETTE["amber_hd"], title_fs=8.4, body_fs=7.0)
    draw_card(ax, 21.5, 74.5, 16.5, 11.5, "2. FrameProcessor", "Undistort (if cal)\nROI + Letterbox 640\nCLAHE + Blur Score", edgecolor=PALETTE["blue_bd"], header_color=PALETTE["blue_hd"], title_fs=8.4, body_fs=7.0)
    draw_card(ax, 41.5, 74.5, 16.5, 11.5, "3. AIInferenceEngine", "ONNX / TRT / Mock\nCandidate BBoxes\nConf + Class", edgecolor=PALETTE["blue_bd"], header_color=PALETTE["blue_hd"], title_fs=8.4, body_fs=7.0)
    draw_card(ax, 61.5, 74.5, 17.0, 11.5, "4. DetectionTracker", "IoU + Centroid/Kalman\nmin_consecutive >= 3\nSpatial/Time Cooldown", edgecolor=PALETTE["blue_bd"], header_color=PALETTE["blue_hd"], title_fs=8.4, body_fs=7.0)
    draw_card(ax, 81.5, 74.5, 15.5, 11.5, "5. Validator & Sev", "Conf/NMS/Area Filter\nSeverityEstimator\n(calibrated vs visual)", edgecolor=PALETTE["blue_bd"], header_color=PALETTE["blue_hd"], title_fs=8.4, body_fs=7.0)

    draw_arrow(ax, (18.0, 80.2), (21.5, 80.2), "Raw", PALETTE["blue_hd"])
    draw_arrow(ax, (38.0, 80.2), (41.5, 80.2), "Proc", PALETTE["blue_hd"])
    draw_arrow(ax, (58.0, 80.2), (61.5, 80.2), "Cands", PALETTE["blue_hd"])
    draw_arrow(ax, (78.5, 80.2), (81.5, 80.2), "Conf", PALETTE["blue_hd"])

    # Edge Bottom Row (Sensors -> Fusion -> Outbox -> Upload)
    draw_card(ax, 3.0, 52.0, 16.5, 12.5, "U1 GNSS & HAT", "NEO-F10N NMEA UART\nU2/U3 IMU (Z-peak)\nU4 DS3231 RTC", edgecolor=PALETTE["teal_bd"], header_color=PALETTE["teal_hd"], title_fs=8.3, body_fs=6.9)
    draw_card(ax, 22.5, 52.0, 18.0, 12.5, "6. TimeSync & GPSMgr", "exact_sync / interpolated\n/ nearest / unavailable\nNever fabricate coords!", edgecolor=PALETTE["teal_bd"], header_color=PALETTE["teal_hd"], title_fs=8.3, body_fs=6.9)
    draw_card(ax, 43.5, 52.0, 17.5, 12.5, "7. Event & Evidence", "UUIDv4 + Idemp Key\nOriginal (unaltered) +\nAnnot/Thumb + SHA-256", edgecolor=PALETTE["purple_bd"], header_color=PALETTE["purple_hd"], title_fs=8.3, body_fs=6.9)
    draw_card(ax, 64.0, 52.0, 16.5, 12.5, "8. SQLite WAL Outbox", "edge_detection_events\nedge_evidence_files\nedge_gps_observations", edgecolor=PALETTE["navy"], header_color=PALETTE["navy"], title_fs=8.2, body_fs=6.9)
    draw_card(ax, 83.0, 52.0, 14.0, 12.5, "9. UploadQueue", "Exp Backoff Retry\nevent_synced->completed\nFIFO Completed Prune", edgecolor=PALETTE["rose_bd"], header_color=PALETTE["rose_hd"], title_fs=8.2, body_fs=6.8)

    draw_arrow(ax, (19.5, 58.2), (22.5, 58.2), "NMEA", PALETTE["teal_hd"])
    draw_arrow(ax, (40.5, 58.2), (43.5, 58.2), "GPS/UTC", PALETTE["teal_hd"])
    draw_arrow(ax, (61.0, 58.2), (64.0, 58.2), "Atomic TX", PALETTE["navy"])
    draw_arrow(ax, (80.5, 58.2), (83.0, 58.2), "Queue", PALETTE["rose_hd"])
    draw_poly_arrow(ax, [(89.2, 74.5), (89.2, 68.5), (52.2, 68.5), (52.2, 64.5)], "Validated Event", PALETTE["purple_hd"], label_pt=(71.0, 68.5), fontsize=7.0)
    draw_poly_arrow(ax, [(29.7, 74.5), (29.7, 70.8), (49.0, 70.8), (49.0, 64.5)], "Raw Frame -> Evidence", PALETTE["slate"], ls="--", label_pt=(39.5, 70.8), fontsize=6.8)

    # Server & Dashboard
    draw_card(ax, 76.0, 27.5, 20.5, 13.0, "10. FastAPI Ingestion", "/detection-events, /evidence\n/gps-observations, /heartbeat\nRate Limit + Magic/SHA-256", edgecolor=PALETTE["indigo_bd"], header_color=PALETTE["indigo_hd"], title_fs=8.3, body_fs=6.9)
    draw_card(ax, 51.0, 27.5, 21.0, 13.0, "11. Association Engine", "Haversine 8m + Class + Accuracy\n+ Track/Time/Heading Split\nPTH-YYYYMMDD-NNNN + Auto-Model", edgecolor=PALETTE["indigo_bd"], header_color=PALETTE["indigo_hd"], title_fs=8.3, body_fs=6.8)
    draw_card(ax, 27.0, 27.5, 20.0, 13.0, "12. PostgreSQL & FS", "11 Tables (Pothole_Entities,\nDetection_Events, Images...)\nImmutable Evidence Storage", edgecolor=PALETTE["emerald_bd"], header_color=PALETTE["emerald_hd"], title_fs=8.3, body_fs=6.9)
    draw_card(ax, 3.0, 27.5, 20.5, 13.0, "13. GIS Map & Review", "Leaflet Map (Cluster + Heat)\nSkips lat IS NULL -> Unlocated\nBearer-Blob + Verify/Resolve", edgecolor=PALETTE["emerald_bd"], header_color=PALETTE["emerald_hd"], title_fs=8.3, body_fs=6.9)

    # Bottom Analytics/Export box
    draw_card(ax, 27.0, 8.0, 45.0, 13.5, "14. Analytics, Exports & Audit History",
              "10 KPI Summary | Daily/Monthly Trends | Confidence Histogram | Repeat Observations\nFiltered Exports: CSV, Excel (.xlsx), PDF (ReportLab), ZIP Image Archive + manifest.csv\nImmutable Pothole_Status_History & System_Audit_Logs",
              edgecolor=PALETTE["purple_bd"], header_color=PALETTE["purple_hd"], title_fs=8.5, body_fs=7.1)

    draw_arrow(ax, (90.0, 52.0), (86.2, 40.5), "HTTPS + Idempotency Key\n(201/200 ACK)", PALETTE["rose_hd"], arrowstyle="<|-|>", label_pos=0.5)
    draw_arrow(ax, (76.0, 34.0), (72.0, 34.0), "", PALETTE["indigo_hd"])
    draw_arrow(ax, (51.0, 34.0), (47.0, 34.0), "Write", PALETTE["emerald_hd"])
    draw_arrow(ax, (27.0, 34.0), (23.5, 34.0), "JSON/Blob", PALETTE["emerald_hd"])
    draw_arrow(ax, (37.0, 27.5), (42.0, 21.5), "Query/Log", PALETTE["purple_hd"], arrowstyle="<|-|>")
    draw_arrow(ax, (27.0, 14.8), (13.2, 27.5), "KPIs/Exports", PALETTE["purple_hd"], rad=-0.12)

    save_fig(fig, "05_data_flow_diagram.png")


# ---------------------------------------------------------------------------
# 6. Database ER Diagram (All 11 Server Tables)
# ---------------------------------------------------------------------------
def render_06():
    fig, ax = setup_canvas(
        20.5,
        14.2,
        "06. Central Server Database ER Diagram (All 11 Entities — SPEC.md Sec 2.4)",
        "PostgreSQL 15+ (Production) / SQLite (Dev & Tests) | UUIDv4 String(36) Primary Keys | Alembic Schema Migrations",
    )

    # Row 1 (y=63..89)
    draw_card(
        ax, 2.0, 64.5, 20.5, 23.5, "3. users",
        "PK id: String(36)\nUK username: String(64)\nUK email: String(128)\n   full_name: String(128)\n   password_hash: String(256)\n   role: String(32) [user_role]\n   is_active: Boolean\n   last_login_at, created_at",
        edgecolor=PALETTE["purple_bd"], header_color=PALETTE["purple_hd"], body_align="left", title_fs=8.8, body_fs=6.8
    )
    draw_card(
        ax, 26.5, 64.5, 21.5, 23.5, "8. pothole_status_history",
        "PK id: String(36)\nFK pothole_id -> pothole_entities.id\nFK changed_by_user_id -> users.id\n   previous_status, new_status\n   previous_verification, new_verif\n   previous_severity, new_severity\n   remarks, maintenance_notes\n   changed_at: DateTime(TZ)",
        edgecolor=PALETTE["purple_bd"], header_color=PALETTE["purple_hd"], body_align="left", title_fs=8.6, body_fs=6.8
    )
    draw_card(
        ax, 52.0, 58.5, 23.5, 30.0, "4. pothole_entities",
        "PK id: String(36)\nUK pothole_code: PTH-YYYYMMDD-NNNN\nFK primary_device_id -> devices.device_id\n   primary_evidence_id (App-Ref -> images)\nFK merged_into_id -> pothole_entities.id\n   latitude, longitude: Float (Nullable)\n   location_accuracy_m, road_segment\n   status [pothole_status], verification_status\n   estimated_visual_severity, verified_phys_sev\n   severity_basis, max_confidence, obs_count\n   first_observed_at, last_observed_at",
        edgecolor=PALETTE["emerald_bd"], header_color=PALETTE["emerald_hd"], body_align="left", title_fs=8.8, body_fs=6.7
    )
    draw_card(
        ax, 79.0, 62.0, 19.5, 26.5, "1. devices",
        "PK id: String(36)\nUK device_id: String(64)\n   name, hardware_model\n   vehicle_id, api_key_hash\n   status [device_status]\n   software_version\n   active_model_version\n   camera_id, config_json\n   last_heartbeat_at, last_sync_at",
        edgecolor=PALETTE["blue_bd"], header_color=PALETTE["blue_hd"], body_align="left", title_fs=8.8, body_fs=6.8
    )

    # Row 2 (y=28..54)
    draw_card(
        ax, 2.0, 32.0, 20.5, 23.5, "2. model_versions",
        "PK id: String(36)\nUK version_tag: String(64)\n   architecture, framework\n   input_width, input_height (640)\n   precision_score, recall_score\n   f1_score, map50, map50_95\n   artifact_checksum, is_active\n   notes, created_at",
        edgecolor=PALETTE["indigo_bd"], header_color=PALETTE["indigo_hd"], body_align="left", title_fs=8.8, body_fs=6.8
    )
    draw_card(
        ax, 26.5, 27.0, 23.0, 30.0, "5. detection_events",
        "PK id: String(36)\nUK idempotency_key: String(64)\nFK pothole_id -> pothole_entities.id\nFK device_id -> devices.device_id\nFK model_version_id -> model_versions.id\n   model_version_tag, camera_id\n   frame_id, track_id, detection_class\n   confidence, bbox_x1..y2, frame_w/h\n   captured_at, detection_status\n   estimated_visual_severity, sev_score\n   lat, lon, alt, gps_fix_status, hdop\n   location_assignment_method, imu_z_peak",
        edgecolor=PALETTE["indigo_bd"], header_color=PALETTE["indigo_hd"], body_align="left", title_fs=8.8, body_fs=6.6
    )
    draw_card(
        ax, 53.5, 29.0, 21.5, 26.0, "6. detection_images",
        "PK id: String(36)\nFK event_id -> detection_events.id\nFK pothole_id -> pothole_entities.id\nUK variant (event_id, variant)\n   storage_path: String(512)\n   file_name, mime_type\n   file_size_bytes, sha256_checksum\n   width_px, height_px, metadata_json\n   is_immutable: Boolean (True)\n   uploaded_at: DateTime(TZ)",
        edgecolor=PALETTE["emerald_bd"], header_color=PALETTE["emerald_hd"], body_align="left", title_fs=8.8, body_fs=6.7
    )
    draw_card(
        ax, 79.0, 31.0, 19.5, 24.0, "7. gps_observations",
        "PK id: String(36)\nUK idempotency_key: String(64)\nFK device_id -> devices.device_id\n   observed_at: DateTime(TZ)\n   latitude, longitude, altitude_m\n   fix_status, satellites_used\n   hdop, speed_mps, heading_deg\n   source, received_at",
        edgecolor=PALETTE["teal_bd"], header_color=PALETTE["teal_hd"], body_align="left", title_fs=8.8, body_fs=6.8
    )

    # Row 3 (y=4..24)
    draw_card(
        ax, 2.0, 4.5, 23.0, 19.5, "10. system_audit_logs",
        "PK id: String(36)\n   actor_type (user/device/system)\n   actor_id: String(64)\n   action (verify/merge/split/login)\n   resource_type, resource_id\n   details_json, ip_address\n   created_at: DateTime(TZ)",
        edgecolor=PALETTE["slate"], header_color=PALETTE["slate"], body_align="left", title_fs=8.6, body_fs=6.8
    )
    draw_card(
        ax, 28.0, 4.5, 23.5, 19.5, "11. upload_synchronization_logs",
        "PK id: String(36)\nFK device_id -> devices.device_id\n   event_id, evidence_id (nullable)\n   idempotency_key: String(64)\n   operation (event/batch/evidence/gps)\n   sync_status, http_status\n   error_message, created_at",
        edgecolor=PALETTE["rose_bd"], header_color=PALETTE["rose_hd"], body_align="left", title_fs=8.4, body_fs=6.8
    )
    draw_card(
        ax, 54.5, 4.5, 22.0, 19.5, "9. device_health_logs",
        "PK id: String(36)\nFK device_id -> devices.device_id\n   recorded_at: DateTime(TZ)\n   cpu_pct, gpu_pct, ram_pct, temp_c\n   storage_free_mb, camera/gps_status\n   inference_fps, latency_ms\n   upload_queue_size, last_sync_at",
        edgecolor=PALETTE["blue_bd"], header_color=PALETTE["blue_hd"], body_align="left", title_fs=8.6, body_fs=6.8
    )
    draw_card(
        ax, 79.0, 4.5, 19.5, 19.5, "Core Distinction",
        "Pothole_Entity:\n  Unique physical pothole\nDetection_Event:\n  Single frame/track pass\nDetection_Image:\n  Immutable evidence file\nGPS_Observation:\n  Time-series GNSS sample",
        edgecolor=PALETTE["amber_bd"], header_color=PALETTE["amber_hd"], body_align="left", title_fs=8.6, body_fs=6.8
    )

    # Relationships
    draw_arrow(ax, (22.5, 76.0), (26.5, 76.0), "1:N", PALETTE["purple_hd"], label_pos=0.5, fontsize=6.8)
    draw_arrow(ax, (52.0, 76.0), (48.0, 76.0), "1:N", PALETTE["emerald_hd"], label_pos=0.5, fontsize=6.8)
    draw_arrow(ax, (79.0, 75.0), (75.5, 75.0), "1:N", PALETTE["blue_hd"], label_pos=0.5, fontsize=6.8)
    # Self-FK merged_into_id
    draw_poly_arrow(ax, [(68.0, 88.5), (68.0, 91.0), (57.0, 91.0), (57.0, 88.5)], "merged_into_id (0..1:N)", PALETTE["emerald_hd"], label_pt=(62.5, 91.0), fontsize=6.6)
    # Model -> Events
    draw_arrow(ax, (22.5, 43.0), (26.5, 43.0), "1:N", PALETTE["indigo_hd"], label_pos=0.5, fontsize=6.8)
    # Pothole -> Events
    draw_poly_arrow(ax, [(52.0, 62.0), (50.8, 62.0), (50.8, 50.0), (49.5, 50.0)], "1:N", PALETTE["emerald_hd"], label_pt=(50.8, 56.0), fontsize=6.8)
    # Events -> Images
    draw_arrow(ax, (49.5, 41.5), (53.5, 41.5), "1:N", PALETTE["indigo_hd"], label_pos=0.5, fontsize=6.8)
    # Pothole -> Images
    draw_arrow(ax, (64.2, 58.5), (64.2, 55.0), "1:N", PALETTE["emerald_hd"], label_pos=0.5, fontsize=6.6)
    # App-ref primary_evidence_id
    draw_arrow(ax, (75.5, 65.0), (75.0, 48.0), "primary_evid\n(app-ref)", PALETTE["amber_hd"], ls="--", rad=-0.22, label_pos=0.5, fontsize=6.4)
    # Devices -> Events (cleanly above row 2)
    draw_poly_arrow(ax, [(79.0, 64.0), (77.0, 64.0), (77.0, 56.7), (46.0, 56.7), (46.0, 57.0)], "1:N", PALETTE["blue_hd"], label_pt=(77.0, 60.5), fontsize=6.6)
    # Devices -> GPS Obs
    draw_arrow(ax, (88.7, 62.0), (88.7, 55.0), "1:N", PALETTE["teal_hd"], label_pos=0.5, fontsize=6.8)
    # Devices -> Health Logs
    draw_poly_arrow(ax, [(98.5, 65.0), (99.4, 65.0), (99.4, 25.0), (65.5, 25.0), (65.5, 24.0)], "1:N", PALETTE["blue_hd"], label_pt=(99.0, 27.5), fontsize=6.5)
    # Devices -> Upload Sync Logs
    draw_poly_arrow(ax, [(79.0, 63.0), (77.6, 63.0), (77.6, 26.3), (39.8, 26.3), (39.8, 24.0)], "1:N", PALETTE["rose_hd"], label_pt=(52.0, 26.3), fontsize=6.5)

    save_fig(fig, "06_database_er_diagram.png")


# ---------------------------------------------------------------------------
# 7. Deployment Architecture (Option A vs Option B)
# ---------------------------------------------------------------------------
def render_07():
    fig, ax = setup_canvas(
        19.5,
        12.0,
        "07. Deployment & Network Architecture (Option A Central Server vs Option B Single-Node)",
        "Production-recommended Multi-Vehicle Central Mini-PC topology (Option A) with TLS, Nginx, systemd & encrypted backups",
    )

    # Option A Container
    draw_group(ax, 1.5, 23.0, 97.0, 67.5, "OPTION A (RECOMMENDED): Distributed Edge Fleet + Central Local Server (Mini-PC)", PALETTE["blue_bg"], PALETTE["blue_bd"], fontsize=9.8)

    # Vehicle Edge Node
    draw_group(ax, 3.0, 25.5, 24.0, 59.5, "Vehicle Edge Node(s) (1..N)", PALETTE["white"], PALETTE["teal_bd"], fontsize=9.0)
    draw_card(ax, 4.5, 67.0, 21.0, 12.5, "Jetson Nano 4GB B01",
              "JetPack 4.6.x / L4T R32.7.6\nPython 3.6.9 + CUDA/TensorRT\nRTQI HAT Rev2_Prod + Camera",
              edgecolor=PALETTE["teal_bd"], header_color=PALETTE["teal_hd"], title_fs=8.3, body_fs=6.9)
    draw_card(ax, 4.5, 49.0, 21.0, 13.5, "systemd: rtqi-edge.service",
              "Auto-start on boot, Restart=always\nNative Python (no Docker overhead)\nInference + Tracker + Heartbeat",
              edgecolor=PALETTE["blue_bd"], header_color=PALETTE["blue_hd"], title_fs=8.2, body_fs=6.9)
    draw_card(ax, 4.5, 28.0, 21.0, 16.0, "Local Persistent Storage",
              "SQLite WAL Outbox (4 tables)\nEvidence Cache (/var/lib/rtqi-edge)\nFIFO prune ONLY completed >=80%\nSurvives sudden power loss",
              edgecolor=PALETTE["navy"], header_color=PALETTE["navy"], title_fs=8.2, body_fs=6.9)
    draw_arrow(ax, (15.0, 67.0), (15.0, 62.5), "", PALETTE["teal_hd"])
    draw_arrow(ax, (15.0, 49.0), (15.0, 44.0), "WAL TX", PALETTE["navy"], arrowstyle="<|-|>", label_dx=3.0)

    # Network Boundary
    draw_group(ax, 29.0, 36.0, 17.0, 40.0, "Network Transport", PALETTE["rose_bg"], PALETTE["rose_bd"], fontsize=8.8)
    draw_card(ax, 30.2, 57.5, 14.6, 13.5, "Wi-Fi / 4G LTE / LAN",
              "Unreliable field link\nStore-and-forward queue\nExponential backoff",
              edgecolor=PALETTE["rose_bd"], header_color=PALETTE["rose_hd"], title_fs=8.0, body_fs=6.8)
    draw_card(ax, 30.2, 39.0, 14.6, 14.5, "Security Boundary",
              "HTTPS TLS 1.2 / 1.3\nX-Device-ID & X-Device-Key\nIdempotency-Key retries\nRate-Limited endpoints",
              edgecolor=PALETTE["rose_bd"], header_color=PALETTE["rose_hd"], title_fs=8.0, body_fs=6.7)

    # Central Server
    draw_group(ax, 48.0, 25.5, 31.5, 59.5, "Central Local Server (Mini-PC / Ubuntu LTS)", PALETTE["indigo_bg"], PALETTE["indigo_bd"], fontsize=9.0)
    draw_card(ax, 49.5, 67.5, 28.5, 12.0, "Nginx Reverse Proxy (:80 -> :443 TLS)",
              "TLS termination, static caching, 10MB body guard\nForwards /api/v1/* & / to Uvicorn",
              edgecolor=PALETTE["indigo_bd"], header_color=PALETTE["indigo_hd"], title_fs=8.2, body_fs=6.9)
    draw_card(ax, 49.5, 51.0, 28.5, 12.5, "systemd: rtqi-server.service",
              "FastAPI + Uvicorn (Python 3.10+)\nServes /api/v1/* + Static dashboard/\nAlembic DB migrations + OpenAPI",
              edgecolor=PALETTE["indigo_bd"], header_color=PALETTE["indigo_hd"], title_fs=8.2, body_fs=6.9)
    draw_card(ax, 49.5, 36.0, 13.6, 11.5, "PostgreSQL 15+",
              "11 Tables\nACID + Indexes\nLocalhost/LAN ACL",
              edgecolor=PALETTE["emerald_bd"], header_color=PALETTE["emerald_hd"], title_fs=7.9, body_fs=6.7)
    draw_card(ax, 64.4, 36.0, 13.6, 11.5, "Evidence Root",
              "/opt/rtqi/server/data/evidence\nImmutable Originals\nSHA-256 Verified",
              edgecolor=PALETTE["emerald_bd"], header_color=PALETTE["emerald_hd"], title_fs=7.9, body_fs=6.4)
    draw_card(ax, 49.5, 27.0, 28.5, 6.8, "Encrypted Backup Cron (backup_db.sh: OpenSSL AES-256)",
              "Automated daily DB + Evidence snapshots (.tar.gz.enc + .sha256)",
              edgecolor=PALETTE["purple_bd"], header_color=PALETTE["purple_hd"], title_fs=7.7, body_fs=6.6)

    draw_arrow(ax, (63.7, 67.5), (63.7, 63.5), "127.0.0.1:8000", PALETTE["indigo_hd"], label_dx=5.2, fontsize=6.6)
    draw_arrow(ax, (56.3, 51.0), (56.3, 47.5), "", PALETTE["emerald_hd"], arrowstyle="<|-|>")
    draw_arrow(ax, (71.2, 51.0), (71.2, 47.5), "", PALETTE["emerald_hd"], arrowstyle="<|-|>")
    draw_arrow(ax, (56.3, 36.0), (56.3, 33.8), "", PALETTE["purple_hd"])
    draw_arrow(ax, (71.2, 36.0), (71.2, 33.8), "", PALETTE["purple_hd"])

    # Client Browsers
    draw_group(ax, 81.5, 36.0, 15.5, 40.0, "Clients (LAN / VPN)", PALETTE["emerald_bg"], PALETTE["emerald_bd"], fontsize=8.8)
    draw_card(ax, 82.8, 56.5, 13.0, 14.5, "Municipal Reviewer",
              "Leaflet GIS Map\nBearer-Blob Evidence\nVerify/Merge/Split",
              edgecolor=PALETTE["emerald_bd"], header_color=PALETTE["emerald_hd"], title_fs=7.9, body_fs=6.7)
    draw_card(ax, 82.8, 39.0, 13.0, 14.0, "Operator / Admin",
              "Resolve / Remarks\nDevice Health >120s\nRBAC & Exports",
              edgecolor=PALETTE["emerald_bd"], header_color=PALETTE["emerald_hd"], title_fs=7.9, body_fs=6.7)

    # Inter-node arrows
    draw_arrow(ax, (25.5, 55.8), (30.2, 64.0), "Sync", PALETTE["rose_hd"], arrowstyle="<|-|>")
    draw_arrow(ax, (44.8, 64.0), (49.5, 73.0), "HTTPS", PALETTE["rose_hd"], arrowstyle="<|-|>")
    draw_arrow(ax, (82.8, 63.5), (78.0, 73.5), "HTTPS + JWT", PALETTE["emerald_hd"], arrowstyle="<|-|>", label_pos=0.5)
    draw_arrow(ax, (82.8, 46.0), (78.0, 71.0), "", PALETTE["emerald_hd"], arrowstyle="<|-|>")

    # Option B Comparison Panel
    draw_group(ax, 1.5, 4.0, 97.0, 16.5, "OPTION B COMPARISON: Single-Node Co-Hosted Jetson Nano 4GB (Bench / Single-Vehicle Demo Only)", PALETTE["amber_bg"], PALETTE["amber_bd"], fontsize=9.3)
    draw_card(ax, 3.0, 5.8, 30.0, 11.0, "Co-Hosted Topology",
              "Single Jetson Nano 4GB B01 hosts:\nrtqi-edge + Uvicorn + Nginx + SQLite/PG\nNo external server hardware required",
              edgecolor=PALETTE["amber_bd"], header_color=PALETTE["amber_hd"], title_fs=8.2, body_fs=6.9)
    draw_card(ax, 35.0, 5.8, 31.0, 11.0, "Resource & Scaling Trade-offs",
              "4GB shared RAM contention (CUDA + DB + API)\nLoaded memory headroom UNVERIFIED\nSingle-point failure; no multi-vehicle aggregation",
              edgecolor=PALETTE["amber_bd"], header_color=PALETTE["amber_hd"], title_fs=8.2, body_fs=6.9, badge="HEADROOM UNVERIFIED")
    draw_card(ax, 68.0, 5.8, 29.0, 11.0, "Architectural Decision",
              "Option A Selected for Production:\nIsolates real-time inference from DB/UI load,\nsupports 1..N vehicles & reliable storage.",
              edgecolor=PALETTE["emerald_bd"], header_color=PALETTE["emerald_hd"], title_fs=8.2, body_fs=6.9)

    save_fig(fig, "07_deployment_architecture.png")


# ---------------------------------------------------------------------------
# 8. End-to-End Sequence Diagram
# ---------------------------------------------------------------------------
def render_08():
    fig, ax = setup_canvas(
        19.5,
        13.8,
        "08. End-to-End Operational Sequence Diagram",
        "Capture -> AI Confirmation -> GPS Sync -> Atomic SQLite Outbox -> Offline Backoff -> Idempotent Event & Evidence Sync -> Dashboard Review",
    )

    actors = [
        ("Camera &\nHAT (U1-U4)", 7.5, PALETTE["teal_hd"]),
        ("Edge Pipeline\n(FP/AI/Track/Val)", 21.5, PALETTE["blue_hd"]),
        ("Evidence &\nEvent Manager", 35.5, PALETTE["purple_hd"]),
        ("SQLite WAL\nOutbox", 49.5, PALETTE["navy"]),
        ("UploadQueue &\nServerClient", 63.5, PALETTE["rose_hd"]),
        ("FastAPI Server\n+ PG + FS", 78.0, PALETTE["indigo_hd"]),
        ("Web Dashboard\n(Reviewer)", 92.5, PALETTE["emerald_hd"]),
    ]

    top_box_y = 85.0
    bot_y = 5.5
    for name, cx, col in actors:
        draw_card(ax, cx - 5.8, top_box_y, 11.6, 5.5, name, facecolor=col, edgecolor=col, title_color="#FFFFFF", title_fs=7.7)
        ax.plot([cx, cx], [top_box_y, bot_y], color="#94A3B8", linestyle="--", linewidth=1.1, zorder=1)
        draw_card(ax, cx - 4.8, bot_y - 2.3, 9.6, 2.3, name.replace("\n", " "), facecolor="#F1F5F9", edgecolor=col, title_color=col, title_fs=6.4)

    def seq_msg(y, x1, x2, text, color="#1E293B", ls="-", arrowstyle="-|>", self_loop=False):
        if self_loop:
            draw_poly_arrow(ax, [(x1, y), (x1 + 4.5, y), (x1 + 4.5, y - 2.2), (x1, y - 2.2)], text, color=color, ls=ls, label_pt=(x1 + 5.5, y - 1.1), fontsize=6.8)
        else:
            draw_arrow(ax, (x1, y), (x2, y), text, color=color, ls=ls, arrowstyle=arrowstyle, label_pos=0.5, label_dy=1.15, fontsize=6.9)

    # Sequence steps
    seq_msg(81.0, 7.5, 21.5, "1. Frame + monotonic_ns + NMEA/IMU", PALETTE["teal_hd"])
    seq_msg(76.8, 21.5, 21.5, "2. Preprocess -> AI -> Tracker (>=3f, cooldown)\n+ SeverityEstimator + TimeSync", PALETTE["blue_hd"], self_loop=True)
    seq_msg(71.2, 21.5, 35.5, "3. Confirmed Detection + GPS/IMU Context", PALETTE["purple_hd"])
    seq_msg(67.2, 35.5, 35.5, "4. Save orig/annot/thumb + SHA-256", PALETTE["purple_hd"], self_loop=True)
    seq_msg(62.2, 35.5, 49.5, "5. Atomic TX: INSERT event(pending) + evidence(pending)", PALETTE["navy"])

    # Alt block 1: Offline outage
    draw_group(ax, 43.0, 50.0, 41.0, 9.2, "ALT: Network Unavailable (Offline-First Protection)", PALETTE["rose_bg"], PALETTE["rose_bd"], fontsize=7.8, ls="--", zorder=2)
    seq_msg(55.5, 63.5, 78.0, "6. POST /detection-events (Timeout / Down)", PALETTE["rose_hd"], ls="--", arrowstyle="-|>")
    seq_msg(51.8, 63.5, 49.5, "7. sync_status='retry_scheduled', retry_count++ (NEVER delete)", PALETTE["rose_hd"])

    # Connectivity restored
    draw_group(ax, 43.0, 20.5, 42.5, 28.0, "Connectivity Restored: Exponential Backoff & Idempotent Two-Phase Sync", PALETTE["indigo_bg"], PALETTE["indigo_bd"], fontsize=7.8, zorder=2)
    seq_msg(44.8, 63.5, 78.0, "8. POST /api/v1/detection-events (idempotency_key)", PALETTE["indigo_hd"])
    draw_poly_arrow(ax, [(78.0, 41.8), (81.5, 41.8), (81.5, 39.2), (78.0, 39.2)], "9. Validate, Auto-Model,\nHaversine/Track Assoc", PALETTE["indigo_hd"], label_pt=(77.8, 40.5), fontsize=6.6)
    seq_msg(35.8, 78.0, 63.5, "10. 201 Created / 200 duplicate_ignored {pothole_id, code}", PALETTE["indigo_hd"], ls="--")
    seq_msg(32.5, 63.5, 49.5, "11. UPDATE sync_status='event_synced', server_pothole_id", PALETTE["navy"])

    # Loop evidence
    draw_group(ax, 43.8, 21.5, 40.5, 9.2, "LOOP: For variant in [original, annotated, thumbnail]", PALETTE["white"], PALETTE["purple_bd"], fontsize=7.2, ls=":", zorder=3)
    draw_arrow(ax, (63.5, 26.6), (78.0, 26.6), "12. POST /api/v1/detection-events/{event_id}/evidence -> 201/200", PALETTE["purple_hd"], ls="-", arrowstyle="-|>", label_pos=0.5, label_dy=1.15, fontsize=6.1)
    seq_msg(23.0, 63.5, 49.5, "13. Evidence 'completed' -> Event 'completed' ONLY when ALL done", PALETTE["navy"])

    # Dashboard Review
    seq_msg(16.8, 92.5, 78.0, "14. GET /potholes + fetch(/evidence/{id}/file, Bearer JWT -> Blob URL)", PALETTE["emerald_hd"])
    seq_msg(12.5, 78.0, 92.5, "15. GeoJSON (skip lat IS NULL on map) + Verified Image Blob", PALETTE["emerald_hd"], ls="--")
    seq_msg(8.5, 92.5, 78.0, "16. PATCH /potholes/{id}/status (verify -> resolved) -> 200 OK + Audit Log", PALETTE["emerald_hd"], arrowstyle="<|-|>")

    save_fig(fig, "08_sequence_diagram.png")


def main():
    render_01()
    render_02()
    render_03()
    render_04()
    render_05()
    render_06()
    render_07()
    render_08()
    print("All 8 diagrams rendered successfully.")


if __name__ == "__main__":
    sys.exit(main() or 0)
