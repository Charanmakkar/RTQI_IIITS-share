# BOM & INR Budget Report — RTQI RPi5 HAT V4 (`Low-Cost Non-Isolated`)

**FX Basis:** `₹92.90 / USD` (matching `RTQI_HW` baseline)  
**Design Status:** `V4.0` — 100% routed (`76` footprints = `62` populated + `14` copper TPs, `513` segments, `139` vias, `21/21 PASS`)  
**Interactive Workbook:** [RTQI_RPi5_V4_Cost_Estimate.xlsx](../Outputs/BOM/RTQI_RPi5_V4_Cost_Estimate.xlsx) (7 formula-driven sheets, editable FX cell `Procurement_Assumptions!B4`)  
**Itemized CSVs:** [RTQI_RPi5_V4_BOM.csv](../Outputs/BOM/RTQI_RPi5_V4_BOM.csv) · [RTQI_RPi5_V4_CPL.csv](../Outputs/BOM/RTQI_RPi5_V4_CPL.csv) *(refreshed `2026-12-28` with updated `F1`/`R_LVIN`/`D_PPS`/`D_RF`/`D_VIN` orientations)*

![Cost Charts](../Previews/RTQI_RPi5_V4_Cost_Charts.png)

## 1. Executive Comparison (1× Board, INR ₹ — HASL Baseline)

| Metric / Scenario | Rev2 (`RPI-HAT`) | V3 (`Isolated`) | **V4 (`Non-Iso Low-Cost`)** | **Savings vs V3** |
| --- | :---: | :---: | :---: | :---: |
| **Raw 1× BOM (LCSC)** | ₹6,826 | ₹5,449 | **₹2,760** | **−₹2,689 (−49.3%)** |
| **Raw 1× BOM (DigiKey)** | ₹8,894 | ₹7,825 | **₹3,842** | **−₹3,983 (−50.9%)** |
| **Raw 1× BOM (India Dom.)** | ₹10,524 | ₹9,388 | **₹4,267** | **−₹5,121 (−54.5%)** |
| **All-In Landed (JLCPCB + LCSC)** | ₹27,734 | ₹28,105 | **₹16,177** | **−₹11,928 (−42.4%)** |
| **All-In Landed (LionCircuits India)** | ₹30,274 | ₹32,837 | **₹18,003** | **−₹14,834 (−45.2%)** |
| **All-In Landed (PCBWay + DigiKey)** | ₹39,146 | ₹50,874 | **₹31,424** | **−₹19,450 (−38.2%)** |

> **Where the remaining `₹2,760` goes:** **`U4 NEO-F10N-01B` (`₹1,291`) + `U5 ISM330DHCXTR` (`₹799`) = `₹2,090` (`75.7%` of the entire BOM!)**. Every other component on the board combined (11–24 V terminal, fuses, TVS, P-MOSFET, 5.1 V/5 A sync buck, inductor, 3.3 V LDO, stacking header, RF front-end, LEDs, passives) totals just **`₹670`**.

## 2. Top 10 V4 Cost Drivers (LCSC 1+ Reference Pricing)
1. **`NEO-F10N-01B`** (dual-band L1/L5 GNSS): `₹1,291` *(46.8%)*
2. **`ISM330DHCXTR`** (6-axis IMU): `₹799` *(28.9%)*
3. **`AP64501SP-13`** (40 V / 5 A sync buck, SO-8EP): `₹135` *(4.9%)*
4. **`SSQ-120-02-G-D-EXT`** (generic 20 mm 2×20 stacking hdr): `₹116` *(4.2%)*
5. **`045206.3MRL`** (6.3 A Slo-Blo fuse): `₹48` *(1.8%)*
6. **`EEEFK1J470P`** (47 µF 63 V alum electrolytic): `₹48` *(1.8%)*
7. **`0452005.MRL`** (5.0 A Slo-Blo fuse): `₹45` *(1.6%)*
8. **`GRM32ER71H106KA12L`** ×2 (10 µF 50 V X7R 1210): `₹41` *(1.5%)*
9. **`AOD409`** (−60 V P-MOSFET reverse polarity): `₹32` *(1.1%)*
10. **`SMCJ26CA`** (1.5 kW 26 V bi-dir TVS): `₹20` *(0.7%)*

## 3. Optional Finish & Further Future Cost-Cut Levers
- **Optional ENIG upgrade:** `+₹1,500` (JLCPCB) / `+₹1,800` (LionCircuits) / `+₹2,400` (PCBWay) per 5-pc batch — recommended if ordering factory reflow PCBA for the 0.5 mm-pitch `ISM330DHCXTR` LGA-14 package.
- **If a future V5 ever needs `< ₹1,200` raw BOM:** The only big levers left are swapping `NEO-F10N-01B` → L1-only GNSS (`ATGM336H`, ~₹250) and `ISM330DHCXTR` → `LSM6DS3TR-C` (~₹180), which would require driver updates in `hat_sensors.py` and reduce GNSS multipath rejection.
- **Pricing Disclaimer:** Reference 1+ prices checked Dec 2026 (LCSC/DigiKey/Mouser + existing `RTQI_HW` baseline). Confirm live stock, MOQ, and shipping quotes before issuing POs.
