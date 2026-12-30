#!/usr/bin/env python3
"""
Build Deliverable B: Master Technical Workbook (.XLSX)
Output: deliverables/Pothole_Detection_System_Technical_Workbook.xlsx

Generates all 29 worksheets required by Planning/plan-prompt.md Section 24B,
with frozen headers, auto-filters, calculated column widths, wrapped text,
conditional formatting, dropdown data validation, live Excel formulas
(SUM, COUNTIF, COUNTA, arithmetic), legends, and internal HYPERLINK navigation.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

REPO_ROOT = Path(__file__).resolve().parent.parent
DELIVERABLES_DIR = REPO_ROOT / "deliverables"
OUT_XLSX = DELIVERABLES_DIR / "Pothole_Detection_System_Technical_Workbook.xlsx"
BOM_CSV = REPO_ROOT / "KiCad_Conversion" / "Outputs" / "RTQI_Jetson_HAT_Rev2_Prod_BOM.csv"
OPENAPI_JSON = REPO_ROOT / "server" / "openapi.json"

SHEET_NAMES: List[str] = [
    "Project Overview",
    "Scope and Requirements",
    "Hardware BOM",
    "Hardware Inventory",
    "PCB Components",
    "PCB Pinout",
    "Jetson Pin Mapping",
    "Sensor Connections",
    "Wiring Matrix",
    "Power Budget",
    "Software Requirements",
    "Technology Stack",
    "Python Dependencies",
    "Model Configuration",
    "AI Evaluation",
    "GPS Configuration",
    "Project Directory",
    "Database Schema",
    "API Specifications",
    "Device Configuration",
    "Implementation Roadmap",
    "Milestone Tracker",
    "Test Cases",
    "Test Results",
    "Risk Register",
    "Troubleshooting",
    "Maintenance Schedule",
    "Configuration Parameters",
    "Requirement Traceability",
]

# Styles
NAVY_FILL = PatternFill("solid", fgColor="1B365D")
SLATE_FILL = PatternFill("solid", fgColor="2C5282")
SUBHDR_FILL = PatternFill("solid", fgColor="D9E2EC")
ZEBRA_FILL = PatternFill("solid", fgColor="F4F7FA")
WHITE_FILL = PatternFill("solid", fgColor="FFFFFF")
SUMMARY_FILL = PatternFill("solid", fgColor="E2E8F0")

GREEN_FILL = PatternFill("solid", fgColor="DCFCE7")
AMBER_FILL = PatternFill("solid", fgColor="FEF3C7")
RED_FILL = PatternFill("solid", fgColor="FEE2E2")
BLUE_FILL = PatternFill("solid", fgColor="DBEAFE")

TITLE_FONT = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
SUBTITLE_FONT = Font(name="Calibri", size=10, italic=True, color="1E293B")
HDR_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Calibri", size=10, color="1E293B")
BOLD_FONT = Font(name="Calibri", size=10, bold=True, color="1E293B")
LINK_FONT = Font(name="Calibri", size=10, bold=True, underline="single", color="1D4ED8")

THIN_SIDE = Side(style="thin", color="CBD5E1")
MED_NAVY = Side(style="medium", color="1B365D")
CELL_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)
HDR_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=MED_NAVY, bottom=MED_NAVY)

WRAP_TOP = Alignment(wrap_text=True, vertical="top", horizontal="left")
WRAP_CENTER = Alignment(wrap_text=True, vertical="center", horizontal="center")
HDR_ALIGN = Alignment(wrap_text=True, vertical="center", horizontal="center")


def setup_sheet_banner(
    ws,
    title: str,
    subtitle: str,
    headers: Sequence[str],
    rows: Sequence[Sequence[Any]],
    status_col_idx: Optional[int] = None,
    status_options: Optional[Sequence[str]] = None,
    min_widths: Optional[Sequence[int]] = None,
    max_width: int = 48,
    back_link: bool = True,
    text_cols: Optional[Sequence[int]] = None,
) -> int:
    """Populate a standard formatted table sheet starting at row 4, returning last data row."""
    num_cols = len(headers)
    # Row 1: Banner
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=num_cols)
    c1 = ws.cell(row=1, column=1, value=title)
    c1.font = TITLE_FONT
    c1.fill = NAVY_FILL
    c1.alignment = Alignment(vertical="center", horizontal="left", indent=1)
    ws.row_dimensions[1].height = 28

    # Row 2: Subtitle / Legend + Back link
    if back_link and num_cols >= 2:
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=num_cols - 1)
        c2 = ws.cell(row=2, column=1, value=subtitle)
        c2.font = SUBTITLE_FONT
        c2.fill = SUBHDR_FILL
        c2.alignment = Alignment(vertical="center", horizontal="left", indent=1)
        c_back = ws.cell(row=2, column=num_cols)
        c_back.value = '=HYPERLINK("#\'Project Overview\'!A1", "<- Project Overview")'
        c_back.font = LINK_FONT
        c_back.fill = SUBHDR_FILL
        c_back.alignment = Alignment(vertical="center", horizontal="center")
    else:
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=num_cols)
        c2 = ws.cell(row=2, column=1, value=subtitle)
        c2.font = SUBTITLE_FONT
        c2.fill = SUBHDR_FILL
        c2.alignment = Alignment(vertical="center", horizontal="left", indent=1)
    ws.row_dimensions[2].height = 20

    # Row 3: Spacer
    ws.row_dimensions[3].height = 8

    # Row 4: Headers
    hdr_row = 4
    ws.row_dimensions[hdr_row].height = 26
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=hdr_row, column=col_idx, value=h)
        cell.font = HDR_FONT
        cell.fill = SLATE_FILL
        cell.alignment = HDR_ALIGN
        cell.border = HDR_BORDER

    # Rows 5+: Data
    start_data_row = 5
    col_lens = [len(str(h)) + 4 for h in headers]
    for r_offset, row_vals in enumerate(rows):
        r_num = start_data_row + r_offset
        fill = ZEBRA_FILL if r_offset % 2 == 1 else WHITE_FILL
        max_lines = 1
        for c_offset in range(num_cols):
            col_idx = c_offset + 1
            val = row_vals[c_offset] if c_offset < len(row_vals) else ""
            sval = str(val) if val is not None else ""
            force_text = (text_cols is not None and col_idx in text_cols) or (
                isinstance(val, str) and val.startswith("==")
            )
            if force_text and isinstance(val, str):
                cell = ws.cell(row=r_num, column=col_idx)
                cell.value = val
                cell.data_type = "s"
                cell.number_format = "@"
                is_formula = False
            else:
                cell = ws.cell(row=r_num, column=col_idx, value=val)
                is_formula = isinstance(val, str) and val.startswith("=")
            cell.font = BODY_FONT
            cell.fill = fill
            cell.border = CELL_BORDER
            cell.alignment = WRAP_TOP
            if not is_formula:
                col_lens[c_offset] = max(col_lens[c_offset], min(max(len(line) for line in sval.splitlines() or [""]) + 3, max_width))
                eff_w = min_widths[c_offset] if min_widths and c_offset < len(min_widths) else min(col_lens[c_offset], max_width)
                est_lines = sum(max(1, math.ceil(len(line) / max(12, eff_w - 2))) for line in (sval.splitlines() or [""]))
                max_lines = max(max_lines, est_lines)
        ws.row_dimensions[r_num].height = max(20, min(140, max_lines * 14.5 + 6))

    last_row = start_data_row + len(rows) - 1 if rows else start_data_row

    # Column widths
    for c_idx in range(1, num_cols + 1):
        w = col_lens[c_idx - 1]
        if min_widths and c_idx - 1 < len(min_widths):
            w = max(w, min_widths[c_idx - 1])
        ws.column_dimensions[get_column_letter(c_idx)].width = max(12, min(max_width, w))

    # Freeze header & Auto-filter
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A4:{get_column_letter(num_cols)}{last_row}"
    ws.views.sheetView[0].showGridLines = True

    # Conditional formatting & Dropdown Data Validation on Status column
    if status_col_idx and rows:
        col_let = get_column_letter(status_col_idx)
        rng = f"{col_let}{start_data_row}:{col_let}{last_row}"
        for kw, fill in [
            ("CONFIRMED", GREEN_FILL),
            ("Tested", GREEN_FILL),
            ("Verified", GREEN_FILL),
            ("Implemented", BLUE_FILL),
            ("PASS", GREEN_FILL),
            ("PROBABLE", AMBER_FILL),
            ("In Progress", AMBER_FILL),
            ("UNVERIFIED", RED_FILL),
            ("MISSING", RED_FILL),
            ("Not Executed on Hardware", AMBER_FILL),
            ("Blocked", RED_FILL),
            ("High", RED_FILL),
            ("Medium", AMBER_FILL),
            ("Low", GREEN_FILL),
        ]:
            ws.conditional_formatting.add(
                rng,
                CellIsRule(operator="equal", formula=[f'"{kw}"'], fill=fill),
            )
        if status_options:
            dv = DataValidation(
                type="list",
                formula1='"' + ",".join(status_options) + '"',
                allow_blank=True,
            )
            ws.add_data_validation(dv)
            dv.add(rng)

    return last_row


def load_bom() -> List[Dict[str, str]]:
    with BOM_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_openapi() -> List[Tuple[str, str, str, str]]:
    spec = json.loads(OPENAPI_JSON.read_text(encoding="utf-8"))
    out: List[Tuple[str, str, str, str]] = []
    for path, methods in spec.get("paths", {}).items():
        for m, meta in methods.items():
            if m.lower() in ("get", "post", "patch", "put", "delete"):
                tags = ", ".join(meta.get("tags", []))
                out.append((m.upper(), path, tags, meta.get("summary", "")))
    return out


def list_repo_files() -> List[Tuple[str, str, int, str]]:
    target_dirs = ["docs", "diagrams", "edge", "server", "dashboard", "examples", "scripts", "tests", "deliverables"]
    entries: List[Tuple[str, str, int, str]] = []
    seen_paths = set()
    for top in target_dirs:
        p = REPO_ROOT / top
        if not p.exists():
            continue
        for f in sorted(p.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts and ".pytest_cache" not in f.parts:
                rel = f.relative_to(REPO_ROOT).as_posix()
                entries.append((top, rel, f.stat().st_size, f.suffix.lstrip(".") or "file"))
                seen_paths.add(rel)
    for req_deliv in [
        "deliverables/Pothole_Detection_System_Engineering_Documentation.docx",
        "deliverables/Pothole_Detection_System_Technical_Workbook.xlsx",
    ]:
        if req_deliv not in seen_paths:
            f_path = REPO_ROOT / req_deliv
            size = f_path.stat().st_size if f_path.is_file() else 0
            entries.append(("deliverables", req_deliv, size, f_path.suffix.lstrip(".") or "file"))
    return entries


def build_workbook() -> Path:
    DELIVERABLES_DIR.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    # Remove default sheet after creating first
    default_ws = wb.active

    sheets: Dict[str, Any] = {}
    for name in SHEET_NAMES:
        sheets[name] = wb.create_sheet(title=name)
    wb.remove(default_ws)

    bom_rows = load_bom()
    openapi_ops = load_openapi()
    repo_files = list_repo_files()

    # =========================================================================
    # 2. Scope and Requirements
    # =========================================================================
    setup_sheet_banner(
        sheets["Scope and Requirements"],
        "Scope and Product Requirements Baseline",
        "v1.0 In-Scope Capabilities vs. Explicitly Unverified / Future Items (SPEC.md & SRS_HRS.md)",
        ["Item ID", "Category", "Area / Subsystem", "Specification Summary", "v1.0 Scope", "Verification Status"],
        [
            ("SCP-01", "Hardware", "Jetson Nano 4GB B01", "Target edge compute module (JetPack 4.6.6 / Python 3.6.9).", "In Scope", "CONFIRMED"),
            ("SCP-02", "Hardware", "RTQI_Jetson_HAT Rev2_Prod", "4-layer sensor/power HAT (92 BOM parts + 11 DNP pads).", "In Scope", "CONFIRMED"),
            ("SCP-03", "Hardware", "Road Camera (EXT-CAM-01)", "USB UVC (/dev/video*) PROBABLE or MIPI CSI-2; calibration UNVERIFIED.", "In Scope (HW Pending)", "UNVERIFIED"),
            ("SCP-04", "Hardware", "GNSS Antenna & CR2032", "50 Ohm L1/L5 antenna at J1 & CR2032 at BT1.", "In Scope (HW Pending)", "UNVERIFIED"),
            ("SCP-05", "Edge App", "15-Module Python 3.6.9 Pipeline", "Capture, FrameProcessor, AI, Tracker, Validator/Severity, GPS, Evidence, SQLite WAL, Sync.", "In Scope", "Tested"),
            ("SCP-06", "AI/ML", "YOLOv8n/YOLO11n ONNX/TRT", "Sequence-grouped dataset split, ONNX opset 12, TRT FP16, mock CI backend.", "In Scope (Weights Pending)", "Tested"),
            ("SCP-07", "Server & DB", "FastAPI + 11-Table DB + Exports", "PostgreSQL 15+ / SQLite, Alembic, 27 API ops, RBAC, CSV/XLSX/PDF/ZIP.", "In Scope", "Tested"),
            ("SCP-08", "Dashboard", "Vanilla ES6 + Leaflet + Chart.js", "10 KPIs, clustering/heatmap, Unlocated drawer, Bearer-blob images.", "In Scope", "Tested"),
            ("SCP-09", "Future", "Multi-Camera / Crack / PostGIS", "Architecture extensible via camera_id & detection_class; deferred from v1.0.", "Future Expansion", "Not Started"),
        ],
        status_col_idx=6,
        status_options=["CONFIRMED", "PROBABLE", "UNVERIFIED", "Tested", "Verified", "Not Started"],
        min_widths=[10, 12, 24, 44, 18, 16],
    )

    # =========================================================================
    # 3. Hardware BOM (All 92 Rev2_Prod rows + 11 DNP items + SUM formulas)
    # =========================================================================
    bom_data: List[List[Any]] = []
    for row in bom_rows:
        qty = int(row.get("Quantity") or 1)
        raw_mfg = (
            row.get("Manufacturer")
            or row.get("Manufacturer Name")
            or row.get("MF")
            or ""
        ).strip()
        if raw_mfg.startswith("{") and "manufacturer" in raw_mfg:
            import re as _re
            m_mfg = _re.search(r"manufacturer['\"]\s*:\s*u?['\"]([^'\"]+)['\"]", raw_mfg)
            if m_mfg:
                raw_mfg = m_mfg.group(1)
        mfg = raw_mfg or "Generic / Unspecified"
        mpn = (
            row.get("MPN")
            or row.get("Manufacturer Part Number")
            or row.get("Part Number")
            or row.get("MP")
            or row.get("Manufacturer Part Number (library)")
            or ""
        ).strip() or "Standard Passive"
        bom_data.append([
            row.get("Designator", ""),
            row.get("Value", ""),
            row.get("Footprint", ""),
            mfg,
            mpn,
            row.get("Description", ""),
            qty,
            "Assembled",
            "CONFIRMED",
        ])
    for dnp_ref, dnp_val, dnp_desc in [
        ("R26", "0 Ohm 0603 (DNP)", "Omitted rail bypass 3V3_SENS -> 3V3_GNSS (kept DNP in Rev2_Prod)"),
        ("R28", "0 Ohm 0603 (DNP)", "Omitted rail bypass 3V3_SENS -> 3V3_IMU (kept DNP in Rev2_Prod)"),
        ("TP1", "Test Pad (DNP)", "Copper test pad: GNSS_1PPS (after R1)"),
        ("TP2", "Test Pad (DNP)", "Copper test pad: U1 EXTINT"),
        ("TP3", "Test Pad (DNP)", "Copper test pad: IMU_INT1"),
        ("TP4", "Test Pad (DNP)", "Copper test pad: IMU_INT2"),
        ("TP5", "Test Pad (DNP)", "Copper test pad: V_BUS (buck input)"),
        ("TP6", "Test Pad (DNP)", "Copper test pad: PG_5V (LM76005 PGOOD)"),
        ("TP7", "Test Pad (DNP)", "Copper test pad: 5V_SYS (buck 5V output)"),
        ("TP8", "Test Pad (DNP)", "Copper test pad: 3V3_SENS (LDO 3.3V output)"),
        ("TP9", "Test Pad (DNP)", "Copper test pad: USBC_FUSED (post-F2)"),
    ]:
        bom_data.append([dnp_ref, dnp_val, "PCB Copper Pad / DNP", "N/A", "DNP", dnp_desc, 0, "DNP / Omitted", "CONFIRMED"])

    ws_bom = sheets["Hardware BOM"]
    last_bom_row = setup_sheet_banner(
        ws_bom,
        "RTQI_Jetson_HAT Rev2_Prod Production Bill of Materials (BOM)",
        "Source: KiCad_Conversion/Outputs/RTQI_Jetson_HAT_Rev2_Prod_BOM.csv (92 Assembled + 11 DNP = 103 Schematic Designators)",
        ["Designator", "Value", "Footprint", "Manufacturer", "MPN / Part No.", "Description", "Quantity", "Assembly State", "Verification"],
        bom_data,
        status_col_idx=9,
        status_options=["CONFIRMED", "PROBABLE", "UNVERIFIED"],
        min_widths=[12, 24, 28, 20, 22, 38, 10, 16, 14],
    )
    # Summary rows below BOM table
    sum_r = last_bom_row + 2
    ws_bom.cell(row=sum_r, column=6, value="Total Assembled Component Quantity (=SUM):").font = BOLD_FONT
    c_sum = ws_bom.cell(row=sum_r, column=7, value=f"=SUM(G5:G{last_bom_row})")
    c_sum.font = BOLD_FONT
    c_sum.fill = SUMMARY_FILL
    c_sum.border = CELL_BORDER
    ws_bom.cell(row=sum_r + 1, column=6, value="Assembled Designator Count (=COUNTIF):").font = BOLD_FONT
    c_asm = ws_bom.cell(row=sum_r + 1, column=7, value=f'=COUNTIF(H5:H{last_bom_row},"Assembled")')
    c_asm.font = BOLD_FONT
    c_asm.fill = GREEN_FILL
    c_asm.border = CELL_BORDER
    ws_bom.cell(row=sum_r + 2, column=6, value="DNP / Omitted Designator Count (=COUNTIF):").font = BOLD_FONT
    c_dnp = ws_bom.cell(row=sum_r + 2, column=7, value=f'=COUNTIF(H5:H{last_bom_row},"DNP / Omitted")')
    c_dnp.font = BOLD_FONT
    c_dnp.fill = AMBER_FILL
    c_dnp.border = CELL_BORDER

    # =========================================================================
    # 4. Hardware Inventory
    # =========================================================================
    setup_sheet_banner(
        sheets["Hardware Inventory"],
        "System Hardware Inventory (Compute, HAT & External Peripherals)",
        "Confirmed Platform Baseline vs. Unverified External Peripherals (docs/PHASE0_HARDWARE_DISCOVERY.md)",
        ["Component ID", "Component Name", "Model / MPN", "Manufacturer", "Location", "Function", "Voltage", "Interface", "Status"],
        [
            ("EDGE-01", "Edge Compute Board", "Jetson Nano 4GB Dev Kit (P3449 B01)", "NVIDIA", "Vehicle Enclosure", "Quad-A57 + 128-core Maxwell GPU AI/sync host", "5.0 V (J25 or J41)", "USB3, CSI, J41 40-pin, RJ45", "CONFIRMED"),
            ("HAT-01", "RTQI Sensor & Power HAT", "RTQI_Jetson_HAT Rev2_Prod", "IIIT Sri City / STRG", "Mated to Jetson J41", "Provides GNSS, 9-axis IMU/Mag, RTC, dual ORed power", "11.4–28 V in; 5V/3.3V", "J6 40-pin, J3 XT30, J4 USB-C, J1 U.FL", "CONFIRMED"),
            ("EXT-CAM-01", "Road-Facing Camera", "TBD (USB UVC /dev/video* PROBABLE)", "Unknown", "Windshield / Bumper", "Continuous forward road frame acquisition", "5 V USB / MIPI", "USB 3.0 Type-A or CSI-2", "UNVERIFIED"),
            ("EXT-ANT-01", "GNSS L1/L5 Antenna", "TBD (50 Ohm Active U.FL)", "Unknown", "Vehicle Roof / Dash", "Dual-band L1/L5 satellite RF reception", "~3.3 V VCC_RF bias", "J1 U.FL Coax", "UNVERIFIED"),
            ("EXT-PSU-01", "Primary Power Source", "TBD (15V PD Bank / 3S-4S / 12V DC-DC)", "Unknown", "Vehicle Power Bay", "Powers HAT J3/J4 and/or Jetson J25", "12.5–24 V / 15 V PD", "XT30 / USB-C / Barrel", "UNVERIFIED"),
            ("EXT-BAT-01", "RTC Backup Coin Cell", "CR2032 20mm 3V Cell", "Unknown", "HAT BT1 Holder", "Maintains DS3231 UTC & NEO-F10N V_BCKP", "3.0 V", "BT1_POS -> U4/U1", "UNVERIFIED"),
            ("EXT-MODEM-01", "Network Uplink", "TBD (RJ45 LAN / Wi-Fi / 4G LTE)", "Unknown", "Vehicle / Depot", "Syncs SQLite WAL outbox to Central Server", "3.3 V / 5 V USB", "RJ45 / M.2 Key-E / USB", "UNVERIFIED"),
            ("SRV-01", "Central Local Server", "Option A Mini-PC / Workstation (>=8GB RAM)", "Standard x86_64/ARM64", "Depot / Office", "Hosts FastAPI, PostgreSQL 15+, Nginx, Dashboard", "AC Mains + UPS", "Gigabit Ethernet", "CONFIRMED"),
        ],
        status_col_idx=9,
        status_options=["CONFIRMED", "PROBABLE", "UNVERIFIED"],
        min_widths=[12, 22, 28, 18, 18, 34, 16, 22, 14],
    )

    # =========================================================================
    # 5. PCB Components
    # =========================================================================
    setup_sheet_banner(
        sheets["PCB Components"],
        "RTQI_Jetson_HAT Rev2_Prod Key Functional ICs, Connectors & Protection",
        "Component-Level Electrical & Register Summary (schematic-netlist.xml & Rev2_Prod BOM)",
        ["Ref", "Part / MPN", "Manufacturer", "Subsystem", "Supply Rail", "Bus / Address / Parameters", "Verification"],
        [
            ("U1", "NEO-F10N-01B", "u-blox", "Dual-band L1/L5 GNSS", "3V3_GNSS, V_BCKP", "UART2 (/dev/ttyTHS1) 38400 8N1; TIMEPULSE->J6.32", "CONFIRMED"),
            ("U2", "ISM330DHCXTR", "STMicroelectronics", "6-Axis IMU + Sensor Hub", "3V3_IMU", "SPI0 Mode 3 (/dev/spidev0.0); WHO_AM_I=0x6B @ 0x0F", "CONFIRMED"),
            ("U3", "IIS2MDCTR", "STMicroelectronics", "3-Axis Magnetometer", "3V3_IMU", "Aux I2C behind U2 @ 0x1E; WHO_AM_I=0x40 @ 0x4F", "CONFIRMED"),
            ("U4", "DS3231SN#", "Analog Devices / Maxim", "Precision RTC + Temp", "3V3_SENS, BT1", "Host I2C1 (/dev/i2c-1) @ 0x68; ~INT/SQW->J6.7", "CONFIRMED"),
            ("U5, U9", "LM74700QDBVRQ1", "Texas Instruments", "Ideal Diode Controllers", "3.2–65 V", "Drives Q1 (J3) and Q2 (J4) onto shared V_BUS", "CONFIRMED"),
            ("Q1, Q2", "SQJA60EP-T1_GE3", "Vishay Siliconix", "60V 30A N-CH MOSFETs", "Up to 60 V", "Reverse-polarity & ORing switches", "CONFIRMED"),
            ("U6", "LM76005RNPR", "Texas Instruments", "5A Synchronous Buck", "V_BUS -> 5V_SYS", "400 kHz; R12/R13 UVLO ~11.38V; R14/R15 -> 5.00V", "CONFIRMED"),
            ("U7", "TPS7A2033PDBVR", "Texas Instruments", "3.3V 300mA LDO", "5V_SYS -> 3V3_SENS", "Powers U4, U10, U11 (TP8)", "CONFIRMED"),
            ("U8", "CH224K", "WCH", "USB-C PD Sink", "USBC_IN via R22", "R24=56k on CFG1 requests 15V PD; PG drives D9", "CONFIRMED"),
            ("U10, U11", "TPS22917DBVR", "Texas Instruments", "High-Side Load Switches", "3V3_SENS -> Switched", "U10: 3V3_GNSS (J6.11); U11: 3V3_IMU (J6.12); PU high", "CONFIRMED"),
            ("F1, F2", "0452005.MRL", "Littelfuse", "Input Fuses", "125 V / 5 A", "Series overcurrent protection on J3 & J4", "CONFIRMED"),
            ("D4, D10", "5.0SMDJ28CA", "Littelfuse", "Input TVS Surge Clamps", "28 V Standoff", "Bidirectional surge clamp on V_FUSED & USBC_FUSED", "CONFIRMED"),
            ("J1..J6", "U.FL / WE / XT30 / USB-C / Samtec", "Hirose / WE / AMASS / GCT / Samtec", "External & Stack Connectors", "RF / Power / 3.3V", "J1 RF, J2 Safeboot, J3 XT30, J4 USB-C, J5 5V SEL, J6 J41", "CONFIRMED"),
        ],
        status_col_idx=7,
        status_options=["CONFIRMED", "PROBABLE", "UNVERIFIED"],
        min_widths=[10, 22, 20, 22, 18, 40, 14],
    )

    # =========================================================================
    # 6. PCB Pinout (40-Pin J6 Header) & 7. Jetson Pin Mapping
    # =========================================================================
    pins_40 = [
        (1, "NC", "Open on HAT", "N/A", "None", "3.3V unused", "Carrier 3.3V (unconnected)", "CONFIRMED"),
        (2, "5V_JETSON_HDR", "Power In (when J5 bridged)", "Power", "None", "5.0 V (2.5A/pin)", "J5 pins 2 & 4 -> 5V_SYS", "CONFIRMED"),
        (3, "I2C_SDA", "I/O (Open-Drain)", "Active-Low", "R9 4.7k PU", "3.3 V", "U4.15 DS3231 SDA (0x68)", "CONFIRMED"),
        (4, "5V_JETSON_HDR", "Power In (when J5 bridged)", "Power", "None", "5.0 V (2.5A/pin)", "J5 pins 2 & 4 -> 5V_SYS", "CONFIRMED"),
        (5, "I2C_SCL", "Out (Open-Drain)", "Active-Low", "R10 4.7k PU", "3.3 V", "U4.16 DS3231 SCL (0x68)", "CONFIRMED"),
        (6, "GND", "Ground", "Ref", "None", "0 V", "HAT GND plane", "CONFIRMED"),
        (7, "RTC_INT_N", "In (to Jetson)", "Active-Low", "R8 100k PU", "3.3 V", "U4.3 ~INT/SQW", "CONFIRMED"),
        (8, "GNSS_RX_HOST_TX", "Out (Jetson TX)", "Idle-High UART", "R4 100 Ohm series", "3.3 V", "U1.21 NEO-F10N RXD", "CONFIRMED"),
        (9, "GND", "Ground", "Ref", "None", "0 V", "HAT GND plane", "CONFIRMED"),
        (10, "GNSS_TX_HOST_RX", "In (Jetson RX)", "Idle-High UART", "R3 100 Ohm series", "3.3 V", "U1.20 NEO-F10N TXD", "CONFIRMED"),
        (11, "GNSS_PWR_EN", "Out (when driven)", "Active-High", "R25 100k PU", "3.3 V", "U10.3 TPS22917 ON (3V3_GNSS)", "CONFIRMED"),
        (12, "IMU_PWR_EN", "Out (when driven)", "Active-High", "R27 100k PU", "3.3 V", "U11.3 TPS22917 ON (3V3_IMU)", "CONFIRMED"),
        (13, "NC", "Open on HAT", "N/A", "None", "3.3 V", "Unconnected", "CONFIRMED"),
        (14, "GND", "Ground", "Ref", "None", "0 V", "HAT GND plane", "CONFIRMED"),
        (15, "GNSS_RST_N", "Out (when driven)", "Active-Low", "U1 internal PU", "3.3 V", "U1.8 NEO-F10N RESET_N", "CONFIRMED"),
        (16, "NC", "Open on HAT", "N/A", "None", "3.3 V", "Unconnected", "CONFIRMED"),
        (17, "NC", "Open on HAT", "N/A", "None", "3.3V unused", "Carrier 3.3V (unconnected)", "CONFIRMED"),
        (18, "NC", "Open on HAT", "N/A", "None", "3.3 V", "Unconnected", "CONFIRMED"),
        (19, "IMU_MOSI", "Out (SPI0 MOSI)", "SPI Mode 3", "None", "3.3 V", "U2.14 ISM330DHCX SDI", "CONFIRMED"),
        (20, "GND", "Ground", "Ref", "None", "0 V", "HAT GND plane", "CONFIRMED"),
        (21, "IMU_MISO", "In (SPI0 MISO)", "SPI Mode 3", "None", "3.3 V", "U2.1 ISM330DHCX SDO", "CONFIRMED"),
        (22, "NC", "Open on HAT", "N/A", "None", "3.3 V", "Unconnected", "CONFIRMED"),
        (23, "IMU_SCLK", "Out (SPI0 SCLK)", "SPI Mode 3", "None", "3.3 V", "U2.13 ISM330DHCX SCLK", "CONFIRMED"),
        (24, "IMU_CS_N", "Out (SPI0 CS0)", "Active-Low", "R7 100k PU", "3.3 V", "U2.12 ISM330DHCX CS", "CONFIRMED"),
        (25, "GND", "Ground", "Ref", "None", "0 V", "HAT GND plane", "CONFIRMED"),
        (26, "NC", "Open on HAT", "N/A", "None", "3.3 V", "Unconnected", "CONFIRMED"),
        (27, "NC", "Open on HAT", "N/A", "None", "3.3 V", "Unconnected (no ID EEPROM)", "CONFIRMED"),
        (28, "NC", "Open on HAT", "N/A", "None", "3.3 V", "Unconnected (no ID EEPROM)", "CONFIRMED"),
        (29, "IMU_INT1", "In (to Jetson)", "Active-High def", "None", "3.3 V", "U2.4 INT1 & TP3", "CONFIRMED"),
        (30, "GND", "Ground", "Ref", "None", "0 V", "HAT GND plane", "CONFIRMED"),
        (31, "IMU_INT2", "In (to Jetson)", "Active-High def", "None", "3.3 V", "U2.9 INT2 & TP4", "CONFIRMED"),
        (32, "GNSS_1PPS", "In (to Jetson)", "Rising-Edge 1Hz", "R1 100 Ohm series", "3.3 V", "U1.3 TIMEPULSE & TP1", "CONFIRMED"),
        (33, "NC", "Open on Rev2_Prod", "N/A", "None", "3.3 V", "Unconnected (V3 uses J7)", "CONFIRMED"),
        (34, "GND", "Ground", "Ref", "None", "0 V", "HAT GND plane", "CONFIRMED"),
        (35, "NC", "Open on HAT", "N/A", "None", "3.3 V", "Unconnected", "CONFIRMED"),
        (36, "NC", "Open on Rev2_Prod", "N/A", "None", "3.3 V", "Unconnected (V3 uses J7)", "CONFIRMED"),
        (37, "NC", "Open on Rev2_Prod", "N/A", "None", "3.3 V", "Unconnected (V3 uses J7)", "CONFIRMED"),
        (38, "NC", "Open on HAT", "N/A", "None", "3.3 V", "Unconnected", "CONFIRMED"),
        (39, "GND", "Ground", "Ref", "None", "0 V", "HAT GND plane", "CONFIRMED"),
        (40, "NC", "Open on HAT", "N/A", "None", "3.3 V", "Unconnected", "CONFIRMED"),
    ]
    setup_sheet_banner(
        sheets["PCB Pinout"],
        "RTQI_Jetson_HAT Rev2_Prod J6 40-Pin Header Pinout",
        "Bottom-mounted Samtec ESQ-120-44-G-D mating Jetson J41 (All signals 3.3 V LVCMOS)",
        ["J6 Pin", "HAT Net Label", "Direction (vs Jetson)", "Active Polarity", "HAT Pull-Up / Series", "Voltage Rating", "HAT Destination", "Verification"],
        pins_40,
        status_col_idx=8,
        status_options=["CONFIRMED", "PROBABLE", "UNVERIFIED"],
        min_widths=[8, 20, 22, 16, 20, 16, 30, 14],
    )

    tegra_map = {
        3: ("GEN2_I2C_SDA", "/dev/i2c-1", "Confirmed", "sudo i2cdetect -y 1 0x68 0x68"),
        5: ("GEN2_I2C_SCL", "/dev/i2c-1", "Confirmed", "sudo i2cdetect -y 1 0x68 0x68"),
        7: ("AUD_MCLK / GPIO09 (T210 PBB.00, BCM alias 4, sysfs 216 — confirm DT)", "GPIO.BOARD 7", "UNVERIFIED", "Configure Input ONLY; check ~3.3V idle"),
        8: ("UART2_TX", "/dev/ttyTHS1", "Confirmed", "Disable nvgetty.service before TX"),
        10: ("UART2_RX", "/dev/ttyTHS1", "Confirmed", "Read NMEA via examples/rtqi_hat.py gnss"),
        11: ("UART2_RTS / PG.02 (sysfs UNVERIFIED)", "GPIO.BOARD 11", "UNVERIFIED", "Leave Hi-Z/undriven at bring-up (R25 PU ON)"),
        12: ("DAP4_SCLK / PJ.07 (sysfs UNVERIFIED)", "GPIO.BOARD 12", "UNVERIFIED", "Leave Hi-Z/undriven at bring-up (R27 PU ON)"),
        15: ("LCD_TE / PY.02 (sysfs UNVERIFIED)", "GPIO.BOARD 15", "UNVERIFIED", "Leave Hi-Z/undriven; verify ~3.3V before driving"),
        19: ("SPI1_MOSI", "/dev/spidev0.0", "Confirmed", "Enable spi1 via Jetson-IO and reboot"),
        21: ("SPI1_MISO", "/dev/spidev0.0", "Confirmed", "Enable spi1 via Jetson-IO and reboot"),
        23: ("SPI1_SCK", "/dev/spidev0.0", "Confirmed", "Enable spi1 via Jetson-IO and reboot"),
        24: ("SPI1_CS0", "/dev/spidev0.0", "Confirmed", "Enable spi1 via Jetson-IO and reboot"),
        29: ("CAM_AF_EN / PS.05 (sysfs UNVERIFIED)", "GPIO.BOARD 29", "UNVERIFIED", "Configure Input ONLY; verify U2 INT1 routing"),
        31: ("GPIO_PZ0 / PZ.00 (sysfs UNVERIFIED)", "GPIO.BOARD 31", "UNVERIFIED", "Configure Input ONLY; verify U2 INT2 routing"),
        32: ("LCD_BL_PWM / PV.00 (sysfs UNVERIFIED)", "GPIO.BOARD 32 / pps-gpio", "UNVERIFIED", "Configure Input ONLY; test via rtqi_hat.py pps"),
    }
    jmap_rows = []
    for pin, net, direction, pol, pull, volt, dest, ver in pins_40:
        if pin in tegra_map:
            t_sig, l_dev, j_stat, safe = tegra_map[pin]
        elif net == "GND":
            t_sig, l_dev, j_stat, safe = ("GND", "Ground", "CONFIRMED", "Common reference")
        elif pin in (2, 4):
            t_sig, l_dev, j_stat, safe = ("Carrier 5V_SYS", "5V Rail", "UNVERIFIED", "Leave J5 OPEN; verify 0V on J6.2/4 first")
        else:
            t_sig, l_dev, j_stat, safe = ("Carrier NC / Unused", "Unused", "CONFIRMED", "No connection on Rev2_Prod HAT")
        jmap_rows.append([pin, net, t_sig, l_dev, direction, pol, pull, safe, "CONFIRMED" if j_stat == "Confirmed" else j_stat])

    setup_sheet_banner(
        sheets["Jetson Pin Mapping"],
        "Jetson Nano B01 J41 Physical vs. Logical Tegra GPIO Mapping",
        "Always use Jetson.GPIO BOARD mode or kernel device nodes; verify Linux sysfs offsets via /sys/kernel/debug/gpio",
        ["J41 Phys Pin", "HAT Net", "Tegra T210 Signal / Sysfs", "Linux Device / Mode", "Direction", "Polarity", "Pull-Up / Series", "Safe Testing Instruction", "Pinmux Status"],
        jmap_rows,
        status_col_idx=9,
        status_options=["CONFIRMED", "UNVERIFIED"],
        min_widths=[12, 18, 28, 20, 18, 15, 18, 36, 14],
    )

    # =========================================================================
    # 8. Sensor Connections & 9. Wiring Matrix
    # =========================================================================
    setup_sheet_banner(
        sheets["Sensor Connections"],
        "Onboard & External Sensor Bus Connections",
        "Confirmed HAT IC Interconnects vs. Unverified External Sensors",
        ["Sensor / Ref", "Model", "Bus Type", "Address / Node", "HAT Pins / Nets", "Power Rail", "Calibration / Bench Status"],
        [
            ("U1 GNSS", "NEO-F10N-01B", "UART2 (38400 8N1) + 1PPS", "/dev/ttyTHS1 + Pin 32", "J6.8/10 (R3/R4 100R), J6.32 (R1), J6.15 RST", "3V3_GNSS (U10)", "UNVERIFIED"),
            ("U2 IMU", "ISM330DHCXTR", "4-Wire SPI Mode 3", "/dev/spidev0.0 (WHO_AM_I=0x6B)", "J6.19/21/23/24, INT1 J6.29, INT2 J6.31", "3V3_IMU (U11)", "UNVERIFIED"),
            ("U3 Magnetometer", "IIS2MDCTR", "Aux I2C Sensor Hub (via U2)", "0x1E (WHO_AM_I=0x40)", "SHUB_SCL / SHUB_SDA (R5/R6 4.7k)", "3V3_IMU (U11)", "UNVERIFIED"),
            ("U4 RTC + Temp", "DS3231SN#", "Host I2C1 (100/400 kHz)", "/dev/i2c-1 @ 0x68", "J6.3 SDA, J6.5 SCL (R9/R10), J6.7 ~INT", "3V3_SENS + BT1", "UNVERIFIED"),
            ("EXT-CAM-01", "USB UVC / CSI-2 Camera", "USB 3.0 UVC (PROBABLE) / CSI", "/dev/video0", "Jetson USB-A or J13/J49 CSI", "Jetson 5V / 3.3V", "UNVERIFIED"),
            ("EXT-ANT-01", "50 Ohm L1/L5 Antenna", "RF Coax + DC Bias", "J1 U.FL", "RF_ANT + VCC_RF via R2 (10R) + L1 (47nH)", "~3.3 V DC bias", "UNVERIFIED"),
        ],
        status_col_idx=7,
        status_options=["CONFIRMED", "PROBABLE", "UNVERIFIED"],
        min_widths=[16, 22, 24, 24, 34, 16, 16],
    )

    setup_sheet_banner(
        sheets["Wiring Matrix"],
        "System-Level Electrical Wiring & Harness Matrix",
        "All Inter-Board, Power & External Connections (Pre-Power-On Checklist Required Before Mating)",
        ["Link ID", "From Subsystem", "From Pin/Port", "To Subsystem", "To Pin/Port", "Signal / Rail", "Rating / Limits", "Verification"],
        [
            ("W-01", "HAT J6", "Pins 1..40", "Jetson J41", "Pins 1..40", "I2C1, SPI0, UART2, GPIOs, GND", "3.3 V LVCMOS max", "CONFIRMED"),
            ("W-02", "DC Pack / PSU", "XT30 Female", "HAT J3", "P (+), N (-)", "VBATT_IN / GND", "11.4–28 V DC (F1 5A)", "UNVERIFIED"),
            ("W-03", "USB-C PD Source", "USB-C Plug", "HAT J4", "VBUS, CC1/2, GND", "15 V PD Input (no data)", "15 V DC (F2 5A)", "UNVERIFIED"),
            ("W-04", "Jetson 5V/4A PSU", "Barrel 5.5x2.5", "Jetson J25", "Center +, Sleeve -", "5V DC Carrier Supply (J48 fitted)", "5.0 V / 4 A", "UNVERIFIED"),
            ("W-05", "HAT 5V_SYS", "J5 Pins 1 & 3", "J5 Pins 2 & 4", "J6.2 & J6.4", "Optional Single-Supply 5V", "LEAVE OPEN for bring-up", "UNVERIFIED"),
            ("W-06", "GNSS Antenna", "U.FL / SMA-U.FL", "HAT J1", "Center RF, Shield GND", "L1/L5 RF + VCC_RF bias", "50 Ohm + ~3.3V bias", "UNVERIFIED"),
            ("W-07", "Road Camera", "USB-A / CSI", "Jetson B01", "USB 3.0 / J13", "Video Stream", "5 V USB / MIPI", "UNVERIFIED"),
            ("W-08", "CR2032 Coin Cell", "+ / -", "HAT BT1", "Pad 2 / Pad 1", "BT1_POS -> U4.VBAT & U1.V_BCKP", "~3.0 V", "UNVERIFIED"),
        ],
        status_col_idx=8,
        status_options=["CONFIRMED", "UNVERIFIED"],
        min_widths=[10, 18, 16, 16, 18, 28, 22, 14],
    )

    # =========================================================================
    # 10. Power Budget (With Live Formulas!)
    # =========================================================================
    pb_rows = [
        ("PB-01", "Jetson Nano 4GB B01 (MAXN 10W Mode)", "5V_SYS / J25", 5.0, 2000, "=D5*E5", "UNVERIFIED", "10W TDP nominal; USB camera + spikes up to ~3.5-4A"),
        ("PB-02", "Road Camera (USB UVC / CSI-2)", "Jetson 5V USB / CSI", 5.0, 500, "=D6*E6", "UNVERIFIED", "Placeholder 500mA estimate until camera model confirmed"),
        ("PB-03", "U1 NEO-F10N-01B GNSS Core", "3V3_GNSS (3.3V)", 3.3, 45, "=D7*E7", "PROBABLE", "u-blox NEO-F10N typical continuous acquisition (~30-50mA)"),
        ("PB-04", "Active GNSS Antenna LNA Bias (EXT-ANT-01)", "VCC_RF (3.3V)", 3.3, 25, "=D8*E8", "UNVERIFIED", "Antenna model unknown; R2=10 Ohm series limit"),
        ("PB-05", "U2 ISM330DHCX + U3 IIS2MDC", "3V3_IMU (3.3V)", 3.3, 3, "=D9*E9", "CONFIRMED", "Datasheet typical combined ~1.5-3 mA"),
        ("PB-06", "U4 DS3231SN# + Status LEDs (D7/D8/D9)", "3V3_SENS / 5V_SYS", 3.3, 6, "=D10*E10", "CONFIRMED", "DS3231 <0.3mA + 3 LEDs @ ~2mA each"),
        ("PB-07", "HAT Regulator Quiescent & Losses (U6/U7)", "V_BUS -> 5V/3.3V", 5.0, 40, "=D11*E11", "UNVERIFIED", "Buck switching loss depends on total Jetson load"),
    ]
    ws_pb = sheets["Power Budget"]
    last_pb = setup_sheet_banner(
        ws_pb,
        "System Power Budget & Rail Capacity Analysis",
        "All dynamic values computed via live Excel formulas; loaded Jetson+Camera measurements marked UNVERIFIED",
        ["Item ID", "Load / Subsystem", "Supply Rail", "Voltage (V)", "Est. Current (mA)", "Power (mW)", "Confidence", "Engineering Notes"],
        pb_rows,
        status_col_idx=7,
        status_options=["CONFIRMED", "PROBABLE", "UNVERIFIED"],
        min_widths=[10, 34, 20, 13, 18, 15, 14, 42],
    )
    tot_r = last_pb + 2
    ws_pb.cell(row=tot_r, column=4, value="Total System:").font = BOLD_FONT
    c_ma = ws_pb.cell(row=tot_r, column=5, value=f"=SUM(E5:E{last_pb})")
    c_ma.font = BOLD_FONT
    c_ma.fill = SUMMARY_FILL
    c_ma.border = CELL_BORDER
    c_mw = ws_pb.cell(row=tot_r, column=6, value=f"=SUM(F5:F{last_pb})")
    c_mw.font = BOLD_FONT
    c_mw.fill = SUMMARY_FILL
    c_mw.border = CELL_BORDER
    ws_pb.cell(row=tot_r + 1, column=4, value="HAT Buck Max Rating (U6):").font = BOLD_FONT
    ws_pb.cell(row=tot_r + 1, column=5, value=5000).border = CELL_BORDER
    ws_pb.cell(row=tot_r + 1, column=6, value=f"=5*E{tot_r+1}").border = CELL_BORDER
    ws_pb.cell(row=tot_r + 2, column=4, value="HAT-Only Load (Excl. Jetson/Cam):").font = BOLD_FONT
    ws_pb.cell(row=tot_r + 2, column=5, value=f"=SUM(E7:E{last_pb})").border = CELL_BORDER
    ws_pb.cell(row=tot_r + 2, column=6, value=f"=SUM(F7:F{last_pb})").border = CELL_BORDER

    # =========================================================================
    # 11. Software Requirements
    # =========================================================================
    sw_reqs = [
        ("FR-001", "Functional", "Camera Acquisition", "Capture continuous frames (UVC/CSI/folder/synthetic) with UTC & monotonic ts.", "edge/rtqi_edge/camera_manager.py", "Tested"),
        ("FR-002", "Functional", "Camera Fault Recovery", "Detect disconnect/timeout and reconnect via exponential backoff.", "edge/rtqi_edge/camera_manager.py", "Tested"),
        ("FR-003", "Functional", "Frame Preprocessing", "Optional undistort, ROI crop, 640x640 letterbox, CLAHE, blur score; keep raw.", "edge/rtqi_edge/frame_processor.py", "Tested"),
        ("FR-004", "Functional", "AI Inference", "Support tensorrt, onnx, ultralytics, and deterministic mock backends.", "edge/rtqi_edge/ai_inference.py", "Tested"),
        ("FR-005", "Functional", "Unique Event IDs", "Generate UUIDv4 event_id and idempotency_key for every confirmed event.", "edge/rtqi_edge/event_manager.py", "Tested"),
        ("FR-006", "Functional", "Detection Validation", "Filter by confidence, class whitelist, min/max area, and class-aware NMS.", "edge/rtqi_edge/detection_validator.py", "Tested"),
        ("FR-007", "Functional", "Decoupled Severity", "SeverityEstimator decoupled from confidence (calibrated_area vs uncalibrated_visual).", "edge/rtqi_edge/detection_validator.py", "Tested"),
        ("FR-008", "Functional", "Object Tracking", "IoU + centroid tracker assigning persistent track_id across frames.", "edge/rtqi_edge/detection_tracker.py", "Tested"),
        ("FR-009", "Functional", "Temporal Confirm & Cooldown", "N-of-M confirmation (3/5) + 5.0 s cooldown emits 1 event per pothole pass.", "edge/rtqi_edge/detection_validator.py", "Tested"),
        ("FR-010", "Functional", "NMEA GNSS Parsing", "Parse checksum-verified GGA/RMC/GSA over /dev/ttyTHS1 (38400 8N1).", "edge/rtqi_edge/gps_manager.py", "Tested"),
        ("FR-011", "Functional", "Time Sync & RTC/1PPS", "Python 3.6.9 monotonic ns, DS3231 fallback (OSF==0), optional 1PPS hook.", "edge/rtqi_edge/time_sync.py", "Tested"),
        ("FR-012", "Functional", "Aligned Location", "Match detection timestamp via exact_sync, interpolated, or nearest_within_window.", "edge/rtqi_edge/gps_manager.py", "Tested"),
        ("FR-013", "Functional", "GPS Failure Resilience", "Continue detection without GPS; store lat/lon=NULL, method=unavailable.", "edge/rtqi_edge/gps_manager.py", "Tested"),
        ("FR-014", "Functional", "Evidence Capture", "Save original, annotated, and thumbnail JPEGs per confirmed event.", "edge/rtqi_edge/evidence_manager.py", "Tested"),
        ("FR-015", "Functional", "Checksums & Metadata", "Compute SHA-256 checksum, byte size, pixel dims, JSON metadata sidecar.", "edge/rtqi_edge/evidence_manager.py", "Tested"),
        ("FR-016", "Functional", "Immutable Original & Privacy", "Never mutate original; apply privacy_blur_enabled only to derivatives.", "edge/rtqi_edge/evidence_manager.py", "Tested"),
        ("FR-017", "Functional", "SQLite WAL Outbox", "Persist 4 edge tables atomically in WAL mode with foreign_keys=ON.", "edge/rtqi_edge/local_db.py", "Tested"),
        ("FR-018", "Functional", "Resilient Upload Queue", "Upload events/batch/evidence/GPS/heartbeat with exponential backoff + jitter.", "edge/rtqi_edge/upload_queue.py", "Tested"),
        ("FR-019", "Functional", "Two-Stage Sync State", "event_synced -> completed ONLY after all linked evidence files complete.", "edge/rtqi_edge/upload_queue.py", "Tested"),
        ("FR-020", "Functional", "FIFO Completed Pruning", "Prune ONLY completed evidence files FIFO when >80% watermark / max_storage_mb.", "edge/rtqi_edge/evidence_manager.py", "Tested"),
        ("FR-021", "Functional", "Device Authentication", "Verify X-Device-ID & X-Device-Key via PBKDF2-SHA256 + hmac.compare_digest.", "server/app/security.py", "Tested"),
        ("FR-022", "Functional", "Idempotent Ingestion", "Return 201 created or 200 duplicate_ignored via idempotency_key.", "server/app/routers/detections.py", "Tested"),
        ("FR-023", "Functional", "Non-Blind Association", "8.0 m Haversine + class/accuracy + same-pass track_id separation.", "server/app/services/association.py", "Tested"),
        ("FR-024", "Functional", "Atomic Code & Auto-Model", "Concurrency-safe PTH-YYYYMMDD-NNNN + auto-register unknown model_version_tag.", "server/app/services/association.py", "Tested"),
        ("FR-025", "Functional", "Evidence Upload Guard", "10 MiB cap, magic-byte/Pillow decode, Path.resolve(), SHA-256, 200/409.", "server/app/services/evidence_store.py", "Tested"),
        ("FR-026", "Functional", "Edge Health Telemetry", "Collect CPU/GPU/RAM/temp/disk/cam/GPS/FPS/queue every 30 s.", "edge/rtqi_edge/health_monitor.py", "Tested"),
        ("FR-027", "Functional", "Offline Device Rule", "Flag devices offline when heartbeat age > 120 s.", "server/app/routers/devices.py", "Tested"),
        ("FR-028", "Functional", "User & Device Admin", "Register devices, manage 4-role users, query System_Audit_Logs.", "server/app/routers/devices.py", "Tested"),
        ("FR-029", "Functional", "Dashboard & 10 KPIs", "JWT auth and live rendering of all 10 fleet & pothole KPIs.", "dashboard/js/app.js", "Tested"),
        ("FR-030", "Functional", "GIS Map & Unlocated", "Leaflet cluster/heat/filters + Unlocated Potholes drawer (lat/lon NULL).", "dashboard/js/map.js", "Tested"),
        ("FR-031", "Functional", "Detail & Bearer Blobs", "Fetch evidence via Authorization: Bearer -> URL.createObjectURL(blob).", "dashboard/js/pothole_detail.js", "Tested"),
        ("FR-032", "Functional", "RBAC Pothole Workflow", "Operator maintenance vs Reviewer verify/reject/merge/split + audit logs.", "server/app/routers/potholes.py", "Tested"),
        ("FR-033", "Functional", "Original Evidence Guard", "Block overwriting originals; restrict original download to reviewer/admin.", "server/app/routers/detections.py", "Tested"),
        ("FR-034", "Functional", "Analytics Charts", "Daily/monthly trends, device perf, confidence histogram, geo density.", "dashboard/js/analytics.js", "Tested"),
        ("FR-035", "Functional", "Filtered Exports", "CSV, XLSX, PDF report, and ZIP evidence archive + manifest.csv.", "server/app/services/exports.py", "Tested"),
        ("FR-036", "Functional", "Optional HAT Sensors", "Read ISM330DHCX (0x6B) & IIS2MDC (0x1E) over SPI0; attach Z-peak.", "edge/rtqi_edge/hat_sensors.py", "Tested"),
        ("FR-037", "Functional", "Graceful Sensor Degrade", "Run cleanly with imu_accel_z_peak_g=NULL when HAT SPI/I2C disabled.", "edge/rtqi_edge/hat_sensors.py", "Tested"),
        ("FR-038", "Functional", "Lazy/Injectable Drivers", "Lazy-import Linux HW libs so edge runs deterministically on Windows/CI.", "edge/rtqi_edge/hat_sensors.py", "Tested"),
        ("NFR-001", "Non-Functional", "Edge FPS & Latency", "Target >=10-15 FPS (TRT FP16) & <=150 ms frame-to-event latency.", "edge/main.py", "Not Executed on Hardware"),
        ("NFR-003", "Non-Functional", "Offline Preservation", "100% preservation of pending events/images across outages.", "edge/rtqi_edge/local_db.py", "Tested"),
        ("NFR-004", "Non-Functional", "Power-Loss Recovery", "WAL replay + startup reclaim of orphaned uploading rows.", "edge/rtqi_edge/local_db.py", "Tested"),
        ("NFR-009", "Non-Functional", "Credential Hashing", "PBKDF2-SHA256 + hmac.compare_digest for users and device keys.", "server/app/security.py", "Tested"),
        ("NFR-012", "Non-Functional", "Rate Limit & Upload Sec", "429 + Retry-After limiter; magic-byte/size/path containment.", "server/app/security.py", "Tested"),
        ("NFR-015", "Non-Functional", "Python 3.6.9 AST Safety", "Zero banned 3.7+ syntax/stdlib across all edge/**/*.py.", "edge/rtqi_edge/*.py", "Tested"),
    ]
    setup_sheet_banner(
        sheets["Software Requirements"],
        "Software Functional & Non-Functional Requirements Specification",
        "Synchronized with docs/SRS_HRS.md and actual codebase modules",
        ["Req ID", "Type", "Title", "Specification Summary", "Primary Source File", "Status"],
        sw_reqs,
        status_col_idx=6,
        status_options=["Not Started", "In Progress", "Blocked", "Implemented", "Tested", "Verified", "Not Executed on Hardware"],
        min_widths=[10, 14, 24, 44, 30, 22],
    )

    # =========================================================================
    # 12. Technology Stack & 13. Python Dependencies
    # =========================================================================
    setup_sheet_banner(
        sheets["Technology Stack"],
        "Technology Decision Matrix & Platform Stack",
        "Evaluated Options, Selected Stack, Versions & Engineering Justification",
        ["Component", "Options Evaluated", "Selected Technology", "Engineering Justification", "Target Version", "Mandatory/Optional"],
        [
            ("Edge Language", "Python 3.6.9, C++, Rust", "Python 3.6.9+", "Native to JetPack 4.6.6; fast 15-module design with C++ OpenCV/TRT.", "3.6.9 (Edge)", "Mandatory"),
            ("CV / Video", "OpenCV+GStreamer, DeepStream", "OpenCV + GStreamer", "Supports USB UVC & CSI-2 without DeepStream graph lock-in.", "4.1.1+", "Mandatory"),
            ("AI Runtime", "TensorRT, ONNX, Ultralytics, PyTorch", "TRT FP16 / ONNX / Mock", "Maximizes Maxwell GPU FPS; mock enables deterministic CI.", "ONNX opset 12 / TRT 8.2", "Mandatory"),
            ("Edge Storage", "SQLite WAL, TinyDB, MariaDB", "SQLite 3 (WAL mode)", "Embedded ACID relational store (not MySQL Lite); crash-safe.", "3.22+", "Mandatory"),
            ("Edge Packaging", "Native systemd vs Docker", "Native systemd + venv", "Avoids 150-300 MB Docker overhead; direct SPI/I2C/UART access.", "systemd", "Mandatory"),
            ("Backend API", "FastAPI, Flask, Django, Node.js", "FastAPI + Uvicorn", "Async-ready, Pydantic v2 validation, auto OpenAPI 3.1.", ">=0.115.0", "Mandatory"),
            ("Server DB", "PostgreSQL 15+, MySQL, SQLite", "PostgreSQL 15+ / SQLite", "Strong concurrency & indexes in prod; SQLite parity in CI.", "15+ / SA 2.0", "Mandatory"),
            ("Web Frontend", "Vanilla ES6 vs React/Vite", "Vanilla HTML5/CSS3/ES6", "Zero Node/npm build step; static mount at /.", "ES6", "Mandatory"),
            ("GIS & Charts", "Leaflet, Mapbox, Chart.js", "Leaflet 1.9.4 + Chart.js 4.4.4", "OpenStreetMap + MarkerCluster + Heat + offline canvas fallback.", "1.9.4 / 4.4.4", "Mandatory"),
            ("Reverse Proxy", "Nginx, Caddy, Traefik", "Nginx + TLS 1.2/1.3", "Terminates HTTPS, enforces 12M upload cap & security headers.", "1.18+", "Mandatory (Prod)"),
        ],
        min_widths=[16, 24, 24, 42, 18, 16],
    )

    setup_sheet_banner(
        sheets["Python Dependencies"],
        "Pinned Python & Frontend Library Dependencies",
        "Extracted from edge/requirements.txt, server/requirements.txt, examples/requirements.txt, and dashboard/index.html",
        ["Environment", "Package / Library", "Version Constraint", "Purpose", "Scope"],
        [
            ("Edge (JetPack 4.6.x)", "spidev", "==3.6", "Linux SPI0 access for ISM330DHCX IMU", "Mandatory (HW)"),
            ("Edge (JetPack 4.6.x)", "smbus2", "==0.4.3", "Linux I2C1 access for DS3231 RTC", "Mandatory (HW)"),
            ("Edge (JetPack 4.6.x)", "pyserial", "==3.5", "UART2 /dev/ttyTHS1 NMEA GNSS stream", "Mandatory (HW)"),
            ("Edge (JetPack 4.6.x)", "requests", ">=2.27.1", "HTTPS REST client for server sync", "Mandatory"),
            ("Edge (JetPack 4.6.x)", "PyYAML", ">=5.4.1", "Load edge YAML configuration & manifest", "Mandatory"),
            ("Edge (JetPack 4.6.x)", "numpy", ">=1.19.5", "Array preprocessing, IoU, letterbox math", "Mandatory"),
            ("Edge (JetPack 4.6.x)", "Pillow", ">=8.4.0", "JPEG evidence encoding, annotation, blur", "Mandatory"),
            ("Edge (JetPack Apt)", "opencv-python / Jetson.GPIO / tensorrt", "JetPack System", "Camera UVC/CSI, pin 32 1PPS, FP16 inference", "Optional / HW"),
            ("Server (Python 3.10+)", "fastapi", ">=0.115.0", "REST API framework & OpenAPI schema", "Mandatory"),
            ("Server (Python 3.10+)", "uvicorn[standard]", ">=0.30.0", "ASGI HTTP server", "Mandatory"),
            ("Server (Python 3.10+)", "pydantic", ">=2.7.0", "Request/response schema validation", "Mandatory"),
            ("Server (Python 3.10+)", "sqlalchemy", ">=2.0.30", "11-table ORM across SQLite & PostgreSQL", "Mandatory"),
            ("Server (Python 3.10+)", "alembic", ">=1.13.0", "Version-controlled DB migrations", "Mandatory"),
            ("Server (Python 3.10+)", "psycopg2-binary", ">=2.9.9", "PostgreSQL 15+ driver", "Mandatory (Prod)"),
            ("Server (Python 3.10+)", "PyJWT", ">=2.8.0", "HS256 JWT Bearer auth tokens", "Mandatory"),
            ("Server (Python 3.10+)", "python-multipart", ">=0.0.9", "Multipart image upload parsing", "Mandatory"),
            ("Server (Python 3.10+)", "openpyxl / reportlab / Pillow", ">=3.1.2 / >=4.1.0 / >=10.3.0", "XLSX/PDF exports & image magic-byte check", "Mandatory"),
            ("Server (Test)", "httpx / pytest", ">=0.27.0", "FastAPI TestClient & automated test suite", "Dev / CI"),
            ("Frontend (CDN)", "Leaflet / MarkerCluster / Heat / Chart.js", "1.9.4 / 1.5.3 / 0.2.0 / 4.4.4", "Interactive GIS map, clustering, heatmap, charts", "Mandatory (UI)"),
        ],
        min_widths=[20, 28, 22, 38, 16],
        text_cols=[3],
    )

    # =========================================================================
    # 14. Model Configuration & 15. AI Evaluation
    # =========================================================================
    setup_sheet_banner(
        sheets["Model Configuration"],
        "AI Model Configuration & Export Pipeline (edge/models/model_manifest.yaml)",
        "Custom trained pothole weights are UNVERIFIED / MISSING; deterministic mock & ONNX/TRT pipeline ready",
        ["Parameter", "Configured Value", "Description / Constraint", "Status"],
        [
            ("version_tag", "yolov8n-pothole-v1.0.0", "Model identifier recorded in Detection_Events & Model_Versions", "CONFIRMED"),
            ("architecture", "yolov8n (or yolo11n)", "Lightweight anchor-free detector suited for Jetson Nano Maxwell GPU", "CONFIRMED"),
            ("framework", "onnxruntime (CI) / tensorrt (Jetson)", "Runtime inference backend (mock supported for tests)", "CONFIRMED"),
            ("input_size", "640 x 640", "Letterboxed RGB input resolution", "CONFIRMED"),
            ("classes", "['pothole']", "v1.0 primary class (extensible to crack, surface_damage)", "CONFIRMED"),
            ("onnx_opset", "12", "Target ONNX opset for TensorRT 8.2 compatibility (export_onnx.py)", "CONFIRMED"),
            ("tensorrt_precision", "FP16 (--fp16 via trtexec)", "Compiled on target Jetson Nano B01 (never cross-compiled)", "Not Executed on Hardware"),
            ("sha256", "UNVERIFIED_WEIGHTS_NOT_EXPORTED", "Populated automatically by edge/tools/export_onnx.py", "UNVERIFIED"),
            ("calibration_status", "uncalibrated_visual", "Camera intrinsics K & H_road_plane currently null", "UNVERIFIED"),
            ("dataset_split_rule", "Sequence/recording-grouped 70/15/15", "Enforced by prepare_dataset.py to prevent temporal leakage", "Tested"),
        ],
        status_col_idx=4,
        status_options=["CONFIRMED", "UNVERIFIED", "Tested", "Not Executed on Hardware"],
        min_widths=[22, 30, 44, 22],
    )

    ws_ai = sheets["AI Evaluation"]
    last_ai = setup_sheet_banner(
        ws_ai,
        "AI Model Evaluation Metrics (Target vs. Field Actual)",
        "Repeatable metric pipeline implemented in edge/tools/evaluate_model.py; physical field weights NOT EXECUTED",
        ["Metric", "Formula / Definition", "Target Threshold", "Synthetic CI Baseline", "Physical Road Actual", "Evaluation Status"],
        [
            ("True Positives (TP)", "Matched IoU >= 0.50", "Maximized", 45, "Not Executed", "Not Executed on Hardware"),
            ("False Positives (FP)", "Unmatched detections", "Minimized", 3, "Not Executed", "Not Executed on Hardware"),
            ("False Negatives (FN)", "Missed ground-truth potholes", "Minimized", 2, "Not Executed", "Not Executed on Hardware"),
            ("Precision", "TP / (TP + FP)", ">= 0.85", "=D5/(D5+D6)", "Not Executed", "Not Executed on Hardware"),
            ("Recall", "TP / (TP + FN)", ">= 0.80", "=D5/(D5+D7)", "Not Executed", "Not Executed on Hardware"),
            ("F1 Score", "2 * Precision * Recall / (Precision + Recall)", ">= 0.82", "=2*D8*D9/(D8+D9)", "Not Executed", "Not Executed on Hardware"),
            ("mAP@50", "AP @ IoU=0.50", ">= 0.80", 0.92, "Not Executed", "Not Executed on Hardware"),
            ("mAP@50:95", "Mean AP @ IoU=0.50..0.95", ">= 0.45", 0.61, "Not Executed", "Not Executed on Hardware"),
            ("Throughput (FPS)", "1000 / Mean Latency (ms)", ">= 15 FPS (TRT FP16)", "=1000/D14", "Not Executed", "Not Executed on Hardware"),
            ("Mean Latency (ms)", "Per-frame inference time", "<= 66 ms", 12.5, "Not Executed", "Not Executed on Hardware"),
        ],
        status_col_idx=6,
        status_options=["Tested", "Not Executed on Hardware", "Verified"],
        min_widths=[20, 38, 20, 20, 18, 24],
        text_cols=[2],
    )
    for r_fmt in [8, 9, 10, 11, 12]:
        ws_ai.cell(row=r_fmt, column=4).number_format = "0.000"
    ws_ai.cell(row=13, column=4).number_format = "0.0"

    # =========================================================================
    # 16. GPS Configuration
    # =========================================================================
    setup_sheet_banner(
        sheets["GPS Configuration"],
        "GNSS Receiver (NEO-F10N-01B), Time Sync & Geolocation Configuration",
        "UART2 (/dev/ttyTHS1) + DS3231 RTC Fallback + Timestamp-Aligned Buffer",
        ["Parameter", "Value", "Source / Component", "Notes & Failure Policy"],
        [
            ("gps.enabled", "true", "edge/rtqi_edge/config_manager.py", "Enables GNSS reader thread"),
            ("gps.mode", "uart (prod) / mock (CI) / disabled", "edge/config/edge.example.yaml", "Lazy-imports pyserial for portability"),
            ("gps.port", "/dev/ttyTHS1", "Jetson J41 pins 8/10", "Requires sudo systemctl disable --now nvgetty.service"),
            ("gps.baudrate", "38400 (8N1, no flow control)", "u-blox NEO-F10N default", "Checksum-verified GGA, RMC, GSA sentences"),
            ("gps.exact_sync_tolerance_sec", "0.25", "edge/rtqi_edge/gps_manager.py", "Assigns location_assignment_method='exact_sync'"),
            ("gps.max_sync_age_sec", "5.0", "edge/rtqi_edge/gps_manager.py", "Allows linear interpolation or nearest_within_window <= 5.0 s"),
            ("gps.buffer_size", "300", "edge/rtqi_edge/gps_manager.py", "Rolling thread-safe observation ring buffer"),
            ("gps.persist_interval_sec", "5.0", "edge/rtqi_edge/gps_manager.py", "Persists breadcrumb edge_gps_observations"),
            ("hat.i2c_bus / DS3231", "1 (0x68)", "edge/rtqi_edge/time_sync.py", "Trusted at boot only when OSF flag == 0"),
            ("hat.pps_pin", "32 (J41 physical pin 32)", "edge/rtqi_edge/hat_sensors.py", "Rising-edge 1 Hz TIMEPULSE monitoring"),
            ("No-Fix Policy", "latitude=NULL, longitude=NULL", "edge/rtqi_edge/gps_manager.py", "Never fabricate coordinates; sets method='unavailable'"),
        ],
        min_widths=[28, 28, 28, 44],
    )

    # =========================================================================
    # 17. Project Directory (100% Real Workspace Files!)
    # =========================================================================
    dir_rows = [[top, rel, size, ext] for top, rel, size, ext in repo_files]
    ws_dir = sheets["Project Directory"]
    last_dir = setup_sheet_banner(
        ws_dir,
        "Repository Project Directory Listing (Actual Workspace Files)",
        "Automatically scanned from repository root (excludes .git and __pycache__)",
        ["Top Folder", "Relative Path", "Size (Bytes)", "Type"],
        dir_rows,
        min_widths=[16, 48, 14, 10],
    )
    ws_dir.cell(row=last_dir + 2, column=2, value="Total Tracked Deliverable Files (=COUNTA):").font = BOLD_FONT
    c_fc = ws_dir.cell(row=last_dir + 2, column=3, value=f"=COUNTA(B5:B{last_dir})")
    c_fc.font = BOLD_FONT
    c_fc.fill = SUMMARY_FILL
    c_fc.border = CELL_BORDER

    # =========================================================================
    # 18. Database Schema (11 Server Tables + 4 Edge SQLite Tables)
    # =========================================================================
    db_rows = [
        ("Server", "devices", "id, device_id (UQ), name, hardware_model, vehicle_id, api_key_hash, status, software_version, active_model_version, camera_id, last_heartbeat_at, last_sync_at, config_json, created_at, updated_at", "id (UUIDv4)", "—", "device_id UNIQUE"),
        ("Server", "model_versions", "id, version_tag (UQ), architecture, framework, input_width, input_height, precision_score, recall_score, f1_score, map50, map50_95, artifact_checksum, is_active, notes, created_at", "id (UUIDv4)", "—", "version_tag UNIQUE (auto-registered if unknown)"),
        ("Server", "users", "id, username (UQ), email (UQ), full_name, password_hash, role, is_active, last_login_at, created_at, updated_at", "id (UUIDv4)", "—", "username, email UNIQUE; 4 RBAC roles"),
        ("Server", "pothole_entities", "id, pothole_code (UQ), latitude, longitude, location_accuracy_m, road_segment, area_zone, status, verification_status, estimated_visual_severity, verified_physical_severity, severity_basis, max_confidence, observation_count, primary_device_id, primary_evidence_id, first_observed_at, last_observed_at, remarks, maintenance_notes, merged_into_id, created_at, updated_at", "id (UUIDv4)", "primary_device_id->devices.device_id; merged_into_id->self", "pothole_code PTH-YYYYMMDD-NNNN; lat/lon NULLABLE"),
        ("Server", "detection_events", "id, idempotency_key (UQ), pothole_id, device_id, model_version_id, model_version_tag, camera_id, frame_id, track_id, detection_class, confidence, bbox_x1..y2, frame_width/height, captured_at, detection_status, estimated_visual_severity, severity_score, severity_basis, latitude, longitude, altitude_m, gps_fix_status, hdop, satellites_used, speed_mps, heading_deg, gps_timestamp, location_accuracy_m, location_assignment_method, imu_accel_z_peak_g, received_at", "id (UUIDv4)", "pothole_id->pothole_entities; device_id->devices; model_version_id->model_versions", "idempotency_key UNIQUE; indexed lat/lon, captured_at"),
        ("Server", "detection_images", "id, event_id, pothole_id, variant, storage_path, file_name, mime_type, file_size_bytes, sha256_checksum, width_px, height_px, metadata_json, is_immutable, uploaded_at", "id (UUIDv4)", "event_id->detection_events; pothole_id->pothole_entities", "UQ(event_id, variant); is_immutable=True"),
        ("Server", "gps_observations", "id, idempotency_key (UQ), device_id, observed_at, latitude, longitude, altitude_m, fix_status, satellites_used, hdop, speed_mps, heading_deg, source, received_at", "id (UUIDv4)", "device_id->devices.device_id", "idempotency_key UNIQUE; IDX(device_id, observed_at)"),
        ("Server", "pothole_status_history", "id, pothole_id, changed_by_user_id, previous_status, new_status, previous_verification, new_verification, previous_severity, new_severity, remarks, maintenance_notes, changed_at", "id (UUIDv4)", "pothole_id->pothole_entities; changed_by_user_id->users", "Immutable workflow history"),
        ("Server", "device_health_logs", "id, device_id, recorded_at, cpu_usage_pct, gpu_usage_pct, ram_usage_pct, temperature_c, storage_free_mb, storage_total_mb, camera_status, gps_status, gps_fix_status, gps_satellites, gps_hdop, inference_fps, inference_latency_ms, detection_count_total, upload_queue_size, software_version, model_version, last_sync_at", "id (UUIDv4)", "device_id->devices.device_id", "IDX(device_id, recorded_at)"),
        ("Server", "system_audit_logs", "id, actor_type, actor_id, action, resource_type, resource_id, details_json, ip_address, created_at", "id (UUIDv4)", "—", "IDX(resource_type, resource_id), created_at"),
        ("Server", "upload_synchronization_logs", "id, device_id, event_id, evidence_id, idempotency_key, operation, sync_status, http_status, error_message, created_at", "id (UUIDv4)", "device_id->devices.device_id", "Tracks upload attempts & duplicates"),
        ("Edge SQLite", "edge_detection_events", "event_id, idempotency_key (UQ), device_id, camera_id, frame_id, track_id, detection_class, confidence, bbox_x1..y2, frame_width/height, captured_at_utc, capture_monotonic_ns, model_version, detection_status, estimated_visual_severity, severity_score, severity_basis, latitude, longitude, altitude_m, gps_fix_status, hdop, satellites_used, speed_mps, heading_deg, gps_timestamp_utc, location_accuracy_m, location_assignment_method, imu_accel_z_peak_g, sync_status, server_pothole_id, retry_count, next_retry_at_utc, last_error, created_at_utc, synced_at_utc", "event_id TEXT", "—", "WAL mode; sync_status: pending->uploading->event_synced->completed"),
        ("Edge SQLite", "edge_evidence_files", "evidence_id, event_id, variant, file_path, file_name, mime_type, file_size_bytes, sha256_checksum, width_px, height_px, metadata_json, upload_status, retry_count, next_retry_at_utc, last_error, created_at_utc, uploaded_at_utc", "evidence_id TEXT", "event_id->edge_detection_events", "Pruned FIFO ONLY when completed"),
        ("Edge SQLite", "edge_gps_observations", "observation_id, device_id, observed_at_utc, monotonic_ns, latitude, longitude, altitude_m, fix_status, satellites_used, hdop, speed_mps, heading_deg, source, synced", "observation_id TEXT", "—", "Synced flag 0/1"),
        ("Edge SQLite", "edge_sync_logs", "id (AUTOINCREMENT), entity_type, entity_id, attempt_no, status, http_status, message, attempted_at_utc", "id INTEGER", "—", "Local retry audit trail"),
    ]
    setup_sheet_banner(
        sheets["Database Schema"],
        "Complete Database Schema (11 Central Server Tables + 4 Edge SQLite WAL Tables)",
        "Matched 1:1 with server/app/models.py, server/alembic/versions/0001_initial_schema.py, and edge/sql/init_edge.sql",
        ["Tier", "Table Name", "Columns", "Primary Key", "Foreign Keys", "Constraints, Indexes & Invariants"],
        db_rows,
        min_widths=[12, 24, 48, 16, 28, 34],
    )

    # =========================================================================
    # 19. API Specifications (From server/openapi.json)
    # =========================================================================
    api_auth = {
        "/api/v1/auth/login": "Public (Rate-Limited)",
        "/api/v1/system/health": "Public",
        "/api/v1/users": "Admin JWT",
        "/api/v1/users/{user_id}": "Admin JWT",
        "/api/v1/devices/register": "Admin JWT / Bootstrap",
        "/api/v1/devices/heartbeat": "Device (X-Device-ID/Key)",
        "/api/v1/detection-events/batch": "Device (X-Device-ID/Key)",
        "/api/v1/detection-events/{event_id}/evidence": "Device (X-Device-ID/Key)",
        "/api/v1/gps-observations": "Device (X-Device-ID/Key)",
        "/api/v1/potholes/{pothole_id}/status": "Operator/Reviewer/Admin JWT",
        "/api/v1/potholes/merge": "Reviewer/Admin JWT",
        "/api/v1/potholes/{pothole_id}/split": "Reviewer/Admin JWT",
        "/api/v1/audit-logs": "Admin/Reviewer JWT",
    }
    api_rows = []
    for method, path, tags, summary in openapi_ops:
        if path == "/api/v1/detection-events":
            auth = "Device (X-Device-ID/Key)" if method == "POST" else "User JWT"
        else:
            auth = api_auth.get(path, "User JWT")
        api_rows.append([method, path, tags, auth, summary, "CONFIRMED"])
    setup_sheet_banner(
        sheets["API Specifications"],
        "Central Server REST API Specifications (/api/v1/*)",
        f"All {len(api_rows)} HTTP operations extracted directly from server/openapi.json",
        ["Method", "Endpoint Path", "Tag", "Auth / RBAC", "Operation Summary", "Parity Status"],
        api_rows,
        status_col_idx=6,
        status_options=["CONFIRMED", "Tested"],
        min_widths=[10, 36, 16, 26, 42, 14],
    )

    # =========================================================================
    # 20. Device Configuration
    # =========================================================================
    setup_sheet_banner(
        sheets["Device Configuration"],
        "Jetson Edge Device Runtime Configuration Profile",
        "Derived from edge/config/edge.example.yaml, edge/.env.example & edge/systemd/rtqi-edge.service (/opt/rtqi/venv/bin/python3)",
        ["Section", "Setting", "Default / Example Value", "Production Jetson Value", "Notes"],
        [
            ("Identity", "device_id", "jetson-nano-b01-001", "Unique per vehicle", "Slug <=64 chars matching server registration"),
            ("Camera", "camera.source_type", "usb_uvc", "usb_uvc or csi_gstreamer", "Use synthetic/folder for offline testing"),
            ("Camera", "camera.width x height @ fps", "1280 x 720 @ 15.0", "1280x720 or 1920x1080 @ 15-30", "Verify USB3 / CSI bandwidth on bench"),
            ("Preprocess", "preprocess.camera_matrix_k / dist_coeffs", "null / null", "Calibrated 3x3 + k1..p2", "UNVERIFIED until checkerboard calibration"),
            ("Preprocess", "preprocess.roi_normalized", "[0.0, 0.30, 1.0, 1.0]", "Vehicle-tuned road ROI", "Excludes sky/hood false positives"),
            ("Inference", "inference.backend", "onnx", "tensorrt (.engine FP16)", "Use mock in CI without GPU/weights"),
            ("Validator", "validator.min_consecutive_frames / cooldown", "3 of 5 / 5.0 s", "3 of 5 / 5.0 s", "Prevents 1-frame = 1-event duplication"),
            ("Validator", "validator.h_road_plane", "null", "Calibrated 3x3 homography", "null -> severity_basis='uncalibrated_visual'"),
            ("GPS", "gps.port / baudrate", "/dev/ttyTHS1 / 38400", "/dev/ttyTHS1 / 38400", "Disable nvgetty.service on Jetson"),
            ("HAT", "hat.spi_bus / i2c_bus / pps_pin", "0 / 1 / 32", "0 / 1 / 32", "Requires Jetson-IO SPI0 enabled"),
            ("Evidence", "evidence.max_storage_mb / watermark", "2048.0 / 80.0%", "Sized to microSD (>=64 GB)", "FIFO prunes completed items only"),
            ("Sync", "sync.heartbeat_interval_sec", "30.0", "30.0", "Server offline threshold = 120 s"),
        ],
        min_widths=[14, 30, 24, 24, 38],
    )

    # =========================================================================
    # 21. Implementation Roadmap & 22. Milestone Tracker
    # =========================================================================
    stages = [
        ("Stage 1", "Discovery", "Phase 0 BOM, schematic netlist, J6<->J41 pinout, risks", "docs/PHASE0_HARDWARE_DISCOVERY.md", "Implemented", "None"),
        ("Stage 2", "Requirements", "SRS (FR/NFR), HRS (HR), Use Cases, RTM", "docs/SRS_HRS.md", "Implemented", "Stage 1"),
        ("Stage 3", "Architecture", "5-layer design, stack, 8 diagrams (.mmd/.drawio/.png)", "docs/SYSTEM_ARCHITECTURE.md, diagrams/", "Implemented", "Stage 2"),
        ("Stage 4", "Hardware Integration", "Pre-power checks, rails, I2C/SPI/UART/1PPS, camera", "examples/rtqi_hat.py", "Blocked", "Physical Jetson + HAT + PSU"),
        ("Stage 5", "Jetson Environment", "JetPack 4.6.6, nvgetty off, Jetson-IO, venv", "edge/scripts/install_jetson.sh", "Blocked", "Stage 4"),
        ("Stage 6", "AI Model", "prepare_dataset, train, export_onnx, evaluate_model", "edge/tools/*.py, model_manifest.yaml", "Tested", "Real dataset/weights pending"),
        ("Stage 7", "Edge Application", "15 Python 3.6.9-safe modules + hat_sensors + main.py", "edge/rtqi_edge/*.py", "Tested", "Stage 3"),
        ("Stage 8", "Local Storage", "SQLite WAL, backoff sync, crash recovery, FIFO prune", "edge/rtqi_edge/local_db.py, upload_queue.py", "Tested", "Stage 7"),
        ("Stage 9", "Server & Database", "FastAPI core, 11 tables, Alembic, RBAC, storage guard", "server/app/models.py, security.py", "Tested", "Stage 3"),
        ("Stage 10", "APIs", "27 REST ops, idempotency, association, exports, OpenAPI", "server/app/routers/*.py, openapi.json", "Tested", "Stage 9"),
        ("Stage 11", "Dashboard", "Leaflet map, unlocated panel, Bearer-blob, Chart.js", "dashboard/index.html, js/*.js", "Tested", "Stage 10"),
        ("Stage 12", "Integration", "Automated E2E suite + Master DOCX/XLSX (Gate 1)", "tests/**, deliverables/**", "Tested", "Stages 7-11 + M6 (69 pytest passed; 6 HW skipped)"),
        ("Stage 13", "Field Trials", "Vehicle mount, calibration, speed/weather road trials", "Field Acceptance Log", "Not Started", "Stages 4, 5, 6, 12"),
        ("Stage 14", "Production Deployment", "TLS hardening, encrypted backups, monitoring cadence", "docs/PROJECT_EXECUTION_GUIDE.md", "Not Started", "Stage 13"),
    ]
    setup_sheet_banner(
        sheets["Implementation Roadmap"],
        "14-Stage Implementation Roadmap (Section 19)",
        "Dependency-aware execution stages with strict Implemented vs. Tested vs. Verified separation",
        ["Stage", "Title", "Primary Deliverables", "Key Files / Artifacts", "Status", "Dependencies / Blockers"],
        stages,
        status_col_idx=5,
        status_options=["Not Started", "In Progress", "Blocked", "Implemented", "Tested", "Verified"],
        min_widths=[10, 22, 38, 30, 14, 26],
    )

    ws_ms = sheets["Milestone Tracker"]
    ms_rows = [
        ("M1", "Phase 0 Discovery, SRS/HRS, Architecture, Roadmap, Execution Guide", "docs/*.md", "Implemented", "Complete"),
        ("M2", "8 Editable Architecture Diagrams (.mmd, .drawio, .png)", "diagrams/**, scripts/render_diagrams.py", "Tested", "All 8 200+ DPI PNGs rendered"),
        ("M3", "Edge 15-Module App + AI Tools (Python 3.6.9-safe)", "edge/**", "Tested", "Software-verified; HW checks unexecuted"),
        ("M4", "FastAPI Central Server, 11 Tables, Alembic, Exports, OpenAPI", "server/**", "Tested", "27 REST ops synchronized"),
        ("M5", "Web GIS Dashboard (Leaflet + Chart.js + Bearer-Blob)", "dashboard/**", "Tested", "Static & Unlocated Potholes ready"),
        ("M6", "Master Engineering DOCX (34 Ch) & Technical XLSX (29 Sheets)", "deliverables/**, scripts/build_*.py", "Implemented", "Generated reproducibly from repo"),
        ("M7", "Comprehensive Automated Test Suite (Gate 1)", "tests/**, pytest.ini", "Tested", "69 passed, 6 hardware-only skipped as Not Executed on Hardware"),
        ("HW-1", "Bench Electrical, HAT Sensors, Camera & Vehicle Road Trials", "Physical Hardware Stack", "Blocked", "Not Executed on Hardware"),
    ]
    last_ms = setup_sheet_banner(
        ws_ms,
        "Project Milestone & Gate Tracker",
        "Live status summary computed via Excel COUNTIF formulas",
        ["Milestone", "Scope", "Owned Deliverables", "Status", "Remarks"],
        ms_rows,
        status_col_idx=4,
        status_options=["Not Started", "In Progress", "Blocked", "Implemented", "Tested", "Verified"],
        min_widths=[12, 42, 30, 14, 34],
    )
    ms_sum = last_ms + 2
    for idx, st in enumerate(["Tested", "Implemented", "In Progress", "Blocked", "Verified"]):
        ws_ms.cell(row=ms_sum + idx, column=3, value=f"Count '{st}':").font = BOLD_FONT
        c = ws_ms.cell(row=ms_sum + idx, column=4, value=f'=COUNTIF(D5:D{last_ms},"{st}")')
        c.font = BOLD_FONT
        c.fill = SUMMARY_FILL
        c.border = CELL_BORDER

    # =========================================================================
    # 23. Test Cases & 24. Test Results
    # =========================================================================
    tc_rows = [
        ("TC-EDGE-01", "Software", "Python 3.6.9 AST & Banned Stdlib Scan", "All edge/**/*.py parse under 3.6 AST; zero monotonic_ns/dataclasses/fromisoformat.", "Automated", "Tested"),
        ("TC-EDGE-02", "Software", "Camera Reconnect & FrameProcessor", "Mock disconnect triggers backoff; ROI/letterbox preserves raw frame & blur score.", "Automated", "Tested"),
        ("TC-EDGE-03", "Software", "Tracker, Cooldown & SeverityEstimator", "3-frame confirmation + 5s cooldown -> 1 event; confidence != severity.", "Automated", "Tested"),
        ("TC-EDGE-04", "Software", "NMEA Parser, TimeSync & GPS Failure", "Valid GGA/RMC parsed; unavailable GPS produces NULL lat/lon (never fabricated).", "Automated", "Tested"),
        ("TC-EDGE-05", "Software", "Evidence SHA-256, Privacy Blur & FIFO Prune", "Original unaltered; blur on derivatives only; FIFO deletes ONLY completed.", "Automated", "Tested"),
        ("TC-EDGE-06", "Software", "SQLite WAL Outbox & Power-Loss Recovery", "event_synced->completed only after evidence; orphaned uploading resets cleanly.", "Automated", "Tested"),
        ("TC-SRV-01", "Software", "11-Table Schema, Alembic & OpenAPI Parity", "alembic upgrade head succeeds; server/openapi.json == app.openapi().", "Automated", "Tested"),
        ("TC-SRV-02", "Software", "Idempotency, Auto-Model & Pothole Code", "Duplicate key returns 200; same-pass distinct track_ids never merge.", "Automated", "Tested"),
        ("TC-SRV-03", "Software", "4-Role RBAC, Rate Limit & Upload Security", "Operator blocked from verify (403); magic-byte/path-traversal/409 verified.", "Automated", "Tested"),
        ("TC-SRV-04", "Software", "Analytics KPIs & CSV/XLSX/PDF/ZIP Exports", "All 10 KPIs exact; all 4 export formats valid with linked GPS/evidence.", "Automated", "Tested"),
        ("TC-UI-01", "Software", "Dashboard Static, Bearer-Blob & Unlocated", "DOM IDs intact; fetch()+Bearer->ObjectURL; NULL lat/lon excluded from Leaflet.", "Automated", "Tested"),
        ("TC-DOC-01", "Software", "Deliverables DOCX (34 Ch) & XLSX (29 Sheets)", "TOC XML, 8 PNGs, 29 sheets, BOM=92+11, formulas & filters verified.", "Automated", "Tested"),
        ("TC-HW-01", "Hardware", "HAT Standalone Rails & J6.2/4 Isolation", "TP7=5.00V+-2%, TP8=3.30V+-2%, J6.2/4=0V with J5 open.", "Hardware Bench", "Not Executed on Hardware"),
        ("TC-HW-02", "Hardware", "Mated I2C/SPI/UART/1PPS & Camera Bring-Up", "WHO_AM_I 0x6B/0x40, DS3231 0x68, NEO-F10N NMEA, 1PPS, /dev/video*.", "Hardware Bench", "Not Executed on Hardware"),
        ("TC-HW-03", "Hardware", "Vehicle Field Trials (20/40/60 km/h)", "Sustained >=10-15 FPS, <10m geo-tag error, <80 C SoC, offline/online recovery.", "Vehicle Field", "Not Executed on Hardware"),
    ]
    setup_sheet_banner(
        sheets["Test Cases"],
        "Master Test Case Catalog (Software Automated vs. Hardware Bench/Field)",
        "Software checks executed via pytest (69 passed); 6 hardware-only cases skipped as Not Executed on Hardware",
        ["Test ID", "Category", "Title", "Acceptance Criteria", "Mode", "Status"],
        tc_rows,
        status_col_idx=6,
        status_options=["Planned / M7", "Tested", "Verified", "Not Executed on Hardware"],
        min_widths=[14, 12, 34, 46, 16, 24],
    )

    ws_tr = sheets["Test Results"]
    tr_rows = [
        [
            tc[0],
            tc[1],
            tc[2],
            "PASS" if tc[4] == "Automated" else "Not Executed on Hardware",
            "Verified in pytest suite (69 passed, 6 hardware-only skipped as Not Executed on Hardware)"
            if tc[4] == "Automated"
            else "Skipped in pytest (6 hardware-only tests); requires physical Jetson + HAT + vehicle",
        ]
        for tc in tc_rows
    ]
    last_tr = setup_sheet_banner(
        ws_tr,
        "Test Execution Results Ledger",
        "Verified software pytest execution (69 passed) vs. 6 hardware-only tests marked Not Executed on Hardware",
        ["Test ID", "Category", "Test Name", "Result Status", "Execution Evidence / Notes"],
        tr_rows,
        status_col_idx=4,
        status_options=["PASS", "FAIL", "Pending Gate 1 pytest run", "Not Executed on Hardware"],
        min_widths=[14, 12, 34, 26, 44],
    )
    tr_sum = last_tr + 2
    ws_tr.cell(row=tr_sum, column=3, value="Total Automated Test Cases (=COUNTIF):").font = BOLD_FONT
    ws_tr.cell(row=tr_sum, column=4, value=f'=COUNTIF(B5:B{last_tr},"Software")').border = CELL_BORDER
    ws_tr.cell(row=tr_sum + 1, column=3, value="Total Software Passed (=COUNTIF):").font = BOLD_FONT
    c_pass = ws_tr.cell(row=tr_sum + 1, column=4, value=f'=COUNTIF(D5:D{last_tr},"PASS")')
    c_pass.font = BOLD_FONT
    c_pass.fill = GREEN_FILL
    c_pass.border = CELL_BORDER
    ws_tr.cell(row=tr_sum + 2, column=3, value="Total Hardware Not Executed (=COUNTIF):").font = BOLD_FONT
    ws_tr.cell(row=tr_sum + 2, column=4, value=f'=COUNTIF(D5:D{last_tr},"Not Executed on Hardware")').border = CELL_BORDER

    # =========================================================================
    # 25. Risk Register, 26. Troubleshooting, 27. Maintenance Schedule
    # =========================================================================
    setup_sheet_banner(
        sheets["Risk Register"],
        "Hardware, Software, AI & Security Risk Register",
        "Synced with docs/PHASE0_HARDWARE_DISCOVERY.md §5.3 & docs/SYSTEM_ARCHITECTURE.md §9.2",
        ["Risk ID", "Domain", "Severity", "Risk Description", "Mitigation / Action Plan", "Status"],
        [
            ("RISK-01", "Hardware", "High", "J5 Direct Rail Join: Bridging J5 while J25/J28 connected shorts/back-feeds 5V rails.", "Keep J5 OPEN for bring-up; physical lockout on J25/J28 if ever bridged.", "Open"),
            ("RISK-02", "Hardware", "High", "Partial Power-Down Leakage: Unpowered peer ICs fed via shared 3.3V UART/SPI pins.", "Power both boards together; set TX/SPI/RST Hi-Z before disabling rails.", "Open"),
            ("RISK-03", "Hardware", "High", "Buck UVLO (~11.38V) vs 3S Battery Sag: Saggy 3S pack fails to restart LM76005.", "Use >=12.5V bench, 4S/12-24V vehicle DC, or 15V PD (never 5V USB bank).", "Open"),
            ("RISK-04", "Hardware", "Medium", "USB-C Hot-Plug Inrush: Q2 body diode charges 67uF V_BUS before PD contract.", "Scope TP9/TP5 during hot-plug with target PD bank & cables.", "Open"),
            ("RISK-05", "Hardware", "Medium", "Loaded 5V_SYS Droop & Thermal: L2/25-mil trace drop under Jetson GPU+camera spikes.", "Qualify J6.2/4 >=4.75V under full CUDA+camera load before J5 bridging.", "Open"),
            ("RISK-06", "Hardware", "Medium", "J1 Antenna Bias Short: Passive DC-shorted antenna overloads 3V3_GNSS via 10R R2.", "Confirm active/DC-blocked L1/L5 antenna before connecting J1.", "Open"),
            ("RISK-07", "AI / CV", "Medium", "Custom Weights & Camera Calibration Missing: Visual severity is uncalibrated.", "SeverityEstimator labels severity_basis='uncalibrated_visual' until calibrated.", "Mitigated"),
            ("RISK-08", "Security", "Medium", "Vehicle Physical Access / SD Theft: Attacker reads X-Device-Key or evidence.", "Lockable enclosure, chmod 600 env, write-only device key, optional LUKS.", "Mitigated"),
            ("RISK-09", "KiCad", "Low", "KiCad conversion has 16 ERC & 340 DRC findings (starved thermals/courtyards).", "Do not fabricate from uncleaned KiCad port; use verified Altium Rev2_Prod.", "Mitigated"),
        ],
        status_col_idx=3,
        status_options=["High", "Medium", "Low"],
        min_widths=[10, 12, 10, 42, 42, 14],
    )

    setup_sheet_banner(
        sheets["Troubleshooting"],
        "Operational & Bench Troubleshooting Matrix",
        "Hardware, OS, Edge Sync, Server API & Dashboard Diagnostics",
        ["Issue ID", "Subsystem", "Symptom", "Probable Cause", "Resolution"],
        [
            ("TS-01", "HAT Power", "TP7 (5V_SYS) = 0 V", "Input <11.38V UVLO (e.g., 5V USB) or blown F1/F2", "Apply >=12.5V at J3 or 15V PD at J4; check F1/F2 & TP5."),
            ("TS-02", "Jetson SPI", "/dev/spidev0.0 missing", "Jetson-IO SPI0 DT overlay not enabled/rebooted", "Run sudo /opt/nvidia/jetson-io/jetson-io.py -> spi1 -> reboot."),
            ("TS-03", "Jetson UART", "/dev/ttyTHS1 garbled or busy", "nvgetty.service owns UART2 console", "sudo systemctl disable --now nvgetty.service; check dialout."),
            ("TS-04", "GNSS", "Valid NMEA sentences but no fix", "Indoors or antenna fault on J1", "Move antenna to open sky; inspect J1 U.FL & 3V3_GNSS."),
            ("TS-05", "RTC", "DS3231 untrusted clock warning", "OSF flag=1 (CR2032 missing/depleted)", "Install CR2032 in BT1 and sync RTC from UTC/NTP."),
            ("TS-06", "Edge Sync", "Rows stuck in uploading after crash", "Sudden power loss mid-HTTP upload", "Verify recover_interrupted_uploads() executes at startup."),
            ("TS-07", "Server API", "409 Conflict on evidence upload", "Same (event_id, variant) with mismatched SHA-256/ID", "Inspect edge_evidence_files checksum vs server detection_images."),
            ("TS-08", "Dashboard", "Broken evidence images in modal", "Missing Authorization: Bearer header", "Confirm dashboard/js/api.js fetches blob with Bearer token."),
        ],
        min_widths=[10, 14, 28, 30, 42],
    )

    setup_sheet_banner(
        sheets["Maintenance Schedule"],
        "Regular System Maintenance Schedule (Section 21)",
        "Scheduled Backup, Telemetry, Security, Hardware & AI Calibration Tasks",
        ["Cadence", "Subsystem", "Maintenance Task", "Script / Tool", "Success Criteria"],
        [
            ("Daily", "Central Server", "Encrypted pg_dump/sqlite3 + evidence archive via openssl enc -aes-256-cbc -salt -pbkdf2; prune >30d", "server/scripts/backup_db.sh", "Non-empty .tar.gz.enc + .sha256 archive created & off-hosted"),
            ("Weekly", "Fleet Health", "Inspect offline devices (>120s), SoC temp (>75C), queue depth", "GET /api/v1/devices", "Zero unresolved offline or overheating units"),
            ("Weekly", "Data Hygiene", "Triage unverified & Unlocated potholes; check df -h (<75%)", "Dashboard + df -h", "Bounded review queue & >=25% free disk"),
            ("Monthly", "Security & DB", "Audit System_Audit_Logs, apt security updates, restore drill", "server/scripts/restore_db.sh", "Staging restore drill passes cleanly"),
            ("Monthly", "Edge Hardware", "Clean camera lens, check mounts, J1 coax, J5 OPEN, CR2032", "rtqi_hat.py rtc", "Clean optics, tight mounts, DS3231 OSF == 0"),
            ("Quarterly", "AI & Secrets", "Re-evaluate mAP@50 on verified/rejected set; rotate JWT/keys", "edge/tools/evaluate_model.py", "Updated Model_Versions benchmark & rotated secrets"),
        ],
        min_widths=[12, 16, 40, 28, 34],
    )

    # =========================================================================
    # 28. Configuration Parameters (Edge YAML+ENV + Server ENV)
    # =========================================================================
    setup_sheet_banner(
        sheets["Configuration Parameters"],
        "Complete Edge & Server Configuration Parameter Reference",
        "Extracted 1:1 from edge/rtqi_edge/config_manager.py, edge/.env.example (/etc/rtqi-edge/edge.env), and server/app/config.py",
        ["Component", "Parameter / Env Var", "Default Value", "Type / Unit", "Description"],
        [
            ("Edge", "device_id / RTQI_DEVICE_ID", "jetson-nano-01", "str (1..64)", "Unique device slug"),
            ("Edge", "server.base_url / RTQI_SERVER_BASE_URL", "http://127.0.0.1:8000/api/v1", "URL", "Central server REST API base URL (/etc/rtqi-edge/edge.env)"),
            ("Edge", "camera.source_type / RTQI_CAMERA_SOURCE", "synthetic (env: usb_uvc)", "enum", "synthetic | folder | usb_uvc | csi_gstreamer"),
            ("Edge", "preprocess.target_size", "[640, 640]", "Tuple[int,int]", "Letterboxed AI input dimensions"),
            ("Edge", "preprocess.blur_laplacian_threshold", "50.0", "float", "Laplacian variance threshold for is_blurry"),
            ("Edge", "inference.backend / RTQI_INFERENCE_BACKEND", "mock (env: onnx)", "enum", "mock | onnx | ultralytics | tensorrt"),
            ("Edge", "validator.min_confidence", "0.45", "float [0..1]", "Minimum confidence for candidate acceptance"),
            ("Edge", "validator.min_consecutive_frames / window", "3 / 5", "int", "Temporal confirmation N-of-M rule"),
            ("Edge", "validator.cooldown_seconds", "5.0", "float (sec)", "Deduplication cooldown per pothole pass"),
            ("Edge", "gps.port / RTQI_GPS_BAUDRATE", "/dev/ttyTHS1 / 38400", "str / int", "u-blox NEO-F10N UART interface"),
            ("Edge", "gps.exact_sync_tolerance_sec / max_sync_age_sec", "0.25 / 5.0", "float (sec)", "Timestamp alignment & staleness cutoff"),
            ("Edge", "evidence.high_watermark_pct / max_storage_mb", "80.0 / 1024.0 (ex: 2048)", "float", "FIFO completed-only pruning triggers"),
            ("Edge", "evidence.privacy_blur_enabled", "false", "bool", "Optional upper-ROI blur on annotated/thumbnail"),
            ("Edge", "sync.base_backoff_sec / max_backoff_sec", "2.0 / 300.0", "float (sec)", "Exponential backoff retry limits"),
            ("Edge", "sync.heartbeat_interval_sec", "30.0", "float (sec)", "Device health heartbeat cadence"),
            ("Server", "DATABASE_URL", "sqlite:///./rtqi_server.db", "str (DSN)", "PostgreSQL 15+ DSN in prod"),
            ("Server", "EVIDENCE_STORAGE_ROOT", "./data/evidence", "path", "Root folder for immutable & derivative JPEGs"),
            ("Server", "JWT_SECRET_KEY / JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "dev-secret / 480", "str / int (min)", "HS256 token signing & lifetime"),
            ("Server", "ASSOCIATION_RADIUS_M", "8.0", "float (m)", "Haversine search radius for entity association"),
            ("Server", "SAME_PASS_TRACK_WINDOW_SEC", "10.0", "float (sec)", "Prevents merging distinct side-by-side track_ids"),
            ("Server", "MAX_ASSOCIATION_ACCURACY_M", "25.0", "float (m)", "Max GPS error allowed for auto-association"),
            ("Server", "HEARTBEAT_OFFLINE_THRESHOLD_SEC", "120", "int (sec)", "Marks device offline after missed heartbeats"),
            ("Server", "MAX_EVIDENCE_UPLOAD_BYTES", "10485760", "int (bytes)", "10 MiB upload size ceiling (HTTP 413)"),
            ("Server", "RATE_LIMIT_ENABLED / LOGIN / API / DEVICE", "true / 20 / 300 / 600", "bool / req per 60s", "In-memory sliding-window rate limiter"),
            ("Server", "ALLOW_VIEWER_ORIGINAL_EVIDENCE", "false", "bool", "Restricts original image downloads to reviewer/admin"),
        ],
        min_widths=[12, 38, 24, 16, 42],
    )

    # =========================================================================
    # 29. Requirement Traceability (Real Files!)
    # =========================================================================
    rtm_rows = [
        ("FR-001, FR-002", "Edge: Camera Manager", "edge/rtqi_edge/camera_manager.py", "TC-EDGE-02 (+ TC-HW-02)", "Tested"),
        ("FR-003", "Edge: Frame Processor", "edge/rtqi_edge/frame_processor.py", "TC-EDGE-02", "Tested"),
        ("FR-004, FR-005", "Edge: AI Inference & Event Mgr", "edge/rtqi_edge/ai_inference.py, event_manager.py", "TC-EDGE-03", "Tested"),
        ("FR-006, FR-007", "Edge: Validator & SeverityEstimator", "edge/rtqi_edge/detection_validator.py", "TC-EDGE-03", "Tested"),
        ("FR-008, FR-009", "Edge: Detection Tracker", "edge/rtqi_edge/detection_tracker.py", "TC-EDGE-03", "Tested"),
        ("FR-010 – FR-013", "Edge: GPS & Time Sync", "edge/rtqi_edge/gps_manager.py, time_sync.py", "TC-EDGE-04 (+ TC-HW-02)", "Tested"),
        ("FR-014 – FR-016", "Edge: Evidence Manager", "edge/rtqi_edge/evidence_manager.py", "TC-EDGE-05", "Tested"),
        ("FR-017 – FR-020", "Edge: Local DB & Upload Queue", "edge/rtqi_edge/local_db.py, upload_queue.py, edge/sql/init_edge.sql", "TC-EDGE-06", "Tested"),
        ("FR-021, FR-022", "Server: Auth & Ingestion API", "server/app/security.py, server/app/routers/auth.py, server/app/routers/detections.py", "TC-SRV-02, TC-SRV-03", "Tested"),
        ("FR-023, FR-024", "Server: Association & Registry", "server/app/services/association.py", "TC-SRV-02", "Tested"),
        ("FR-025, FR-033", "Server: Evidence Storage & Guard", "server/app/services/evidence_store.py, server/app/routers/detections.py", "TC-SRV-03", "Tested"),
        ("FR-026 – FR-028", "Edge/Server: Health, Devices, Users", "edge/rtqi_edge/health_monitor.py, server/app/routers/devices.py, server/app/routers/auth.py", "TC-SRV-03", "Tested"),
        ("FR-029 – FR-032", "Dashboard & Pothole Workflow", "dashboard/index.html, dashboard/js/pothole_detail.js, server/app/routers/potholes.py", "TC-UI-01, TC-SRV-03", "Tested"),
        ("FR-034, FR-035", "Server/Dashboard: Analytics & Exports", "server/app/routers/analytics.py, server/app/routers/exports.py, dashboard/js/analytics.js", "TC-SRV-04", "Tested"),
        ("FR-036 – FR-038", "Edge: HAT Sensors & Portability", "edge/rtqi_edge/hat_sensors.py, edge/rtqi_edge/config_manager.py", "TC-EDGE-01", "Tested"),
        ("NFR-001 – NFR-025", "Cross-Cutting Quality & Security", "edge/rtqi_edge/*, server/app/routers/*, dashboard/js/pothole_detail.js", "TC-EDGE-01..06, TC-SRV-01..04, TC-DOC-01", "Tested"),
        ("HR-001 – HR-013", "Layer A: Hardware & Bench Stack", "docs/PHASE0_HARDWARE_DISCOVERY.md, examples/rtqi_hat.py", "TC-HW-01..03", "Not Executed on Hardware"),
    ]
    ws_rtm = sheets["Requirement Traceability"]
    last_rtm = setup_sheet_banner(
        ws_rtm,
        "Requirement Traceability Matrix (RTM)",
        "End-to-end linkage: Requirement -> Design Module -> Real Source File -> Test Case -> Status",
        ["Requirement ID(s)", "Design Module", "Real Repository Source File(s)", "Test Case(s)", "Status"],
        rtm_rows,
        status_col_idx=5,
        status_options=["Not Started", "In Progress", "Blocked", "Implemented", "Tested", "Verified", "Not Executed on Hardware"],
        min_widths=[18, 28, 46, 24, 24],
    )
    rtm_sum = last_rtm + 2
    ws_rtm.cell(row=rtm_sum, column=4, value="Software Tested Trace Rows (=COUNTIF):").font = BOLD_FONT
    c_t = ws_rtm.cell(row=rtm_sum, column=5, value=f'=COUNTIF(E5:E{last_rtm},"Tested")')
    c_t.font = BOLD_FONT
    c_t.fill = GREEN_FILL
    c_t.border = CELL_BORDER
    ws_rtm.cell(row=rtm_sum + 1, column=4, value="Hardware Not Executed Rows (=COUNTIF):").font = BOLD_FONT
    c_hw = ws_rtm.cell(row=rtm_sum + 1, column=5, value=f'=COUNTIF(E5:E{last_rtm},"Not Executed on Hardware")')
    c_hw.font = BOLD_FONT
    c_hw.fill = AMBER_FILL
    c_hw.border = CELL_BORDER

    # =========================================================================
    # 1. Project Overview (Master Navigation Hub with HYPERLINK + Live KPIs)
    # =========================================================================
    ws_ov = sheets["Project Overview"]
    ov_rows = [
        ("1", "Project Overview", "Master navigation index, KPI summary formulas & status legend", '=HYPERLINK("#\'Project Overview\'!A1","Open Sheet")', "Active"),
        ("2", "Scope and Requirements", "v1.0 in-scope items vs unverified peripherals & future scope", '=HYPERLINK("#\'Scope and Requirements\'!A1","Open Sheet")', "CONFIRMED"),
        ("3", "Hardware BOM", "All 92 Rev2_Prod BOM rows + 11 DNP designators + SUM formulas", '=HYPERLINK("#\'Hardware BOM\'!A1","Open Sheet")', "CONFIRMED"),
        ("4", "Hardware Inventory", "Jetson B01, RTQI HAT, Central Server & external peripherals", '=HYPERLINK("#\'Hardware Inventory\'!A1","Open Sheet")', "CONFIRMED"),
        ("5", "PCB Components", "Active ICs (U1..U11), MOSFETs, protection, connectors", '=HYPERLINK("#\'PCB Components\'!A1","Open Sheet")', "CONFIRMED"),
        ("6", "PCB Pinout", "40-pin J6 header nets, directions, polarities & pull-ups", '=HYPERLINK("#\'PCB Pinout\'!A1","Open Sheet")', "CONFIRMED"),
        ("7", "Jetson Pin Mapping", "Physical J41 vs logical Tegra T210 GPIO & safe bench testing", '=HYPERLINK("#\'Jetson Pin Mapping\'!A1","Open Sheet")', "CONFIRMED"),
        ("8", "Sensor Connections", "U1 GNSS, U2 IMU, U3 Mag, U4 RTC, Camera & Antenna buses", '=HYPERLINK("#\'Sensor Connections\'!A1","Open Sheet")', "CONFIRMED"),
        ("9", "Wiring Matrix", "Inter-board harnesses, power inputs & J5 open rule", '=HYPERLINK("#\'Wiring Matrix\'!A1","Open Sheet")', "CONFIRMED"),
        ("10", "Power Budget", "Live mW/mA SUM formulas & unverified Jetson/cam load notes", '=HYPERLINK("#\'Power Budget\'!A1","Open Sheet")', "UNVERIFIED"),
        ("11", "Software Requirements", "FR-001..FR-038 & NFRs mapped to real repo modules", '=HYPERLINK("#\'Software Requirements\'!A1","Open Sheet")', "Tested"),
        ("12", "Technology Stack", "Evaluated options, selected stack & Native-vs-Docker rationale", '=HYPERLINK("#\'Technology Stack\'!A1","Open Sheet")', "CONFIRMED"),
        ("13", "Python Dependencies", "Edge, Server, Example & Frontend CDN pinned dependencies", '=HYPERLINK("#\'Python Dependencies\'!A1","Open Sheet")', "CONFIRMED"),
        ("14", "Model Configuration", "YOLOv8n/YOLO11n ONNX/TRT manifest & leakage-free split", '=HYPERLINK("#\'Model Configuration\'!A1","Open Sheet")', "CONFIRMED"),
        ("15", "AI Evaluation", "Target vs synthetic CI formulas vs Not Executed field column", '=HYPERLINK("#\'AI Evaluation\'!A1","Open Sheet")', "Not Executed on Hardware"),
        ("16", "GPS Configuration", "NEO-F10N UART, DS3231 RTC fallback, sync & no-fix policy", '=HYPERLINK("#\'GPS Configuration\'!A1","Open Sheet")', "CONFIRMED"),
        ("17", "Project Directory", "Live inventory of real repository files across all folders", '=HYPERLINK("#\'Project Directory\'!A1","Open Sheet")', "CONFIRMED"),
        ("18", "Database Schema", "All 11 Server PostgreSQL/SQLAlchemy tables + 4 Edge SQLite tables", '=HYPERLINK("#\'Database Schema\'!A1","Open Sheet")', "CONFIRMED"),
        ("19", "API Specifications", "All 27 /api/v1/* endpoints from server/openapi.json", '=HYPERLINK("#\'API Specifications\'!A1","Open Sheet")', "CONFIRMED"),
        ("20", "Device Configuration", "Jetson YAML/systemd configuration profile", '=HYPERLINK("#\'Device Configuration\'!A1","Open Sheet")', "CONFIRMED"),
        ("21", "Implementation Roadmap", "14-stage engineering roadmap with blocking dependencies", '=HYPERLINK("#\'Implementation Roadmap\'!A1","Open Sheet")', "Tested"),
        ("22", "Milestone Tracker", "M1..M7 & HW-1 status summary with COUNTIF formulas", '=HYPERLINK("#\'Milestone Tracker\'!A1","Open Sheet")', "Tested"),
        ("23", "Test Cases", "Automated software vs physical hardware test catalog", '=HYPERLINK("#\'Test Cases\'!A1","Open Sheet")', "CONFIRMED"),
        ("24", "Test Results", "69 software pytest passed vs 6 hardware Not Executed on Hardware", '=HYPERLINK("#\'Test Results\'!A1","Open Sheet")', "Tested"),
        ("25", "Risk Register", "Hardware, AI, Security & KiCad conversion risks", '=HYPERLINK("#\'Risk Register\'!A1","Open Sheet")', "CONFIRMED"),
        ("26", "Troubleshooting", "Bench & production diagnostics playbook", '=HYPERLINK("#\'Troubleshooting\'!A1","Open Sheet")', "CONFIRMED"),
        ("27", "Maintenance Schedule", "Daily/weekly/monthly/quarterly ops & encrypted backups", '=HYPERLINK("#\'Maintenance Schedule\'!A1","Open Sheet")', "CONFIRMED"),
        ("28", "Configuration Parameters", "Complete Edge YAML/ENV & Server ENV parameter dictionary", '=HYPERLINK("#\'Configuration Parameters\'!A1","Open Sheet")', "CONFIRMED"),
        ("29", "Requirement Traceability", "Full FR/NFR/HR -> Module -> Real File -> Test Case matrix", '=HYPERLINK("#\'Requirement Traceability\'!A1","Open Sheet")', "Tested"),
    ]
    last_ov = setup_sheet_banner(
        ws_ov,
        "RTQI Pothole Detection System — Master Technical Workbook (29 Worksheets)",
        "IIIT Sri City / STRG  |  NVIDIA Jetson Nano 4GB B01 + RTQI_Jetson_HAT Rev2_Prod  |  Companion to RTQI-DOC-ENG-001",
        ["#", "Worksheet Name", "Content Description", "Navigation Link", "Readiness / Status"],
        ov_rows,
        status_col_idx=5,
        status_options=["CONFIRMED", "UNVERIFIED", "Tested", "In Progress", "Not Executed on Hardware", "Active"],
        min_widths=[6, 26, 52, 16, 24],
        back_link=False,
    )
    for r_i in range(5, last_ov + 1):
        ws_ov.cell(row=r_i, column=4).font = LINK_FONT

    # Workbook KPI Summary Box below Navigation Table
    k_r = last_ov + 2
    ws_ov.cell(row=k_r, column=2, value="Workbook Cross-Sheet Metrics (Live Formulas)").font = BOLD_FONT
    kpis = [
        ("Total Worksheets in Workbook:", f"=COUNTA(B5:B{last_ov})"),
        ("Assembled HAT BOM Placements:", f"='Hardware BOM'!G{sum_r+1}"),
        ("DNP / Omitted PCB Pads/Resistors:", f"='Hardware BOM'!G{sum_r+2}"),
        ("Total Tracked Repository Files:", f"='Project Directory'!C{last_dir+2}"),
        ("Total Server + Edge DB Tables:", f"=COUNTA('Database Schema'!B5:B{4+len(db_rows)})"),
        ("Total REST API Operations:", f"=COUNTA('API Specifications'!B5:B{4+len(api_rows)})"),
        ("Total Edge Power Budget (mW, incl. unverified estimates):", f"='Power Budget'!F{tot_r}"),
    ]
    ws_ov.column_dimensions["B"].width = max(ws_ov.column_dimensions["B"].width or 26, 40)
    for idx, (lbl, formula) in enumerate(kpis):
        r = k_r + 1 + idx
        c_l = ws_ov.cell(row=r, column=2, value=lbl)
        c_l.font = BOLD_FONT
        c_l.fill = ZEBRA_FILL
        c_l.border = CELL_BORDER
        c_l.alignment = Alignment(wrap_text=True, vertical="center", horizontal="left")
        c_v = ws_ov.cell(row=r, column=3, value=formula)
        c_v.font = BOLD_FONT
        c_v.fill = SUMMARY_FILL
        c_v.border = CELL_BORDER
        c_v.alignment = Alignment(vertical="center", horizontal="right")
        ws_ov.row_dimensions[r].height = 30 if len(lbl) > 36 else 22

    # Color Legend
    lg_r = k_r + len(kpis) + 2
    ws_ov.cell(row=lg_r, column=2, value="Status Color Legend:").font = BOLD_FONT
    for idx, (lbl, fill) in enumerate([
        ("CONFIRMED / Tested / Verified / PASS", GREEN_FILL),
        ("PROBABLE / In Progress / Not Executed on Hardware", AMBER_FILL),
        ("UNVERIFIED / MISSING / Blocked / High Risk", RED_FILL),
        ("Implemented (Code/Docs Ready, Pending Next Gate)", BLUE_FILL),
    ]):
        c = ws_ov.cell(row=lg_r + 1 + idx, column=2, value=lbl)
        c.fill = fill
        c.font = BODY_FONT
        c.border = CELL_BORDER

    wb.save(str(OUT_XLSX))
    print(f"Successfully generated {OUT_XLSX} ({OUT_XLSX.stat().st_size:,} bytes, {len(wb.sheetnames)} sheets)")
    return OUT_XLSX


if __name__ == "__main__":
    build_workbook()
