# RTQI RPi5 HAT+ (2-Layer PCB — `Rev2_RPi5_2Layer`)

Complete **2-layer Raspberry Pi 5 HAT+** conversion of the legacy RTQI Jetson Nano B01 HAT (`Rev2_Prod`). It integrates a **u-blox NEO-F10N dual-band L1/L5 GNSS** (UART0 + 1PPS), **ISM330DHCX 6-axis IMU** (SPI0), **IIS2MDC 3-axis magnetometer** (IMU sensor hub I²C), **DS3231 battery-backed RTC** (I²C1), **dual-input ideal-diode power** (15 V USB-C PD + 3S XT30), a **5.10 V / 5 A synchronous buck**, and a **Raspberry Pi 5 HAT+ ID EEPROM (`U12 CAT24C32`)**.

> **PCB Layer Requirement:** This design is strictly **2-layer FR-4 (`F.Cu` + `B.Cu` ONLY — ZERO inner layers `In1.Cu` / `In2.Cu`)**.

> **Altium vs KiCad Note:** Original `Jetson_HAT/` Altium binary files are preserved untouched under [../JETSON-HAT/Reference_Jetson_HAT_Altium/](../JETSON-HAT/Reference_Jetson_HAT_Altium/). All editable, machine-verified **2-layer RPi5 HAT+ design files** are delivered in open KiCad S-expression format (`RTQI_RPi5_HAT.kicad_sch`, `RTQI_RPi5_HAT.kicad_pcb`, `RTQI_RPi5_HAT.kicad_pro`, `RTQI_RPi5_HAT.kicad_dru`).

## Key Changes from Jetson Nano B01 (4-Layer) → RPi5 HAT+ (2-Layer)

| Area | Jetson HAT (`Rev2_Prod`) | RPi5 HAT+ (`Rev2_RPi5_2Layer`) |
| --- | --- | --- |
| **Copper Layers** | 4 layers (`F.Cu`, `In1.Cu`, `In2.Cu`, `B.Cu`) | **2 layers ONLY (`F.Cu`, `B.Cu`)** |
| **Footprints** | 103 total | **109 total** (103 original + 6 EEPROM: `U12`, `C36`, `R29`, `R30`, `R31`, `J7`) |
| **Board Outline** | 100 × 79 mm w/ notch | **65.0 × 56.0 mm**, R3.0 corners + **17 × 3 mm CSI/DSI/PCIe FPC slot** |
| **Mounting Holes** | 4× 2.743 mm @ 86 × 58 mm | **4× M2.5 (2.75 mm) @ 58.0 × 49.0 mm** (standard RPi HAT+) |
| **5 V Buck Setpoint** | 5.00 V (`R14 = 95.3 kΩ`) | **5.10 V (`R14 = 97.6 kΩ 0.1%`, `AT0603BRD0797K6L`)** |
| **I²C1 Pull-Ups** | `R9/R10 = 4.7 kΩ` populated | **`R9/R10 = DNP`** (RPi5 already has onboard 1.8 kΩ on GPIO2/3) |
| **HAT+ ID EEPROM** | Pins 27/28 NC | **Added `U12 CAT24C32` (`0x50`) + `R29/R30 = 3.9 kΩ` + `R31` WP + `J7 WP`** |
| **50 Ω RF Feed** | 13 mil microstrip over 8 mil core | **2-layer CPWG (`W = 0.71 mm, S = 0.20 mm` → `50.09 Ω`)** |
| **Host Power Net** | `5V_JETSON_HDR` | **`5V_RPI_HDR`** (keep `J5` **OPEN** for external RPi5 USB-C PD!) |

## Directory Structure

- **Design Files:** [RTQI_RPi5_HAT.kicad_sch](RTQI_RPi5_HAT.kicad_sch), [RTQI_RPi5_HAT.kicad_pcb](RTQI_RPi5_HAT.kicad_pcb), [RTQI_RPi5_HAT.kicad_pro](RTQI_RPi5_HAT.kicad_pro), [RTQI_RPi5_HAT.kicad_dru](RTQI_RPi5_HAT.kicad_dru)
- **Production Outputs (`Outputs/`):**
  - [BOM CSV](Outputs/BOM/RTQI_RPi5_HAT_Rev1_2Layer_BOM.csv) *(filename retained from Rev1 generator)*
  - [Pick & Place CPL](Outputs/Pick_Place/RTQI_RPi5_HAT_Rev1_2Layer_CPL.csv)
  - [Edge.Cuts Gerber](Outputs/Gerber/RTQI_RPi5_HAT-Edge_Cuts.gm1) & [NPTH Drill](Outputs/Drill/RTQI_RPi5_HAT-NPTH.drl)
  - [Device Tree Overlay](Outputs/EEPROM/rtqi-rpi5-hat.dts) & [EEPROM Settings](Outputs/EEPROM/eeprom_settings.txt)
- **Test Results & Verification (`Verification/`):**
  - [Circuit Verification Suite](Verification/circuit_analysis_and_sim.py) → [circuit_test_results.json](Verification/circuit_test_results.json) (**`23 PASS`, `2 WARN`, `0 FAIL`** across 25 tests — `PWR-05` recommends 45W+ PD charger over 27W PSU; `PWR-06` notes cold-plug inrush bench check)
  - [Integrity Checker](Verification/run_poc_and_integrity_checks.py) → [final_integrity_report.json](Verification/final_integrity_report.json) (**`10/10 PASS`**, `109` footprints, `8` routed critical segments, `6` stitching vias, `5/5` simulated POC subsystem checks PASS)
  - [Upgrade Report](Verification/upgrade_v2_report.json) (`Rev2_RPi5_2Layer`), [Build Report](Verification/build_2layer_report.json), [Realistic 3D Renderer](Verification/render_realistic_3d.py)
- **POC Software:** [rtqi_rpi5_hat_poc.py](POC/rtqi_rpi5_hat_poc.py)
- **Visual Previews & Interactive 3D Models:**
  - [Interactive WebGL2 PBR 3D Viewer](3D/RTQI_RPi5_HAT_3D_Viewer.html) & [Zoned 3D Viewer](Zoned_Layout/RTQI_RPi5_HAT_Zoned_3D_Viewer.html)
  - [3D Assembly Models](3D/Assembly/) (`.glb`, `.obj`, `.mtl`, bare `.stl`) & [3D Renders](Previews/RTQI_RPi5_HAT_3D_Isometric.png) ([Top](Previews/RTQI_RPi5_HAT_3D_Top.png), [Bottom](Previews/RTQI_RPi5_HAT_3D_Bottom.png), [Side Clearance](Previews/RTQI_RPi5_HAT_3D_Side_Clearance.png))
  - [Zoned Silkscreen Layout](Zoned_Layout/) (`RTQI_RPi5_HAT_Zoned.kicad_pcb`, 2D layout, 3D Top & Isometric renders)
  - [2-Layer Layout Preview](Previews/RTQI_RPi5_HAT_2Layer_Layout_Preview.png), [40-Pin Pinout Map](Previews/RTQI_RPi5_HAT_Pinout_Map.png), [Circuit Simulation Plots](Previews/circuit_simulation_plots.png)
- **Documentation (`Docs/`):**
  - [RPi5 Hardware Review](Docs/rpi5-hardware-review.md)
  - [RPi5 Bring-Up Guide](Docs/rpi5-bringup.md)
  - [Jetson-to-RPi5 Migration Matrix](Docs/jetson-to-rpi5-migration.md)
  - [Test Report & POC Evidence](Docs/test-report-and-poc.md)
