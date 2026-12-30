# KiCad Verification Report & Fabrication Handoff — RTQI RPi5 HAT V4

**Machine Verification Score:** **`21 PASS · 0 WARN · 0 FAIL`** (`21` total checks, reproducible build verified `2026-12-28`)  
**Routing Source:** [autoroute_v4.py](../Scripts/autoroute_v4.py) → [routed_v4.json](../Scripts/routed_v4.json) (`513` unique deduplicated segments: `F.Cu` + `B.Cu`, `139` vias: `19× 0.8/0.4 mm` power + `120× 0.6/0.3 mm` signal/GND/CPWG fence; zero manual post-edits)  
**Source JSON:** [verification_results.json](../Verification/verification_results.json)  
**Plots & Layout:** [Simulation Plots](../Previews/RTQI_RPi5_V4_Simulation_Plots.png) · [2D Layout Map](../Previews/RTQI_RPi5_V4_2D_Layout_Map.png) · [3D Top](../Previews/RTQI_RPi5_V4_3D_Top.png) · [3D Close-Up](../Previews/RTQI_RPi5_V4_3D_CloseUp.png)

## 1. Automated Verification Summary

| ID | Check | Result | Measured Value |
| --- | --- | :---: | --- |
| `PWR-01` | Input Fuse `F1` Sizing (11 V Full Load) | PASS | `I_in@11V = 2.58 A` vs `6.3 A` derated `4.72 A` (@55°C) |
| `PWR-02` | P-MOSFET Reverse-Polarity (`AOD409` + `BZX84-C12`) | PASS | `266 mW` @11 V/5 A (`73 mW` @12 V/3 A), `Vgs = -12 V` clamp, blocks `-60 V` |
| `SAFE-01` | TVS Coordination (`SMCJ26CA`) | PASS | `V_RWM = 26.0 V > 25.2 V`, `V_c = 42.1 V < 45 V` (400 ms `AP64501`) & `< 60 V` |
| `BUCK5-01` | `AP64501` 5.10 V Setpoint & 11 V UVLO | PASS | `5.106 V` (`5.047–5.166 V`), `EN_start = 10.26 V` (max `10.87 V < 11 V`) |
| `BUCK5-02` | `AP64501` Ripple & Inductor Margin (24 V) | PASS | `dI_L = 1.50 A`, `V_ripple = 16.0 mVpp`, `I_pk@5A = 5.75 A` (`Isat = 9.0 A`) |
| `THERM-01` | `AP64501` Thermal (24 V→5.1 V @ 5 A, `Ta=40°C`) | PASS | `eff = 92.9%`, `P_IC = 1.12 W`, `Tj = 82.7°C` (`12V/3A: 95.3%, 56.2°C`) |
| `LDO3-01` | `AP2112K-3.3` Load, Dropout & Thermal | PASS | `typ = 90.5 mA` (`163 mW`, `Tj = 69.4°C`), `pk = 150 mA` (`Tj = 88.8°C`), `4×` headroom |
| `MODE-01` | `JP1` Single-Jumper Mode & RPi5 Safety | PASS | `OPEN` = USB-C powers HAT; `CLOSED` = Battery→RPi5+HAT; `F2` 5 A + `D2` protect `J6` |
| `RF-01` | `1 oz Cu` 50 Ω CPWG (`W=0.95, S=0.25 mm`) | PASS | **`50.24 Ω` (`VSWR = 1.005:1`)** — zero need for `2 oz Cu`! |
| `PCB-01` | IPC-2221 5 A Trace Width (`1 oz Cu`) | PASS | `1 oz min = 1.82 mm`; all 6 main 5 A trunks routed **`1.85–2.50 mm`** (measured from `routed_v4.json`) |
| `SIMP-01` | Simplicity & Footprint Reduction vs V3 | PASS | **`76` total (`62` pop + `14` TPs)** vs V3 `174` (**`-56%`**!) |
| `KICAD-01` | S-Expression Balanced Syntax | PASS | `SCH` (`255,617` chars) & `PCB` (`186,958` chars), `final_depth = 0`, valid KiCad 10 |
| `KICAD-02` | Strict 2-Layer Rule | PASS | Zero `In1.Cu` / `In2.Cu` |
| `PCB-02` | Unique RefDes & Bounds (`65 × 56 mm`) | PASS | `0` duplicates, `0` out-of-bounds (`76` footprints) |
| `PCB-03` | Component Body Overlaps | PASS | **`0` overlaps** (all layers & THT) |
| `MECH-01` | FPC Slot & 4× M2.5 *(incl. Slot-vs-Hole!)* | PASS | **`0` hits** (`FPC` shifted to `x = 41..57`, `4.5 mm` clear of `H4`!) |
| `TEST-01` | Essential Labeled Test Pads | PASS | **`14` SMD `1.5 mm` pads** |
| `KICAD-03` | SCH ↔ PCB Ref Parity | PASS | `0` missing in SCH, `0` missing in PCB |
| `KICAD-04` | Unique UUID Check | PASS | `0` duplicate UUIDs (`SCH=540, PCB=990`) |
| `PCB-04` | Full Continuous Clearance & Crossing Audit | PASS | **`0` violations** (`513` segs, `139` vias synced; min `ss=0.190`, `sp=0.175`, `vp=0.232`, `vs=0.150`, `vv=0.200`, `HV-LV=1.275 mm`; edge `seg≥0.900`, `via≥2.700 mm`) |
| `PCB-05` | 100% Net Connectivity (All 44 Nets + GND) | PASS | **`44/44` nets connected, `0` unrouted**, **`43/43` `F.Cu` SMD `GND` pads stitched** (`47` GND vias) |

## 2. Routed Power Trunk Widths (`1 oz Cu`, IPC-2221 5 A min = `1.82 mm` @ ΔT = 20°C)

| Net | Main 5 A Trunk Width | Local Tap / Neck-In Width | Vias | Notes |
| --- | :---: | :---: | :---: | --- |
| `VIN_RAW` | **`2.50 mm`** | `0.60 mm` (`TP1` tap) | 0 | `J1.1 → F1.1` on `F.Cu` |
| `VIN_FUSED` | **`2.50 / 2.20 mm`** | `0.60 mm` (`TP2` tap) | 6 | `F1.2 → D1.1 → Q1.2` + `DPAK` thermal vias |
| `VIN_PROT` | **`2.00 / 1.85 mm`** | `0.65 mm` (`U2.2` pad neck), `0.45 mm` (`R_ENT`/`D_Z`/`R_LVIN`/`TP3`) | 7 | `Q1.3 → C_BULK.1 → C_IN1/2 → U2.2` |
| `SW_5V` | **`1.00 mm`** | `0.60 mm` (`C_BST`/`TP4` tap), `0.55 mm` (`U2.8` exit) | 2 | Compact `B.Cu` loop `U2.8 → L2.1` |
| `5V1_BUCK` | **`2.50 / 1.85 mm`** | `0.45 mm` (`R_FBT`/`D_5V`/`R_L5PG`/`TP5` taps) | 6 | `L2.2 → C_O1..3` & `L2.2 → JP1.3/4` |
| `5V_RPI_RAW` | **`2.40 mm`** | `1.00 mm` | 0 | `J6.2/4 → F2.1` |
| `5V_RPI_HDR` | **`2.40 / 2.20 / 1.85 mm`** | `1.00 mm` (to `U3` 150 mA LDO), `0.45 mm` (local/TP6) | 6 | `F2.2 → D2.1 → JP1.1/2` |
| `3V3` | **`0.60 / 0.55 / 0.45 mm`** | `0.30 mm` (`U5` pad neck) | **0** | Pure `F.Cu` sensor bus (`U3 → U4 → U5`) |
| `RF_ANT` | **`0.95 mm`** (`50.24 Ω` CPWG) | `0.25 mm` (`D_RF`/`L1` taps) | 0 | `J_RF.1 → U4.11` w/ 8× `GND` fence vias |

> [!NOTE]
> `RTQI_RPi5_V4.kicad_dru` enforces `track_width >= 1.85 mm` for `hasNetclass('Power_HighCurrent')`. Main 5 A trunks comply (`1.85–2.50 mm`); when running live KiCad DRC, expect informational width flags **only** on the narrow low-current sense/LED/TVS/TP taps (`0.45–1.00 mm`) and the `0.65 mm` SO-8EP pad neck-in at `U2.2`.

## 3. Pre-Fab Interactive KiCad 9/10 Handoff Checklist
1. Reload [RTQI_RPi5_V4.kicad_pcb](../RTQI_RPi5_V4.kicad_pcb) in **KiCad 9/10** (note: `RTQI_RPi5_V4.kicad_sch` and `RTQI_RPi5_V4.kicad_pro` were preserved untouched during `--pcb-only` routing update).
2. Press **`B`** to refill the **single unified `B.Cu` `GND` zone** and `F.Cu` RF CPWG flank, and run live KiCad **DRC** (`kicad-cli` is not installed on this workstation — all `44` nets, `513` segments, and `139` vias are already verified programmatically with `0` clearance/connectivity violations).
3. Export full production Gerbers (`F.Cu`, `B.Cu`, `F/B.Mask`, `F/B.SilkS`, `F.Paste`, `Edge.Cuts`, PTH + NPTH drills) and specify **`2-Layer, 1.60 mm FR-4 Tg150+, 1 oz Cu, Lead-Free HASL`** *(or **ENIG** if ordering automated SMT PCBA reflow for the 0.5 mm-pitch `ISM330DHCXTR` LGA-14!)*.
