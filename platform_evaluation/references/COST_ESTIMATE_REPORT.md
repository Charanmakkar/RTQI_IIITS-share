# RTQI PCB Manufacturing Cost Estimate (All Figures in INR ₹)

**Conversion Basis:** `₹92.90 / USD` (reference rate recorded in `Procurement_Assumptions!B4`)  
**Workbook:** [RTQI_PCB_Manufacture_Cost_Estimate.xlsx](RTQI_PCB_Manufacture_Cost_Estimate.xlsx) (7 formula-driven sheets, **all values formatted in INR `₹`**, **0 formula errors**)

![Cost Comparison Charts](cost_comparison_charts.png)

## Executive Cost Summary (1× Board, All-In Landed in INR ₹)

*Includes raw BOM, bare PCB fab (5-pc MOQ), ENIG, stencil, setup, shipping, customs/GST, accessories (L1/L5 antenna, coin cell, 15 mm standoffs, XT30 cable, 45 W+ PD PSU for RPi5), and a 15% contingency buffer.*

| Scenario | Jetson HAT (4-Layer, 100×79 mm) | RPi5 HAT+ (2-Layer, 65×56 mm) | **Both Together (1× Each)** |
| --- | :---: | :---: | :---: |
| **Budget Imported (JLCPCB + LCSC)** | **₹27,100** | **₹27,734** | **₹48,566** *(combined DHL saves ₹6,268)* |
| **India Domestic (LionCircuits — 18% GST ITC)** | **₹33,399** | **₹30,274** | **₹63,672** *(zero customs hassle)* |
| **Full Turnkey Premium (PCBWay + DigiKey)** | *see workbook* | **₹39,146** | *see workbook* |

## Raw BOM Cost Only (1× Populated Board, Ex-Fab/Tax/Shipping)

| Design | LCSC (₹) | DigiKey (₹) | India Dom. (₹) |
| --- | :---: | :---: | :---: |
| **Jetson Nano B01 HAT (92 placed + 11 DNP)** | ₹6,753 | — *(see sheet)* | ₹10,342 |
| **RPi5 HAT+ (96 placed + 2 DNP `R9/R10` + 11 DNP)** | ₹6,826 | ₹8,894 | ₹10,524 |

### Top 5 Cost Drivers (~75% of Entire BOM)
1. **`U1` `NEO-F10N-01B`** (dual-band L1/L5 GNSS): ₹1,291 – ₹1,507
2. **`J6` `ESQ-120-44-G-D`** (Samtec 2×20 elevated socket): ₹1,254 – ₹1,375 *(generic 15 mm stacking header is **~₹111**, saving **~₹1,200/board**!)*
3. **`U4` `DS3231SN#`** (authentic ADI/Maxim RTC): ₹910 – ₹1,389
4. **`U2` `ISM330DHCXTR`** (6-axis IMU): ₹799 – ₹1,003
5. **`U6` `LM76005RNPR`** (5 A buck regulator): ₹567 – ₹657
