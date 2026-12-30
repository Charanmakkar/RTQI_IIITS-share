#!/usr/bin/env python3
"""
Generates RTQI_RPi5_V4_Cost_Estimate.xlsx — Formula-driven 7-sheet INR (₹)
budget & manufacturing comparison workbook for RTQI RPi5 HAT V4 (65x56 mm, 1 oz Cu, HASL).

Sheets:
  1. Executive_Summary       (All-in landed INR totals + Qty 1/5/10/50 + HASL vs ENIG note)
  2. V4_BOM_Itemized         (All 76 items, live INR formulas linked to FX rate)
  3. Top_Cost_Drivers        (Top 15 cost drivers: LCSC vs DigiKey vs Mouser vs India Dom.)
  4. PCB_Fab_&_PCBA          (2-Layer 65x56mm 1oz HASL ultra-budget vs optional ENIG!)
  5. Accessories_&_Landed    (L1/L5 antenna, 20mm standoffs, 2 shunts, shipping, duty/GST)
  6. V2_V3_V4_Comparison     (Side-by-side deltas: V2 ₹6,826 -> V3 ₹5,449 -> V4!)
  7. Procurement_Assumptions (Editable FX ₹92.90/USD, HSN codes, cost-saving tips)
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from design_spec import FX_USD_INR, build_components, get_price

ROOT = Path(__file__).resolve().parent.parent
OUT_XLSX = ROOT / "Outputs" / "BOM" / "RTQI_RPi5_V4_Cost_Estimate.xlsx"
PREV_DIR = ROOT / "Previews"
OUT_XLSX.parent.mkdir(parents=True, exist_ok=True)
PREV_DIR.mkdir(parents=True, exist_ok=True)

HDR_FILL = PatternFill("solid", fgColor="1E3A5F")
SUB_FILL = PatternFill("solid", fgColor="D9E6F2")
ACC_FILL = PatternFill("solid", fgColor="E2F0D9")
WARN_FILL = PatternFill("solid", fgColor="FFF2CC")
HDR_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
BOLD = Font(name="Calibri", size=10, bold=True)
TITLE = Font(name="Calibri", size=14, bold=True, color="1E3A5F")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
INR_FMT = "₹#,##0.00"
INR_INT = "₹#,##0"


def hdr(ws, row: int, ncols: int):
    for c in range(1, ncols + 1):
        cell = ws.cell(row, c)
        cell.fill = HDR_FILL
        cell.font = HDR_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[row].height = 26


def autofit(ws, max_w: int = 48):
    for col in ws.columns:
        mx = 10
        letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.value is not None and not str(cell.value).startswith("="):
                mx = max(mx, min(max_w, len(str(cell.value)) + 3))
        ws.column_dimensions[letter].width = mx


def main():
    comps = build_components()
    wb = openpyxl.Workbook()

    ws_exec = wb.active
    ws_exec.title = "Executive_Summary"
    ws_bom = wb.create_sheet("V4_BOM_Itemized")
    ws_drv = wb.create_sheet("Top_Cost_Drivers")
    ws_fab = wb.create_sheet("PCB_Fab_&_PCBA")
    ws_acc = wb.create_sheet("Accessories_&_Landed")
    ws_cmp = wb.create_sheet("V2_V3_V4_Comparison")
    ws_ass = wb.create_sheet("Procurement_Assumptions")

    # ---------------- Sheet 7: Procurement_Assumptions ----------------
    ws_ass["A1"] = "RTQI RPi5 HAT V4 — Procurement & Cost Assumptions"
    ws_ass["A1"].font = TITLE
    ws_ass.merge_cells("A1:D1")
    for i, h in enumerate(["Parameter", "Value", "Units / Format", "Notes / Source"], 1):
        ws_ass.cell(3, i, h)
    hdr(ws_ass, 3, 4)
    ass_rows = [
        ("USD to INR Reference Rate", FX_USD_INR, "INR / USD", "Matches RTQI_HW baseline (editable!)"),
        ("PCB Area", 36.40, "cm² (65×56 mm)", "-33% smaller than V3 (85×64 mm = 54.4 cm²)"),
        ("Copper Weight", 1, "oz / ft² (35 µm)", "Lowest fab cost; 2.2-2.5 mm traces >= 1.82 mm IPC min"),
        ("Surface Finish (Baseline)", "Lead-Free HASL", "Ultra-budget", "ENIG optional (+₹1,500 batch) for flat LGA-14 stencil paste"),
        ("India Import Duty + IGST Factor", 0.3098, "fraction (~31%)", "10% BCD + 10% SWS + 18% IGST on CIF (HSN 8542/8534)"),
        ("India Domestic GST", 0.18, "fraction (18%)", "Reclaimable ITC for institute/company GSTIN"),
        ("Contingency Buffer", 0.15, "fraction (15%)", "Spares, yield & FX drift"),
        ("PCB MOQ", 5, "boards / order", "JLCPCB / LionCircuits standard"),
        ("Lead Time — Imported", "10–14 days", "calendar days", "JLCPCB + DHL Express + customs"),
        ("Lead Time — India Dom.", "7–10 days", "calendar days", "LionCircuits / PCBPower"),
    ]
    for r, row in enumerate(ass_rows, 4):
        for c, v in enumerate(row, 1):
            cell = ws_ass.cell(r, c, v)
            cell.border = BORDER
        if r == 4:
            ws_ass.cell(r, 2).fill = WARN_FILL
    autofit(ws_ass)

    # ---------------- Sheet 2: V4_BOM_Itemized ----------------
    ws_bom["A1"] = f"RTQI RPi5 HAT V4 — Complete Itemized BOM (All {len(comps)} Items, Dynamic INR)"
    ws_bom["A1"].font = TITLE
    ws_bom.merge_cells("A1:L1")
    bom_hdrs = ["Ref", "Category", "Zone", "Value", "MPN", "Qty", "Status",
                "LCSC (USD)", "LCSC (₹)", "DigiKey (₹)", "Mouser (₹)", "India Dom. (₹)"]
    for i, h in enumerate(bom_hdrs, 1):
        ws_bom.cell(3, i, h)
    hdr(ws_bom, 3, len(bom_hdrs))
    r0 = 4
    raw = {"lcsc": 0.0, "dk": 0.0, "ms": 0.0, "ind": 0.0}
    grouped: dict[str, list] = defaultdict(lambda: [0, 0.0, 0.0, 0.0, 0.0])
    for idx, c in enumerate(comps):
        rr = r0 + idx
        lc, dk, ms, ind, _ = get_price(c.mpn, c.value)
        vals = [c.ref, c.category, c.zone, c.value, c.mpn, 1, c.populate, lc,
                f"=F{rr}*H{rr}*Procurement_Assumptions!$B$4",
                f"=F{rr}*{dk}*Procurement_Assumptions!$B$4",
                f"=F{rr}*{ms}*Procurement_Assumptions!$B$4",
                f"=F{rr}*{ind}*Procurement_Assumptions!$B$4"]
        for ci, v in enumerate(vals, 1):
            cell = ws_bom.cell(rr, ci, v)
            cell.border = BORDER
        ws_bom.cell(rr, 8).number_format = "$#,##0.00"
        for ci in (9, 10, 11, 12):
            ws_bom.cell(rr, ci).number_format = INR_FMT
        raw["lcsc"] += lc * FX_USD_INR
        raw["dk"] += dk * FX_USD_INR
        raw["ms"] += ms * FX_USD_INR
        raw["ind"] += ind * FX_USD_INR
        g = grouped[c.mpn]
        g[0] += 1
        g[1] = lc * FX_USD_INR
        g[2] = dk * FX_USD_INR
        g[3] = ms * FX_USD_INR
        g[4] = ind * FX_USD_INR
    r_tot = r0 + len(comps)
    ws_bom.cell(r_tot, 1, "TOTAL (1× Board)").font = BOLD
    ws_bom.cell(r_tot, 6, f"=SUM(F{r0}:F{r_tot-1})").font = BOLD
    for col, lcol in [(9, "I"), (10, "J"), (11, "K"), (12, "L")]:
        cell = ws_bom.cell(r_tot, col, f"=SUM({lcol}{r0}:{lcol}{r_tot-1})")
        cell.font = BOLD
        cell.fill = ACC_FILL
        cell.number_format = INR_FMT
        cell.border = BORDER
    autofit(ws_bom)

    # ---------------- Sheet 3: Top_Cost_Drivers ----------------
    ws_drv["A1"] = "Top 15 BOM Cost Drivers (Grouped by MPN, 1× Board, INR ₹)"
    ws_drv["A1"].font = TITLE
    ws_drv.merge_cells("A1:H1")
    for i, h in enumerate(["Rank", "MPN", "Qty", "LCSC Unit (₹)", "LCSC Ext (₹)", "DigiKey Ext (₹)", "India Dom. Ext (₹)", "% of LCSC BOM"], 1):
        ws_drv.cell(3, i, h)
    hdr(ws_drv, 3, 8)
    sorted_drv = sorted(grouped.items(), key=lambda kv: kv[1][0] * kv[1][1], reverse=True)[:15]
    for rank, (mpn, (q, lc_i, dk_i, ms_i, ind_i)) in enumerate(sorted_drv, 1):
        rr = 3 + rank
        ws_drv.cell(rr, 1, rank).border = BORDER
        ws_drv.cell(rr, 2, mpn).border = BORDER
        ws_drv.cell(rr, 3, q).border = BORDER
        ws_drv.cell(rr, 4, round(lc_i, 2)).number_format = INR_FMT
        ws_drv.cell(rr, 5, f"=C{rr}*D{rr}").number_format = INR_FMT
        ws_drv.cell(rr, 6, round(q * dk_i, 2)).number_format = INR_FMT
        ws_drv.cell(rr, 7, round(q * ind_i, 2)).number_format = INR_FMT
        ws_drv.cell(rr, 8, f"=E{rr}/V4_BOM_Itemized!$I${r_tot}").number_format = "0.0%"
        for c in range(1, 9):
            ws_drv.cell(rr, c).border = BORDER
    autofit(ws_drv)

    # ---------------- Sheet 4: PCB_Fab_&_PCBA ----------------
    ws_fab["A1"] = "PCB Fabrication & Assembly Quotes (2-Layer 65×56 mm, 1 oz Cu, Lead-Free HASL)"
    ws_fab["A1"].font = TITLE
    ws_fab.merge_cells("A1:E1")
    for i, h in enumerate(["Line Item", "JLCPCB (₹)", "LionCircuits India (₹)", "PCBWay Turnkey (₹)", "Notes"], 1):
        ws_fab.cell(3, i, h)
    hdr(ws_fab, 3, 5)
    fab_items = [
        ("Bare PCB (5-pc MOQ, 2L, 65×56mm, 1oz Cu, LF-HASL)", 550, 1450, 2600, "Huge drop vs V3 2oz ENIG (₹3,200/₹4,800/₹7,400)!"),
        ("Stainless Steel SMD Stencil (single-side, frameless)", 650, 1100, 1500, "Optional if hand-soldering w/ syringe paste"),
        ("SMD Setup & Engineering Fee", 1200, 2200, 3200, "Single-sided top SMD only"),
        ("SMD Placement (59 SMD parts, ~half of V3!)", 450, 900, 1400, "Excl. 14 copper test pads"),
        ("THT Hand Soldering (J1, J6, JP1 — only 3 parts!)", 350, 600, 1100, "Down from 9 THT parts in V3"),
        ("Basic Optical / Continuity QC", 350, 600, 1000, "X-ray recommended for LGA-14 in prod"),
    ]
    for idx, row in enumerate(fab_items, 4):
        for ci, v in enumerate(row, 1):
            cell = ws_fab.cell(idx, ci, v)
            cell.border = BORDER
            if ci in (2, 3, 4):
                cell.number_format = INR_INT
    ws_fab.cell(10, 1, "TOTAL FAB + PCBA (HASL Baseline)").font = BOLD
    for ci, lcol in [(2, "B"), (3, "C"), (4, "D")]:
        c = ws_fab.cell(10, ci, f"=SUM({lcol}4:{lcol}9)")
        c.font = BOLD
        c.fill = ACC_FILL
        c.number_format = INR_INT
        c.border = BORDER
    ws_fab.cell(12, 1, "Optional ENIG Finish Upgrade (+₹/batch)").font = BOLD
    for ci, v in [(2, 1500), (3, 1800), (4, 2400)]:
        c = ws_fab.cell(12, ci, v)
        c.number_format = INR_INT
        c.fill = WARN_FILL
        c.border = BORDER
    ws_fab.cell(12, 5, "Recommended if ordering PCBA reflow for flat LGA-14 paste!").border = BORDER
    autofit(ws_fab)

    # ---------------- Sheet 5: Accessories_&_Landed ----------------
    ws_acc["A1"] = "External Accessories, Shipping & Mounting Hardware"
    ws_acc["A1"].font = TITLE
    ws_acc.merge_cells("A1:E1")
    for i, h in enumerate(["Accessory / Charge", "Imported (₹)", "India Dom. (₹)", "Turnkey (₹)", "Notes"], 1):
        ws_acc.cell(3, i, h)
    hdr(ws_acc, 3, 5)
    acc_items = [
        ("Dual-Band L1/L5 Active GNSS Antenna + U.FL-SMA Pigtail", 1450, 1650, 2100, "Required for NEO-F10N"),
        ("4× 20 mm M2.5 Brass Standoffs + Screws", 150, 120, 260, "Clears Active Cooler & USB/ETH (no Kapton wing!)"),
        ("2× 2.54 mm Jumper Shunts (JP1 only!)", 30, 30, 60, "Down from 6 shunts in V3"),
        ("International Express Shipping (DHL/FedEx)", 2800, 350, 3800, "Domestic courier ₹350"),
    ]
    for idx, row in enumerate(acc_items, 4):
        for ci, v in enumerate(row, 1):
            cell = ws_acc.cell(idx, ci, v)
            cell.border = BORDER
            if ci in (2, 3, 4):
                cell.number_format = INR_INT
    ws_acc.cell(8, 1, "TOTAL ACCESSORIES + SHIPPING").font = BOLD
    for ci, lcol in [(2, "B"), (3, "C"), (4, "D")]:
        c = ws_acc.cell(8, ci, f"=SUM({lcol}4:{lcol}7)")
        c.font = BOLD
        c.fill = ACC_FILL
        c.number_format = INR_INT
        c.border = BORDER
    autofit(ws_acc)

    # ---------------- Sheet 6: V2_V3_V4_Comparison ----------------
    ws_cmp["A1"] = "Evolution & Cost Reduction: RPi5 HAT V2 vs V3 (Isolated) vs V4 (Non-Isolated Low-Cost)"
    ws_cmp["A1"].font = TITLE
    ws_cmp.merge_cells("A1:E1")
    for i, h in enumerate(["Subsystem / Metric", "V2 (Rev2_RPi5)", "V3 (Isolated)", "V4 (Low-Cost Non-Iso)", "V4 Delta vs V3"], 1):
        ws_cmp.cell(3, i, h)
    hdr(ws_cmp, 3, 5)
    cmp_rows = [
        ("PCB Size, Copper & Finish", "65×56 mm, 2 oz ENIG", "85×64 mm, 2 oz ENIG", "65×56 mm, 1 oz HASL", "-33% area, ~80% cheaper bare PCB!"),
        ("Total Footprints (Pop + TP)", "109 (96 + 9 TP)", "174 (113 + 60 TP + DNP)", f"{len(comps)} (62 + 14 TP)", "-56% fewer footprints!"),
        ("Isolation Barrier", "None", "ISO7742+ISO7763+moat (₹538)", "NONE (unified GND)", "Saves ₹538 + eliminates moat!"),
        ("Input Power & Protection", "USB-C PD + XT30 + LM74700", "Phoenix + LM74700 + SQJA60EP", "WJ500V + AOD409 + Zener", "Saves ~₹526"),
        ("5.1V / 5A Buck IC + L2", "LM76005 + Bourns (₹688)", "LM76005 + Bourns (₹688)", "AP64501 + FXL0630 (₹148)", "Saves ~₹540!"),
        ("3.3V Rail", "TPS7A2033 300mA LDO", "LM76003 + L3 3.5A Buck (₹529)", "AP2112K-3.3 600mA LDO (₹10)", "Saves ~₹519!"),
        ("GNSS + 1PPS", "NEO-F10N-01B", "NEO-F10N-01B + TPS22917", "NEO-F10N-01B (direct)", "Saves ~₹56 (load sw/JP_G)"),
        ("IMU + Magnetometer", "ISM330DHCX + IIS2MDC", "ISM330DHCX + IIS2MDC", "ISM330DHCX ONLY", "Saves ~₹320 (drops MAG+SWI)"),
        ("Raw BOM (LCSC, 1×)", 6826, 5449, f"=V4_BOM_Itemized!I{r_tot}", f"=D12-C12"),
        ("All-In Landed (1× JLCPCB)", 27734, 28105, "=Executive_Summary!B11", "=D13-C13"),
        ("All-In Landed (1× India Dom.)", 30274, 32837, "=Executive_Summary!C11", "=D14-C14"),
    ]
    for r, row in enumerate(cmp_rows, 4):
        for ci, v in enumerate(row, 1):
            cell = ws_cmp.cell(r, ci, v)
            cell.border = BORDER
        if r >= 12:
            for ci in (2, 3, 4, 5):
                ws_cmp.cell(r, ci).number_format = INR_INT
            ws_cmp.cell(r, 4).fill = ACC_FILL
            ws_cmp.cell(r, 5).font = BOLD
    autofit(ws_cmp)

    # ---------------- Sheet 1: Executive_Summary ----------------
    ws_exec["A1"] = "RTQI RPi5 HAT V4 — Executive Budget Estimate (INR ₹, Ultra-Simple Non-Isolated)"
    ws_exec["A1"].font = Font(name="Calibri", size=15, bold=True, color="1E3A5F")
    ws_exec.merge_cells("A1:E1")
    ws_exec["A2"] = f"FX Basis: ₹{FX_USD_INR:.2f}/USD | 65×56 mm 2-Layer 1 oz Cu HASL | {len(comps)} items (62 pop + 14 TPs) | Unified GND"
    ws_exec["A2"].font = Font(italic=True, size=9, color="555555")
    ws_exec.merge_cells("A2:E2")
    for i, h in enumerate(["Cost Component (1× Populated Prototype)", "Budget Imported\n(JLCPCB + LCSC)", "India Domestic\n(LionCircuits + Dom.)", "Turnkey Premium\n(PCBWay + DigiKey)", "Formula / Notes"], 1):
        ws_exec.cell(4, i, h)
    hdr(ws_exec, 4, 5)
    exec_rows = [
        ("Raw Populated BOM (1× Board)", f"=V4_BOM_Itemized!I{r_tot}", f"=V4_BOM_Itemized!L{r_tot}", f"=V4_BOM_Itemized!J{r_tot}", "Excl. fab, shipping, tax"),
        ("Bare PCB + Stencil + PCBA Setup (5-pc MOQ, HASL)", "=PCB_Fab_&_PCBA!B10", "=PCB_Fab_&_PCBA!C10", "=PCB_Fab_&_PCBA!D10", "+₹1,500–2,400 optional ENIG"),
        ("Accessories & Shipping", "=Accessories_&_Landed!B8", "=Accessories_&_Landed!C8", "=Accessories_&_Landed!D8", "L1/L5 ant, standoffs, DHL"),
        ("Subtotal (Pre-Tax/Duty)", "=SUM(B5:B7)", "=SUM(C5:C7)", "=SUM(D5:D7)", "Ex-customs/GST"),
        ("Customs Duty / GST", "=B8*Procurement_Assumptions!$B$8", "=C8*Procurement_Assumptions!$B$9", "=D8*Procurement_Assumptions!$B$8", "30.98% import / 18% GST"),
        ("Contingency Buffer (15%)", "=(B8+B9)*Procurement_Assumptions!$B$10", "=(C8+C9)*Procurement_Assumptions!$B$10", "=(D8+D9)*Procurement_Assumptions!$B$10", "Spares / yield / FX"),
        ("ALL-IN LANDED TOTAL (1× Board, INR ₹)", "=B8+B9+B10", "=C8+C9+C10", "=D8+D9+D10", "Ready-to-bench-test budget"),
    ]
    for idx, row in enumerate(exec_rows, 5):
        for ci, v in enumerate(row, 1):
            cell = ws_exec.cell(idx, ci, v)
            cell.border = BORDER
            if ci in (2, 3, 4):
                cell.number_format = INR_INT
            if idx in (8, 11):
                cell.font = BOLD
                cell.fill = ACC_FILL if idx == 11 else SUB_FILL

    ws_exec["A14"] = "Volume Scaling Estimate (Per-Board Unit Cost, Budget Imported LCSC + JLCPCB, HASL)"
    ws_exec["A14"].font = BOLD
    for i, h in enumerate(["Batch Qty", "BOM Unit (₹)", "Fab+PCBA Unit (₹)", "Landed Unit (₹)", "Total Batch (₹)"], 1):
        ws_exec.cell(15, i, h)
    hdr(ws_exec, 15, 5)
    vol_data = [(1, 1.00, 1.00), (5, 0.88, 0.28), (10, 0.80, 0.19), (50, 0.66, 0.10)]
    for i, (qty, bom_f, fab_f) in enumerate(vol_data, 16):
        ws_exec.cell(i, 1, qty).border = BORDER
        ws_exec.cell(i, 2, f"=B5*{bom_f}").number_format = INR_INT
        ws_exec.cell(i, 3, f"=B6*{fab_f}").number_format = INR_INT
        ws_exec.cell(i, 4, f"=(B{i}+C{i}+1630)*(1+Procurement_Assumptions!$B$8)*1.10").number_format = INR_INT
        ws_exec.cell(i, 5, f"=A{i}*D{i}").number_format = INR_INT
        for c in range(1, 6):
            ws_exec.cell(i, c).border = BORDER
    autofit(ws_exec)
    wb.save(OUT_XLSX)

    # ---------------- Plot Cost Comparison Charts ----------------
    bom_lc, bom_ind, bom_dk = raw["lcsc"], raw["ind"], raw["dk"]
    l_jlc = (bom_lc + 3550 + 4430) * 1.3098 * 1.15
    l_ind = (bom_ind + 6850 + 2150) * 1.18 * 1.15
    l_dk = (bom_dk + 10800 + 6220) * 1.3098 * 1.15

    fig, axs = plt.subplots(1, 3, figsize=(15.5, 4.9), dpi=160)
    fig.suptitle("RTQI RPi5 HAT V4 — Cost Cutting & Budget Summary (INR ₹, @ ₹92.90/USD)", fontsize=12.5, fontweight="bold")

    # Panel 1: V2 vs V3 vs V4 Raw LCSC BOM!
    b_vers = ["V2\n(Rev2_RPi5)", "V3\n(Isolated)", "V4\n(Non-Iso Low-Cost)"]
    b_vals = [6826, 5449, bom_lc]
    bars0 = axs[0].bar(b_vers, b_vals, color=["#64748b", "#2b6cb0", "#16a34a"], edgecolor="#1a202c", width=0.55)
    for bar, v in zip(bars0, b_vals):
        axs[0].text(bar.get_x() + bar.get_width() / 2, v + 180, f"₹{v:,.0f}", ha="center", fontweight="bold", fontsize=9.8)
    axs[0].set(title="Raw 1× LCSC BOM Evolution", ylabel="INR (₹)", ylim=(0, 8200))
    axs[0].grid(axis="y", alpha=0.3)

    # Panel 2: V4 1× All-In Landed Cost
    labels = ["Budget Imported\n(JLCPCB+LCSC)", "India Domestic\n(LionCircuits)", "Turnkey Premium\n(PCBWay+DigiKey)"]
    landed = [l_jlc, l_ind, l_dk]
    bars1 = axs[1].bar(labels, landed, color=["#2f855a", "#2b6cb0", "#805ad5"], edgecolor="#1a202c", width=0.55)
    for bar, v in zip(bars1, landed):
        axs[1].text(bar.get_x() + bar.get_width() / 2, v + 700, f"₹{v:,.0f}", ha="center", fontweight="bold", fontsize=9.3)
    axs[1].set(title="1× Board All-In Landed (HASL Baseline)", ylabel="INR (₹)", ylim=(0, max(landed) * 1.24))
    axs[1].grid(axis="y", alpha=0.3)

    # Panel 3: Top 8 V4 BOM Drivers (LCSC ₹)
    top8 = sorted_drv[:8]
    axs[2].barh([k for k, _ in top8][::-1], [v[0] * v[1] for _, v in top8][::-1], color="#1E6091", edgecolor="#1a202c")
    axs[2].set(title="Top 8 V4 BOM Drivers (LCSC ₹)", xlabel="Ext. Cost (₹)")
    axs[2].grid(axis="x", alpha=0.3)

    plt.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(PREV_DIR / "RTQI_RPi5_V4_Cost_Charts.png", bbox_inches="tight")
    plt.close(fig)

    print(f"V4 Raw BOM 1x: LCSC=₹{bom_lc:,.0f} (vs V3 ₹5,449, save ₹{5449-bom_lc:,.0f}!) | DK=₹{bom_dk:,.0f} | India=₹{bom_ind:,.0f}")
    print(f"V4 All-In 1x Landed (HASL): JLCPCB=₹{l_jlc:,.0f} | India=₹{l_ind:,.0f} | Turnkey=₹{l_dk:,.0f}")


if __name__ == "__main__":
    main()
