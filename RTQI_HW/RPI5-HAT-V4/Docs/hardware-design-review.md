# Hardware Design Review — RTQI RPi5 HAT V4 (`Rev V4.0`, Low-Cost Non-Isolated)

A streamlined, cost-optimized **2-layer FR-4 (`65.0 × 56.0 mm`, `1 oz Cu`, Lead-Free HASL, single unified `GND` plane)** Raspberry Pi 5 carrier board built specifically for **minimum BOM cost** and **maximum PCB simplicity** — zero galvanic isolation, no 2nd buck regulator, no magnetometer, and **56% fewer footprints (`76` vs `174` in V3)**.

## 1. Architecture Summary (V4 vs V3)

| Subsystem | V3 (`RPI5-HAT-V3`) | **V4 (`RPI5-HAT-V4`)** | Benefit |
| --- | --- | --- | --- |
| **PCB Size & Stackup** | `85 × 64 mm`, 2 oz Cu, ENIG | **`65 × 56 mm`, 1 oz Cu, LF-HASL** *(ENIG opt.)* | `-33%` area, no right overhang wing, ~80% cheaper bare PCB |
| **Ground & Isolation** | `ISO7742` + `ISO7763` + `2.5 mm` moat + `JP2` | **Single unified `GND` plane**, `10× 100 Ω` series R | Saves `₹538`, eliminates split grounds & moat routing |
| **11–24 V Terminal** | Phoenix `1729128` + `1729131` (`₹214`) | **Kangnex `WJ500V-5.08-2P` (`₹11`)** | Saves `₹203` (15 A / 300 V rated) |
| **Reverse Polarity** | `LM74700` + `SQJA60EP` (`₹356`) | **`AOD409` (`-60 V` P-MOS) + `BZX84-C12` (`₹33`)** | Saves `₹323`; `266 mW` @ 11 V/5 A, `73 mW` @ 12 V/3 A |
| **TVS Surge Clamp** | `5.0SMDJ28CA` (`Vc = 45.4 V`) | **`SMCJ26CA` (`Vrwm = 26 V`, `Vc = 42.1 V`)** | Coordinated safely below `AP64501` 45 V (400 ms) rating |
| **5.10 V / 5 A Buck** | `LM76005RNPR` + Bourns `SRP7050` (`₹688`) | **`AP64501SP-13` SO-8EP + `FXL0630-4R7-M` (`₹148`)** | Saves `₹540`, much easier SO-8EP package vs WQFN-30! |
| **3.30 V Sensor Rail** | `LM76003` + `L3` 3.5 A Buck + `SMBJ3.3A` (`₹529`) | **`AP2112K-3.3` 600 mA LDO (`₹10`)** | Saves `₹519`, zero inductor/switching noise, `4×` headroom |
| **Power Selection** | `JP1` (2×3) + `JP2` (2×2) + `D_OR1/D_OR2` | **`JP1` (2×2 parallel) ONLY** | 1 jumper controls USB-C vs Battery cleanly |
| **GNSS + 1PPS** | `NEO-F10N-01B` + `TPS22917` + `JP_G` | **`NEO-F10N-01B` direct 3.3 V + `Q_PPS` LED buf** | Keeps L1/L5 accuracy; drops unused load switch |
| **IMU / MAG** | `ISM330DHCX` + `IIS2MDC` + `TPS22917` + `JP_I` | **`ISM330DHCXTR` direct SPI0 ONLY** | Drops unused mag (`enable_magnetometer=False` default) |
| **Test Points / Taps** | 60 SMD TPs + 3 DuPont headers | **14 essential labeled `1.5 mm` SMD pads** | Zero extra headers, clean uncluttered silkscreen |

## 2. Key Engineering Verification Fixes in V4
1. **Standard `1 oz Cu` 50 Ω CPWG Re-Synthesized:** Exact elliptic-integral synthesis for `H = 1.53 mm, t = 0.035 mm, εr = 4.4` sets **`W = 0.95 mm, S = 0.25 mm` → `50.24 Ω` (`VSWR = 1.005:1`)** — eliminating any need for expensive `2 oz Cu`!
2. **Fixed Legacy FPC Slot Collision (`H4`):** Legacy `RPI-HAT` / `V3` placed the FPC slot at `x = 45..62, y = 49..52`, coming within `0.5 mm` of `H4` `(61.5, 52.5, 2.75 mm drill)`. V4 moves it to **`x = 41.0..57.0, y = 49.0..52.0` (`4.5 mm` clear of `H4`!)**.
3. **Coordinated `AP64501` Surge & UVLO:** Chose **`SMCJ26CA`** (`Vrwm = 26 V > 25.2 V` 6S LiPo, `Vc = 42.1 V < 45 V` 400 ms abs max of `AP64501` and `< 60 V` of `AOD409`), and sized `EN` divider (`100 kΩ / 13.0 kΩ`) so startup is **`10.26 V` typ / `10.87 V` max (< `11.0 V` guaranteed!)**.
4. **Why `AP64501SP-13` (Sync) beats `TPS54560DDAR` (Non-Sync):** Even though `TPS54560` is cheaper on LCSC (`~$0.69`), its external catch diode conducts `79%` of the period at `24 V → 5.1 V / 5 A`, burning **`~2.17 W`** on the PCB! `AP64501`'s integrated `20 mΩ` low-side MOSFET burns only **`0.39 W`**, achieves **`92.9%` eff (`Tj = 82.7 °C` @ 24 V/5 A)**, and saves an entire SMC catch diode!
5. **Textbook P-MOSFET Reverse-Polarity (`AOD409` + `BZX84-C12`):** Drain faces `VIN_FUSED` (body diode anode → cathode toward Source = `VIN_PROT`), Gate pulled to `GND` via `100 kΩ`, and `12 V` Zener clamps `Vgs = -12 V` safely inside `±20 V` at `24 V` input.
6. **100% Routed 2-Layer Layout (`0` Unrouted, `0` Violations):** All `44/44` non-NC nets (`513` unique segments, `139` vias, `43/43` `F.Cu` SMD `GND` pads stitched) pass continuous clearance checks (`min ss=0.190 mm, sp=0.175 mm, vp=0.232 mm, vs=0.150 mm, vv=0.200 mm, HV-LV=1.275 mm, edge≥0.900 mm`). Main 5 A trunks are routed **`1.85–2.50 mm`** on `1 oz Cu` (`3V3` is a pure `F.Cu` `0`-via bus); see [kicad-verification-report.md](kicad-verification-report.md).

## 3. Fabrication Finish Note (`LF-HASL` vs `ENIG`)
- **Baseline:** `1 oz Cu` + **Lead-Free HASL** yields the lowest bare PCB price (`~₹550` for 5 boards at JLCPCB!).
- **Recommended for Automated PCBA Reflow:** `ISM330DHCXTR` uses a fine-pitch **LGA-14L (`0.5 mm` pitch)** footprint. If ordering factory SMT assembly (or if you want flatter solder pads), consider the **+ENIG upgrade (`+₹1,500–₹2,400 / batch`)** captured in [RTQI_RPi5_V4_Cost_Estimate.xlsx](../Outputs/BOM/RTQI_RPi5_V4_Cost_Estimate.xlsx).

## 4. Visual Evidence (2K+ Studio PBR & 220 DPI Diagrams)
![3D Isometric](../Previews/RTQI_RPi5_V4_3D_Isometric.png)
![3D Top](../Previews/RTQI_RPi5_V4_3D_Top.png)
![3D Close-Up Macro](../Previews/RTQI_RPi5_V4_3D_CloseUp.png)
![3D Bottom](../Previews/RTQI_RPi5_V4_3D_Bottom.png)
![Side Clearance](../Previews/RTQI_RPi5_V4_3D_Side_Clearance.png)
![2D Layout Map](../Previews/RTQI_RPi5_V4_2D_Layout_Map.png)
![System Block Diagram](../Previews/RTQI_RPi5_V4_System_Block_Diagram.png)
![Simulation Plots](../Previews/RTQI_RPi5_V4_Simulation_Plots.png)

*Interactive viewer:* [RTQI_RPi5_V4_3D_Viewer.html](../3D/RTQI_RPi5_V4_3D_Viewer.html) · *3D CAD exports:* [GLB](../3D/Assembly/RTQI_RPi5_V4.glb) · [OBJ](../3D/Assembly/RTQI_RPi5_V4.obj) · [Bare STL](../3D/Assembly/RTQI_RPi5_V4_Bare.stl) *(real punched FPC slot walls + all 513 routed segments + 139 vias).*
