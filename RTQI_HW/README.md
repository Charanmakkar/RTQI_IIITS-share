# RTQI_HW

The RTQI (Real-Time Quality Inspection) hardware repository contains **four segregated HAT revisions**, shared component libraries, INR cost estimates, and hardware documentation portal sources:

## Active Raspberry Pi 5 HAT Revisions (2-Layer KiCad)

| Folder | Revision | Size / Parts | Raw BOM (LCSC) | All-In Landed (JLCPCB+LCSC) | Verification |
| :--- | :--- | :--- | :---: | :---: | :---: |
| **[RPI5-HAT-V4/](RPI5-HAT-V4/README.md)** | **V4.0 (Ultra-Simple, Non-Isolated)** | `65 × 56 mm` • `76` items (`62` pop + `14` TPs) | **₹2,760** | **₹16,177** *(LionCircuits: ₹18,003)* | **`21/21 PASS`** • 100% routed (`44/44` nets) |
| **[RPI5-HAT-V3/](RPI5-HAT-V3/README.md)** | **V3.0 (5 kVrms Isolated, Dual-Buck)** | `85 × 64 mm` • `174` footprints (`60` TPs) | **₹5,449** | **₹28,105** *(LionCircuits: ₹32,837)* | **`23/23 PASS`** |
| **[RPI-HAT/](RPI-HAT/README.md)** | **Rev2 (`Rev2_RPi5_2Layer`, Reference)** | `65 × 56 mm` • `109` footprints | ₹6,826 | ₹27,734 *(LionCircuits: ₹30,274)* | `23 PASS / 2 WARN` • `10/10` integrity |

- **`RPI5-HAT-V4/`** *(recommended lowest-cost production baseline)* — Removes galvanic isolation, 2nd buck, and magnetometer (`−56%` parts vs V3), keeps **11–24 V → 5.10 V / 5 A** buck, reverse-polarity + TVS/fuse protection, **`NEO-F10N-01B` dual-band L1/L5 GNSS + 1PPS**, and **`ISM330DHCXTR` 6-axis IMU**.
- **`RPI5-HAT-V3/`** — Safety-hardened **5 kVrms isolated** variant with dual synchronous bucks (`5.10 V / 5 A` + `3.30 V / 3.5 A`), `ISM330DHCX` + `IIS2MDC` magnetometer, and 3-mode selector (`RPI` | `OPEN` | `BATT`).
- **`RPI-HAT/`** — Preserved Rev2 2-layer HAT+ with `DS3231` RTC, `CAT24C32` HAT+ ID EEPROM, studio 3D renders, and zoned layout.

## Legacy Reference

- **[JETSON-HAT/](JETSON-HAT/)** — **Legacy / Reference** NVIDIA Jetson Nano B01 4-layer HAT (`Rev2_Prod`, `100 × 79 mm`): Altium design (`Jetson_HAT/`), KiCad conversion (`KiCad_Conversion/`), untouched Altium archive (`Reference_Jetson_HAT_Altium/`), Jetson docs, and updated **`RTQI_Jetson_HAT_BOM.xlsx`** (Rev 2A).

## Shared Material & Portal Sources

- **[PCB_Manufacture_Estimate/](PCB_Manufacture_Estimate/COST_ESTIMATE_REPORT.md)** — Formula-driven INR (₹) cost comparison workbook (`RTQI_PCB_Manufacture_Cost_Estimate.xlsx`), generator script (`build_cost_estimate_excel.py`), executive report, and comparison charts covering Jetson 4-layer and RPi 5 Rev2 2-layer designs.
- **[Component_Lib/](Component_Lib/)** — Shared Altium component libraries.
- **[rtqi/](rtqi/index.html)** & **[scripts/](scripts/)** — Source HW documentation portal assets and build scripts. Integrated into the unified offline portal submodule `../RTQI_WEBSITE/hw-portal/`.
- *Note:* System-level **`Planning/`** (SRS/HRS, full-stack `edge/`/`server/`/`dashboard/` reference apps, diagrams, deliverables, and `54` pytest tests) moved up to the monorepo root at **`../Planning/`**.
