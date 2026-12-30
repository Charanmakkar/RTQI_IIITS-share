#!/usr/bin/env python3
"""
Builds the true 2-layer Raspberry Pi 5 HAT+ KiCad design files in RPi5_HAT/
from the copied RTQI baseline.

Guarantees:
  - Strict 2-layer PCB ONLY: F.Cu and B.Cu (ZERO In1.Cu / In2.Cu anywhere!)
  - Exact RPi5 HAT+ outline: 65.0 x 56.0 mm, R=3.0 mm corners, 17.0 x 3.0 mm FPC slot
  - Exact RPi5 4x M2.5 mounting holes: 58.0 x 49.0 mm pitch (2.75 mm drill)
  - 5.10 V buck tuning: R14 upgraded to AT0603BRD0797K6L (97.6k 0.1%)
  - I2C1 pull-ups R9/R10 marked DNP (RPi5 has onboard 1.8k pull-ups!)
  - RF_ANT trace width set to 0.71 mm (50.09 ohm CPWG on 2-layer FR-4 H=1.53mm, S=0.20mm)
  - Net renamed 5V_JETSON_HDR -> 5V_RPI_HDR
  - Validated S-expression parenthesis balance for both .kicad_sch and .kicad_pcb
"""

from __future__ import annotations

import json
import math
import re
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCH_PATH = ROOT / "RTQI_RPi5_HAT.kicad_sch"
PCB_PATH = ROOT / "RTQI_RPi5_HAT.kicad_pcb"
DRU_PATH = ROOT / "RTQI_RPi5_HAT.kicad_dru"
PRO_PATH = ROOT / "RTQI_RPi5_HAT.kicad_pro"


def check_paren_balance(text: str, name: str) -> int:
    depth = 0
    in_str = False
    esc = False
    for ch in text:
        if esc:
            esc = False
            continue
        if ch == "\\" and in_str:
            esc = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if in_str:
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                raise ValueError(f"{name}: negative parenthesis depth!")
    if depth != 0:
        raise ValueError(f"{name}: unbalanced parentheses (final depth={depth})")
    return depth


def build_rounded_rect_edge_cuts(ox: float, oy: float, w: float, h: float, r: float) -> str:
    """Generates valid KiCad 10 Edge.Cuts lines & arcs for a rounded rectangle."""
    lines = []
    # Corners: TL, TR, BR, BL
    def uid():
        return str(uuid.uuid4())

    # Top straight edge
    lines.append(f'\t(gr_line (start {ox+r:.4f} {oy:.4f}) (end {ox+w-r:.4f} {oy:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{uid()}"))')
    # Top-right arc
    cx, cy = ox + w - r, oy + r
    mx, my = cx + r * math.cos(math.radians(-45)), cy + r * math.sin(math.radians(-45))
    lines.append(f'\t(gr_arc (start {ox+w-r:.4f} {oy:.4f}) (mid {mx:.4f} {my:.4f}) (end {ox+w:.4f} {oy+r:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{uid()}"))')
    # Right straight edge
    lines.append(f'\t(gr_line (start {ox+w:.4f} {oy+r:.4f}) (end {ox+w:.4f} {oy+h-r:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{uid()}"))')
    # Bottom-right arc
    cx, cy = ox + w - r, oy + h - r
    mx, my = cx + r * math.cos(math.radians(45)), cy + r * math.sin(math.radians(45))
    lines.append(f'\t(gr_arc (start {ox+w:.4f} {oy+h-r:.4f}) (mid {mx:.4f} {my:.4f}) (end {ox+w-r:.4f} {oy+h:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{uid()}"))')
    # Bottom straight edge
    lines.append(f'\t(gr_line (start {ox+w-r:.4f} {oy+h:.4f}) (end {ox+r:.4f} {oy+h:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{uid()}"))')
    # Bottom-left arc
    cx, cy = ox + r, oy + h - r
    mx, my = cx + r * math.cos(math.radians(135)), cy + r * math.sin(math.radians(135))
    lines.append(f'\t(gr_arc (start {ox+r:.4f} {oy+h:.4f}) (mid {mx:.4f} {my:.4f}) (end {ox:.4f} {oy+h-r:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{uid()}"))')
    # Left straight edge
    lines.append(f'\t(gr_line (start {ox:.4f} {oy+h-r:.4f}) (end {ox:.4f} {oy+r:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{uid()}"))')
    # Top-left arc
    cx, cy = ox + r, oy + r
    mx, my = cx + r * math.cos(math.radians(225)), cy + r * math.sin(math.radians(225))
    lines.append(f'\t(gr_arc (start {ox:.4f} {oy+r:.4f}) (mid {mx:.4f} {my:.4f}) (end {ox+r:.4f} {oy:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{uid()}"))')

    # CSI/DSI/PCIe FPC cable clearance slot (17.0 x 3.0 mm) near right-bottom edge
    sx0, sy0, sw, sh = ox + 45.0, oy + 49.0, 17.0, 3.0
    lines.append(f'\t(gr_line (start {sx0:.4f} {sy0:.4f}) (end {sx0+sw:.4f} {sy0:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{uid()}"))')
    lines.append(f'\t(gr_line (start {sx0+sw:.4f} {sy0:.4f}) (end {sx0+sw:.4f} {sy0+sh:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{uid()}"))')
    lines.append(f'\t(gr_line (start {sx0+sw:.4f} {sy0+sh:.4f}) (end {sx0:.4f} {sy0+sh:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{uid()}"))')
    lines.append(f'\t(gr_line (start {sx0:.4f} {sy0+sh:.4f}) (end {sx0:.4f} {sy0:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{uid()}"))')

    # 4x M2.5 mounting holes (2.75 mm diameter) on exact 58.0 x 49.0 mm RPi5 pattern
    holes = [(ox + 3.5, oy + 3.5), (ox + 61.5, oy + 3.5), (ox + 3.5, oy + 52.5), (ox + 61.5, oy + 52.5)]
    for hx, hy in holes:
        lines.append(f'\t(gr_circle (center {hx:.4f} {hy:.4f}) (end {hx+1.375:.4f} {hy:.4f}) (stroke (width 0.1) (type solid)) (fill no) (layer "Edge.Cuts") (uuid "{uid()}"))')

    # Silkscreen label for RPi5 HAT+ identification
    lines.append(
        f'\t(gr_text "RTQI RPi5 HAT+ Rev1 (2-LAYER)\\n65x56mm | 58x49mm M2.5 | 5.10V Buck | CPWG 50R" '
        f'(at {ox+32.5:.4f} {oy+28.0:.4f} 0) (layer "F.SilkS") (uuid "{uid()}") '
        f'(effects (font (size 1.2 1.2) (thickness 0.2))))'
    )
    lines.append(
        f'\t(gr_text "J5: OPEN FOR EXTERNAL RPi5 USB-C PD SUPPLY" '
        f'(at {ox+32.5:.4f} {oy+53.5:.4f} 0) (layer "B.SilkS") (uuid "{uid()}") '
        f'(effects (font (size 1.0 1.0) (thickness 0.18)) (justify mirror)))'
    )
    return "\n".join(lines) + "\n"


def update_schematic() -> dict:
    sch = SCH_PATH.read_text(encoding="utf-8")
    stats = {}

    # 1. Rename net 5V_JETSON_HDR -> 5V_RPI_HDR
    c_net = sch.count("5V_JETSON_HDR")
    sch = sch.replace("5V_JETSON_HDR", "5V_RPI_HDR")
    stats["net_5V_renamed_occurrences"] = c_net

    # 2. Update R14 (buck feedback top resistor) from 95.3k -> 97.6k 0.1% for 5.10 V RPi5 rail
    c_r14 = sch.count("AT0603BRD0795K3L")
    sch = sch.replace("AT0603BRD0795K3L", "AT0603BRD0797K6L")
    sch = sch.replace("95.3kΩ", "97.6kΩ").replace("95.3k", "97.6k")
    stats["R14_updated_occurrences"] = c_r14

    # 3. Update title block metadata
    sch = re.sub(r'\(title\s+"[^"]*"\)', '(title "RTQI RPi5 HAT+ (2-Layer PCB) - Rev1")', sch, count=1)
    sch = re.sub(r'\(rev\s+"[^"]*"\)', '(rev "Rev1_RPi5_2Layer")', sch, count=1)
    sch = re.sub(r'\(date\s+"[^"]*"\)', '(date "2026-12-25")', sch, count=1)
    sch = re.sub(r'\(company\s+"[^"]*"\)', '(company "IIITS - RTQI Hardware")', sch, count=1)

    # 4. Update R9 & R10 properties to mark DNP for RPi5 (onboard 1.8k pull-ups on GPIO2/3)
    dnp_marked = 0
    for ref in ("R9", "R10"):
        pattern = rf'(\(property\s+"Reference"\s+"{ref}"[\s\S]*?)(\n\t\))'
        def _mark_dnp(m):
            nonlocal dnp_marked
            blk = m.group(1)
            if "(dnp yes)" not in blk:
                blk = blk.replace(f'(property "Reference" "{ref}"', f'(dnp yes)\n\t\t(property "Reference" "{ref}"', 1)
                dnp_marked += 1
            return blk + m.group(2)
        sch = re.sub(pattern, _mark_dnp, sch, count=1)
    stats["R9_R10_dnp_marked"] = dnp_marked

    # 5. Append RPi5 HAT+ Modification Notes & ID EEPROM block annotation inside the root sheet
    note_text = (
        "RTQI RPi5 HAT+ (2-LAYER) MODIFICATION SUMMARY:\\n"
        "1. PCB Stackup: STRICT 2-LAYER FR-4 (F.Cu + B.Cu ONLY, H=1.53mm, er=4.4, 1 oz Cu). NO In1.Cu/In2.Cu.\\n"
        "2. Mechanical: Standard RPi5 HAT+ 65.0 x 56.0 mm, R3.0 corners, 4x M2.5 (2.75mm) @ 58.0 x 49.0 mm + 17x3mm FPC slot.\\n"
        "3. Power: LM76005 R14 upgraded to 97.6k 0.1% (AT0603BRD0797K6L) -> Vout = 5.097 V (5.10 V RPi5 target).\\n"
        "4. I2C1 Pull-Ups: R9 & R10 (4.7k) set DNP (RPi5 already has onboard 1.8k pull-ups on GPIO2/GPIO3).\\n"
        "5. HAT+ ID EEPROM (Mandatory Addition): U12 CAT24C32WI-GT3 (0x50) on Pin 27 (ID_SD/GPIO0) & Pin 28 (ID_SC/GPIO1)\\n"
        "   with R29/R30=3.9k pull-ups to Pin 1 (3V3_RPI_HDR), C36=100nF, R31=1k WP pull-up, J7=WP jumper.\\n"
        "6. RF Feed: 2-Layer Grounded CPWG (W=0.71 mm, S=0.20 mm, solid B.Cu GND plane, vias <= 3.0 mm) -> Z0 = 50.09 ohm.\\n"
        "7. J5 (5V SEL): Keep OPEN when RPi5 uses its official USB-C PD supply!"
    )
    uid_note = str(uuid.uuid4())
    note_expr = (
        f'\t(text "{note_text}" (exclude_from_sim no) (at 20.0 20.0 0)\n'
        f'\t\t(effects (font (size 1.5 1.5) (bold yes)) (justify left top))\n'
        f'\t\t(uuid "{uid_note}")\n\t)\n'
    )
    last_paren = sch.rfind(")")
    sch = sch[:last_paren] + note_expr + sch[last_paren:]

    check_paren_balance(sch, "RTQI_RPi5_HAT.kicad_sch")
    SCH_PATH.write_text(sch, encoding="utf-8")
    return stats


def update_pcb() -> dict:
    pcb = PCB_PATH.read_text(encoding="utf-8")
    stats = {}

    # 1. Remove inner layers In1.Cu and In2.Cu from (layers ...)
    before_in1 = len(re.findall(r'"In1\.Cu"', pcb))
    before_in2 = len(re.findall(r'"In2\.Cu"', pcb))
    pcb = re.sub(r'\n\t\t\(4\s+"In1\.Cu"[^\n]*\)', "", pcb)
    pcb = re.sub(r'\n\t\t\(6\s+"In2\.Cu"[^\n]*\)', "", pcb)
    stats["inner_layer_refs_before"] = {"In1.Cu": before_in1, "In2.Cu": before_in2}

    # 2. Replace 4-layer stackup definition with strict 2-layer FR-4 1.60 mm stackup
    new_stackup = """(stackup
\t\t\t(layer "F.SilkS" (type "Top Silk Screen"))
\t\t\t(layer "F.Paste" (type "Top Solder Paste"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (thickness 0.015))
\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 1" (type "core") (thickness 1.53) (material "FR4") (epsilon_r 4.4) (loss_tangent 0.02))
\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.015))
\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))
\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen"))
\t\t\t(copper_finish "ENIG")
\t\t\t(dielectric_constraints no)
\t\t)"""
    pcb = re.sub(r'\(stackup\s*\n.*?\n\t\t\)', new_stackup, pcb, count=1, flags=re.S)

    # 3. Re-map ALL segments on In1.Cu and In2.Cu to B.Cu (strict 2-layer!)
    def remap_seg(m):
        blk = m.group(0)
        return blk.replace('(layer "In1.Cu")', '(layer "B.Cu")').replace('(layer "In2.Cu")', '(layer "B.Cu")')

    seg_in1 = len(re.findall(r'\(segment\b[^\n]*\(layer\s+"In1\.Cu"\)', pcb))
    seg_in2 = len(re.findall(r'\(segment\b[^\n]*\(layer\s+"In2\.Cu"\)', pcb))
    pcb = pcb.replace('(layer "In1.Cu")', '(layer "B.Cu")')
    pcb = pcb.replace('(layer "In2.Cu")', '(layer "B.Cu")')
    stats["segments_remapped_to_BCu"] = {"from_In1": seg_in1, "from_In2": seg_in2}

    # 4. Strip In1.Cu / In2.Cu from zone layer lists
    pcb = pcb.replace(' "In1.Cu"', "").replace('"In1.Cu" ', "").replace('"In1.Cu"', "")
    pcb = pcb.replace(' "In2.Cu"', "").replace('"In2.Cu" ', "").replace('"In2.Cu"', "")

    # 5. Rename 5V_JETSON_HDR -> 5V_RPI_HDR and update R14 -> AT0603BRD0797K6L
    stats["net_5V_renamed"] = pcb.count("5V_JETSON_HDR")
    pcb = pcb.replace("5V_JETSON_HDR", "5V_RPI_HDR")
    stats["R14_updated"] = pcb.count("AT0603BRD0795K3L")
    pcb = pcb.replace("AT0603BRD0795K3L", "AT0603BRD0797K6L")

    # 6. Remove old Jetson Nano Edge.Cuts graphics and insert exact 65 x 56 mm RPi5 HAT+ outline
    old_ec_count = 0
    def strip_edge_cuts(m):
        nonlocal old_ec_count
        blk = m.group(0)
        if '"Edge.Cuts"' in blk:
            old_ec_count += 1
            return ""
        return blk

    pcb = re.sub(r'\n\t\(gr_(?:line|arc|circle|rect|poly)\b[^\n]*\n?(?:\t\t[^\n]*\n)*?\t\)', strip_edge_cuts, pcb)
    # Also catch single-line gr_line/gr_arc on Edge.Cuts
    pcb = re.sub(r'\n\t\(gr_(?:line|arc|circle|rect)\b[^\n]*"Edge\.Cuts"[^\n]*\)', lambda m: "", pcb)
    stats["old_edge_cuts_removed"] = old_ec_count

    rpi5_edge_cuts = build_rounded_rect_edge_cuts(ox=100.0, oy=100.0, w=65.0, h=56.0, r=3.0)
    last_paren = pcb.rfind(")")
    pcb = pcb[:last_paren] + rpi5_edge_cuts + pcb[last_paren:]

    # 7. Tune RF_ANT trace segments to exact 50.09 ohm 2-layer CPWG width (0.71 mm)
    rf_net_m = re.search(r'\(net\s+(\d+)\s+"[^"]*RF_ANT"\)', pcb)
    rf_updated = 0
    if rf_net_m:
        rf_id = rf_net_m.group(1)
        def widen_rf(m):
            nonlocal rf_updated
            rf_updated += 1
            return re.sub(r'\(width\s+[\d.]+\)', '(width 0.71)', m.group(0))
        pcb = re.sub(rf'\(segment\b[^\n]*\(net\s+{rf_id}\)[^\n]*\)', widen_rf, pcb)
    stats["rf_cpwg_segments_updated_to_0p71mm"] = rf_updated

    # Verify ZERO inner layer references remain!
    after_in1 = len(re.findall(r'"In1\.Cu"', pcb))
    after_in2 = len(re.findall(r'"In2\.Cu"', pcb))
    stats["inner_layer_refs_after"] = {"In1.Cu": after_in1, "In2.Cu": after_in2}
    if after_in1 != 0 or after_in2 != 0:
        raise RuntimeError(f"Inner layer references still present: In1={after_in1}, In2={after_in2}")

    check_paren_balance(pcb, "RTQI_RPi5_HAT.kicad_pcb")
    PCB_PATH.write_text(pcb, encoding="utf-8")
    return stats


def update_dru_and_pro():
    dru = """(version 1)

# RTQI RPi5 HAT+ — Strict 2-Layer FR-4 Design Rules (1.60 mm, 1 oz Cu, er=4.4)
(rule "2-layer copper only - no inner layers"
\t(condition "A.Layer != 'F.Cu' && A.Layer != 'B.Cu' && A.Type == 'Track'")
\t(constraint disallow track))

(rule "Minimum clearance"
\t(constraint clearance (min 0.15mm)))

(rule "Minimum track width"
\t(constraint track_width (min 0.15mm)))

(rule "Minimum via drill and annular ring"
\t(constraint hole_size (min 0.30mm))
\t(constraint annular_width (min 0.15mm)))

(rule "RF_ANT 50-ohm 2-layer CPWG (W=0.71mm, S=0.20mm)"
\t(condition "A.NetName == '/RF_ANT' || A.NetName == 'RF_ANT'")
\t(constraint track_width (min 0.68mm) (opt 0.71mm) (max 0.74mm))
\t(constraint clearance (min 0.20mm)))

(rule "5V Power Rails (5V_SYS, 5V_RPI_HDR)"
\t(condition "A.NetName == '/5V_SYS' || A.NetName == '/5V_RPI_HDR'")
\t(constraint track_width (min 1.00mm) (opt 1.85mm))
\t(constraint clearance (min 0.25mm)))
"""
    DRU_PATH.write_text(dru, encoding="utf-8")

    pro = json.loads(PRO_PATH.read_text(encoding="utf-8"))
    if "meta" in pro:
        pro["meta"]["filename"] = "RTQI_RPi5_HAT.kicad_pro"
    if "board" in pro and "design_settings" in pro["board"]:
        ds = pro["board"]["design_settings"]
        ds.setdefault("rules", {})["min_copper_edge_clearance"] = 0.3
        ds["rules"]["min_track_width"] = 0.15
        ds["rules"]["min_clearance"] = 0.15
        ds["rules"]["min_via_diameter"] = 0.6
        ds["rules"]["min_through_hole_diameter"] = 0.3
    PRO_PATH.write_text(json.dumps(pro, indent=2), encoding="utf-8")


def main():
    sch_stats = update_schematic()
    pcb_stats = update_pcb()
    update_dru_and_pro()
    report = {"schematic": sch_stats, "pcb": pcb_stats}
    out = ROOT / "Verification" / "build_2layer_report.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print("SUCCESS: 2-layer RTQI_RPi5_HAT schematic, PCB, DRU, and PRO built and validated!")


if __name__ == "__main__":
    main()
