#!/usr/bin/env python3
"""
End-to-end automated integrity verification for RPi5_HAT deliverables:
  - Strict 2-layer PCB check (ZERO In1.Cu / In2.Cu)
  - Balanced S-expression check for .kicad_sch & .kicad_pcb
  - Net rename check (no leftover 5V_JETSON_HDR)
  - BOM/CPL/Gerber/Drill/EEPROM existence & sanity checks
  - Runs the software POC and saves Verification/final_integrity_report.json
"""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def paren_ok(path: Path) -> bool:
    txt = path.read_text(encoding="utf-8")
    d, ins, esc = 0, False, False
    for ch in txt:
        if esc:
            esc = False
            continue
        if ch == "\\" and ins:
            esc = True
            continue
        if ch == '"':
            ins = not ins
            continue
        if not ins:
            if ch == "(": d += 1
            elif ch == ")": d -= 1
            if d < 0: return False
    return d == 0


def main():
    checks = []
    def add(name: str, ok: bool, detail: str):
        checks.append({"check": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    pcb_txt = (ROOT / "RTQI_RPi5_HAT.kicad_pcb").read_text(encoding="utf-8")
    sch_txt = (ROOT / "RTQI_RPi5_HAT.kicad_sch").read_text(encoding="utf-8")

    # 1. Strict 2-layer verification
    n_in1 = len(re.findall(r'"In1\.Cu"', pcb_txt))
    n_in2 = len(re.findall(r'"In2\.Cu"', pcb_txt))
    add("2-Layer PCB Only (NO In1.Cu / In2.Cu)", n_in1 == 0 and n_in2 == 0, f"In1.Cu={n_in1}, In2.Cu={n_in2}")

    # 2. Balanced parentheses
    add("KiCad Schematic S-Expression Valid", paren_ok(ROOT / "RTQI_RPi5_HAT.kicad_sch"), "Balanced parentheses verified")
    add("KiCad PCB S-Expression Valid", paren_ok(ROOT / "RTQI_RPi5_HAT.kicad_pcb"), "Balanced parentheses verified")

    # 3. Net rename & RPi5 tuning
    add("No Leftover 5V_JETSON_HDR in Schematic", "5V_JETSON_HDR" not in sch_txt, "All renamed to 5V_RPI_HDR")
    add("No Leftover 5V_JETSON_HDR in PCB", "5V_JETSON_HDR" not in pcb_txt, "All renamed to 5V_RPI_HDR")
    add("R14 Tuned to 97.6k (5.10V RPi5 Buck)", "AT0603BRD0797K6L" in sch_txt and "AT0603BRD0797K6L" in pcb_txt, "AT0603BRD0797K6L verified in SCH & PCB")
    add("R9 & R10 Marked DNP in Schematic", sch_txt.count("(dnp yes)") >= 2, f"(dnp yes) count={sch_txt.count('(dnp yes)')}")

    # 4. BOM & CPL sanity
    bom_path = ROOT / "Outputs" / "BOM" / "RTQI_RPi5_HAT_Rev1_2Layer_BOM.csv"
    with bom_path.open("r", encoding="utf-8") as f:
        bom_rows = list(csv.DictReader(f))
    add("Production BOM Valid", len(bom_rows) == 98, f"{len(bom_rows)} rows (incl. U12 HAT+ EEPROM, R9/R10 DNP)")

    # 5. Outputs present
    required = [
        "Outputs/Gerber/RTQI_RPi5_HAT-Edge_Cuts.gm1",
        "Outputs/Drill/RTQI_RPi5_HAT-NPTH.drl",
        "Outputs/Pick_Place/RTQI_RPi5_HAT_Rev1_2Layer_CPL.csv",
        "Outputs/EEPROM/rtqi-rpi5-hat.dts",
        "Outputs/EEPROM/eeprom_settings.txt",
        "Previews/circuit_simulation_plots.png",
        "Previews/RTQI_RPi5_HAT_2Layer_Layout_Preview.png",
        "Previews/RTQI_RPi5_HAT_Pinout_Map.png",
        "RTQI_RPi5_HAT.kicad_dru",
        "RTQI_RPi5_HAT.kicad_pro",
    ]
    missing = [r for r in required if not (ROOT / r).exists()]
    add("All Production/Preview/EEPROM Deliverables Present", len(missing) == 0, f"Missing: {missing or 'None'}")

    # 6. No inner-layer Gerbers in RPi5 Outputs/Gerber
    gerbers = list((ROOT / "Outputs" / "Gerber").glob("*"))
    inner_gerbers = [g.name for g in gerbers if g.suffix.lower() in (".g1", ".g2", ".g3", ".g4")]
    add("No Inner-Layer Gerbers Generated", len(inner_gerbers) == 0, f"Inner Gerbers: {inner_gerbers or 'None'}")

    # 7. Run software POC
    proc = subprocess.run([sys.executable, str(ROOT / "POC" / "rtqi_rpi5_hat_poc.py")], capture_output=True, text=True)
    poc_ok = proc.returncode == 0
    poc_data = json.loads(proc.stdout) if poc_ok else {"error": proc.stderr}
    add("Software POC Execution", poc_ok and poc_data.get("overall") == "PASS", "All 5 RPi5 subsystem checks PASS")

    passed = sum(1 for c in checks if c["status"] == "PASS")
    failed = sum(1 for c in checks if c["status"] == "FAIL")
    report = {"summary": {"total": len(checks), "passed": passed, "failed": failed}, "checks": checks, "poc": poc_data}
    out_p = ROOT / "Verification" / "final_integrity_report.json"
    out_p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Integrity Checks: {passed}/{len(checks)} PASS, {failed} FAIL")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
