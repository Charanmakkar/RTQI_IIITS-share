# RTQI RPi5 HAT+ (Rev2) — Test Report, Audit & Proof of Concept (POC)

**Board:** `RTQI_RPi5_HAT_Rev2_2Layer`  
**Date:** 2026-12-25  
**Overall Result:** **PASS (With 2 Documented Hardware Advisories)**  
- **Circuit Verification Suite:** **23 PASS, 2 WARN, 0 FAIL** (`25` total tests)  
- **Strict Rev2 Design Integrity Audit:** **10/10 PASS, 0 FAIL**

## 1. Visual Engineering Evidence

### Circuit Simulation Plots
![Circuit Simulation Plots](../Previews/circuit_simulation_plots.png)

### TRUE 1:1 Rendered 2-Layer Layout (Directly from `RTQI_RPi5_HAT.kicad_pcb`)
![2-Layer Layout Preview](../Previews/RTQI_RPi5_HAT_2Layer_Layout_Preview.png)

### Verified 40-Pin RPi5 Pinout Map
![RPi5 Pinout Map](../Previews/RTQI_RPi5_HAT_Pinout_Map.png)

### Studio PBR 3D Renders (Generated Directly from `RTQI_RPi5_HAT.kicad_pcb`)
![3D Isometric Assembly](../Previews/RTQI_RPi5_HAT_3D_Isometric.png)
![3D Top View](../Previews/RTQI_RPi5_HAT_3D_Top.png)
![3D Bottom View](../Previews/RTQI_RPi5_HAT_3D_Bottom.png)
![3D Side Stack Clearance](../Previews/RTQI_RPi5_HAT_3D_Side_Clearance.png)

### Zoned Silkscreen Section Dividers (Separate Copy)
![Zoned 3D Isometric](../Zoned_Layout/RTQI_RPi5_HAT_Zoned_3D_Isometric.png)
![Zoned 2D Layout](../Zoned_Layout/RTQI_RPi5_HAT_Zoned_2D_Layout.png)

- Interactive WebGL2 PBR 3D viewers: [RTQI_RPi5_HAT_3D_Viewer.html](../3D/RTQI_RPi5_HAT_3D_Viewer.html) and [RTQI_RPi5_HAT_Zoned_3D_Viewer.html](../Zoned_Layout/RTQI_RPi5_HAT_Zoned_3D_Viewer.html).

## 2. High-Priority Defects Caught & Fixed in Rev2 Audit

| # | Defect Caught in Rev1 | Root Cause | Rev2 Fix Applied |
| --- | --- | --- | --- |
| **1** | **28 direct short-circuits on `B.Cu`** (incl. `15V V_BUS ↔ 3V3_GNSS`) | Naive collapse of `In1.Cu` + `In2.Cu` onto `B.Cu` | Stripped colliding 4-layer inner traces, rebuilt clean 2-layer layout with **`0` crossings on `F.Cu` AND `0` on `B.Cu`** (critical nets routed; remaining nets cleanly ratsnest for KiCad interactive routing) |
| **2** | **41 of 103 footprints outside `65 × 56 mm` board** | Shrunk `Edge.Cuts` without repositioning footprints | Repositioned **all 103 original + 6 new = 109 footprints** strictly inside `65.0 × 56.0 mm` (**`0` out-of-bounds!**) |
| **3** | **`RF_ANT` still `0.3302 mm` (`126.8 Ω` mismatch)** | Single-line regex missed KiCad 10 multi-line segments | Re-routed `RF_ANT` CPWG at exact **`0.71 mm` width (`S=0.20 mm` → `Z0=50.09 Ω`, `VSWR=1.002:1`)** with flanking GND stitching vias |
| **4** | **`U12`/`C36`/`R29`/`R30`/`R31`/`J7` missing from actual SCH & PCB** | Only appended text comment in Rev1 | Added **real KiCad 10 `lib_symbols`, placed schematic symbols, net labels, AND real PCB footprints** |
| **5** | **`R9`/`R10` `(dnp yes)` placed at wrong nesting level** | Inserted before `(property "Reference")` instead of flipping native `(dnp no)` | Flipped native **`(dnp no)` → `(dnp yes)`**, `(in_bom yes)` → `(in_bom no)` in SCH (`13` total DNP incl. 11 baseline) + `(attr smd dnp)` in PCB |
| **6** | **Gerber corners were chamfers, not `R=3.0 mm` arcs** | Used `D01*` straight lines | Upgraded `Edge_Cuts.gm1` to **4× true RS-274X `G03` circular arcs** |
| **7** | **CPL used stale mixed Jetson coordinates** | Patched old CSV instead of reading PCB | Regenerated CPL **1:1 directly from actual placed `RTQI_RPi5_HAT.kicad_pcb` coordinates** |
| **8** | **RPi5 `config.txt` / DTS / POC bugs** | `enable_uart=1` only enables debug UART on RPi5; raw `smbus2` hits `EBUSY` once `ds3231` binds; `R31=1k` drew `3.3 mA` | Updated to **`dtparam=uart0=on`**, **`usb_max_current_enable=1`**, **`R31=10 kΩ`** (HIGH=protected, `J7→GND` to flash), and **driver-safe `/dev/rtc*` POC check** |

## 3. Circuit Verification Test Summary (`circuit_test_results.json` — 25 Tests)

- **23 PASS:** `PIN-01`, `PWR-01`, `PWR-02`, `BUCK-01` (`5.097 V`), `BUCK-02`, `BUCK-03` (`9.8 mVpp`), `THERM-01` (`Tj=64.7°C@3A / 97.5°C@5A`), `PWR-03` (`105.3 mA / 300 mA`), `PWR-04`, `I2C-01` (`R9/R10 DNP`), `I2C-02`, `I2C-03`, `I2C-04` (`R31=10k`), `RF-01` (`50.09 Ω`), `RF-02`, `RF-03` (`VSWR 1.002:1 vs 2.54:1`), `RTC-01` (`1.56 yr`), `PCB-01`, `MECH-01`, `MECH-02` (`C14=7.7 mm`), `SAFE-01`, `SAFE-02` (`5.00 V @ 3A, 4.92 V @ 5A`).
- **2 Engineering Advisories (`WARN`):**
  1. **`PWR-05` — USB-C PD Source Sizing:** The official Raspberry Pi 5 **27 W PSU (`15 V / 1.8 A`)** yields **`4.74 A` max** through the buck — marginal at full 5 A peak + 1.6 A USB load. **Use a 45 W+ USB-C PD charger (`15 V / 3 A`)** at `J4` when powering the RPi5 through `J5`.
  2. **`PWR-06` — USB-C Hot-Plug Inrush:** `Q2` forward body diode charges `67.1 µF` (`C14–C17`) on cold-plug (`~8–15 A` damped peak w/ cable inductance). Validate cold-plug negotiation repeatability with the intended PD charger.

## 4. Remaining Steps Before Ordering Fabrication PCBs

1. Open `RPi5_HAT/RTQI_RPi5_HAT.kicad_pcb` in **KiCad 9/10**, run final interactive routing on the remaining unrouted ratsnest nets, refill `F.Cu`/`B.Cu` GND pours, and verify **0 DRC / 0 ERC errors**.
2. **Mechanical Check on `BT1` (`3034TR` 20 mm CR2032 holder):** Confirm full courtyard clearance against `J5` and `TP1–TP9` — or swap to a compact `CR1220` (`12 mm`, `Keystone 3000TR`) holder for extra breathing room on the `65 × 56 mm` PCB.
3. Export final 2-layer fab Gerbers (`F.Cu`, `B.Cu`, masks, silk, paste, PTH/NPTH drills) and follow [rpi5-bringup.md](rpi5-bringup.md) on first prototypes (recommend **2 oz Cu** if running RPi5 at sustained 5 A).
