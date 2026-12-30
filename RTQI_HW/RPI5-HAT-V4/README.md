# RTQI RPi5 HAT V4 — Ultra-Simple, Cost-Optimized, Non-Isolated (2-Layer KiCad)

Simplest and lowest-cost **2-layer Raspberry Pi 5 HAT (`65.0 × 56.0 mm`, `1 oz Cu`, Lead-Free HASL, unified `GND` plane)** — removes all galvanic isolation, removes the 2nd buck regulator, removes the magnetometer, and shrinks component count by **56%** vs V3 (**`76` footprints: `62` populated + `14` essential test pads**, down from `174` in V3!), while keeping **11–24 V → 5.10 V / 5 A synchronous buck**, **P-MOSFET reverse-polarity + TVS/fuse safety**, **`NEO-F10N-01B` dual-band L1/L5 GNSS + 1PPS**, and **`ISM330DHCXTR` 6-axis IMU**.

> **Note:** `RPI5-HAT-V3/` (isolated, dual-buck, 85×64 mm) and `RPI-HAT/` (legacy Rev2) remain completely untouched.

- **Raw 1× BOM (LCSC):** **`₹2,760`** (**`−₹2,689 / −49.3%`** vs V3 `₹5,449`, **`−₹4,066 / −59.6%`** vs Rev2 `₹6,826`!)
  - *Note:* **`NEO-F10N-01B` (`₹1,291`) + `ISM330DHCXTR` (`₹799`) = `₹2,090` (`75.7%` of the entire BOM!)** — every other part on the board combined is only **`₹670`**!
- **1× All-In Landed Budget (HASL Baseline):** **`₹16,177`** (JLCPCB+LCSC, **`−₹11,928`** vs V3!) · **`₹18,003`** (LionCircuits India, **`−₹14,834`** vs V3!) · **`₹31,424`** (PCBWay+DigiKey)
- **Routing Status:** **100% routed (`44/44` non-NC nets, `513` segments, `139` vias, `0` unrouted, `43/43` `F.Cu` SMD `GND` pads stitched)** — reproducible directly via [autoroute_v4.py](Scripts/autoroute_v4.py) → [routed_v4.json](Scripts/routed_v4.json)
- **Machine Verification:** **`21 PASS · 0 WARN · 0 FAIL`** ([verification_results.json](Verification/verification_results.json))

## Quick Visual Gallery
- **Studio PBR 3D Renders (4K PCB Textures · 4096 px PCF Shadows · 2K+ PNGs):** [Isometric (2560×1706)](Previews/RTQI_RPi5_V4_3D_Isometric.png) · [Top (2560×1920)](Previews/RTQI_RPi5_V4_3D_Top.png) · [Bottom (2560×1920)](Previews/RTQI_RPi5_V4_3D_Bottom.png) · [Close-Up Macro (2560×1600)](Previews/RTQI_RPi5_V4_3D_CloseUp.png) · [Side Stack Clearance (2560×1440)](Previews/RTQI_RPi5_V4_3D_Side_Clearance.png)
- **Engineering Views (220 DPI):** [2D Layout Map](Previews/RTQI_RPi5_V4_2D_Layout_Map.png) · [System Block Diagram](Previews/RTQI_RPi5_V4_System_Block_Diagram.png) · [Pinout & 14-TP Card](Previews/RTQI_RPi5_V4_Pinout_And_TestPoints.png) · [Simulation Plots](Previews/RTQI_RPi5_V4_Simulation_Plots.png) · [Cost Charts](Previews/RTQI_RPi5_V4_Cost_Charts.png)
- **Interactive 3D Viewer (Zero Dependencies):** [RTQI_RPi5_V4_3D_Viewer.html](3D/RTQI_RPi5_V4_3D_Viewer.html) *(includes Isometric, Top, Bottom, Side Stack, Close-Up, Power, & GNSS presets)*

## Power-Source Modes (`JP1` Only — 2×2 Parallel 6 A Header)

| Mode | `JP1` (2×2) | Battery (`J1`, 11–24 V) | RPi5 USB-C PD | Notes |
| --- | --- | --- | --- | --- |
| **Mode A — RPi5 USB-C Powers Everything *(Bring-Up)*** | **OPEN** | OFF *(or test `TP5` standalone!)* | **ON** (5.1 V / 5 A PD) | `5V_RPI_HDR` → `AP2112K-3.3` → GNSS + IMU |
| **Mode B — Battery Powers RPi5 + HAT *(Field)*** | **CLOSED** (both shunts) | **ON** (11–24 V DC) | **DISCONNECTED!** | `AP64501` 5.10 V/5 A → `JP1` → RPi5 + `AP2112K-3.3` |

## Repository Structure
- **KiCad 10 Design Files:** [RTQI_RPi5_V4.kicad_pro](RTQI_RPi5_V4.kicad_pro) · [RTQI_RPi5_V4.kicad_sch](RTQI_RPi5_V4.kicad_sch) · [RTQI_RPi5_V4.kicad_pcb](RTQI_RPi5_V4.kicad_pcb) · [RTQI_RPi5_V4.kicad_dru](RTQI_RPi5_V4.kicad_dru) · `fp-lib-table` · `sym-lib-table`
- **BOM, CPL & INR Budget (`Outputs/BOM/`):** [BOM CSV](Outputs/BOM/RTQI_RPi5_V4_BOM.csv) · [CPL CSV](Outputs/BOM/RTQI_RPi5_V4_CPL.csv) · [Cost Estimate Excel (7 Sheets)](Outputs/BOM/RTQI_RPi5_V4_Cost_Estimate.xlsx)
- **Fab & RPi5 Config (`Outputs/`):** [Edge.Cuts Gerber](Outputs/Gerber/RTQI_RPi5_V4-Edge_Cuts.gm1) · [BoardInfo](Outputs/Gerber/RTQI_RPi5_V4_BoardInfo.txt) · [NPTH Drill](Outputs/Drill/RTQI_RPi5_V4-NPTH.drl) · [config.txt snippet](Outputs/Config/config_txt_snippet.txt) · [Device Tree Overlay](Outputs/Config/rtqi-rpi5-v4.dts)
- **3D Models (`3D/Assembly/`, real machined FPC slot + 513 routed traces + 139 vias):** [GLB](3D/Assembly/RTQI_RPi5_V4.glb) · [OBJ](3D/Assembly/RTQI_RPi5_V4.obj) · [MTL](3D/Assembly/RTQI_RPi5_V4.mtl) · [Bare STL](3D/Assembly/RTQI_RPi5_V4_Bare.stl)
- **Documentation (`Docs/`):** [Hardware Design Review](Docs/hardware-design-review.md) · [Bring-Up & 14 Test Pads](Docs/bringup-and-test-guide.md) · [BOM & Budget Report](Docs/bom-and-budget-report.md) · [KiCad Verification Report](Docs/kicad-verification-report.md)
- **Generator Scripts (`Scripts/`):** [design_spec.py](Scripts/design_spec.py) · [autoroute_v4.py](Scripts/autoroute_v4.py) · [routed_v4.json](Scripts/routed_v4.json) · [generate_kicad_design.py](Scripts/generate_kicad_design.py) · [verify_circuits_and_pcb.py](Scripts/verify_circuits_and_pcb.py) · [build_cost_workbook.py](Scripts/build_cost_workbook.py) · [render_2d_and_diagrams.py](Scripts/render_2d_and_diagrams.py) · [render_3d_models_and_views.py](Scripts/render_3d_models_and_views.py)
