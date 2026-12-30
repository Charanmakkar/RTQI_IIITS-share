# Jetson Nano B01 (4-Layer) → Raspberry Pi 5 HAT+ (2-Layer) Migration Matrix

This document records every single electrical, RF, mechanical, PCB stackup, BOM, and software change made when migrating `Jetson_HAT` (`Rev2_Prod`) to `RPi5_HAT` (`Rev1_RPi5_2Layer`).

| Parameter | Jetson Nano B01 (`Jetson_HAT`) | Raspberry Pi 5 (`RPi5_HAT`) | Reason |
| --- | --- | --- | --- |
| **PCB Layers** | 4-Layer (`F.Cu`, `In1.Cu`, `In2.Cu`, `B.Cu`) | **2-Layer ONLY (`F.Cu`, `B.Cu`)** | Explicit 2-layer cost/design requirement |
| **Dielectric Stackup** | 8 / 42 / 8 mil FR-4 (~1.62 mm) | **1.53 mm FR-4 core, `εr = 4.4`, 1 oz Cu (1.60 mm)** | Standard 2-layer PCB fabrication |
| **Board Size** | 100 × 79 mm w/ 62.7 × 43.5 mm notch | **65.0 × 56.0 mm, R3.0 corners** | Official Raspberry Pi HAT+ mechanical spec |
| **Mounting Holes** | 4× 2.743 mm @ 86 × 58 mm | **4× M2.5 (2.75 mm) @ 58.0 × 49.0 mm** | Exact Raspberry Pi 5 hole pattern |
| **FPC Clearance** | Carrier notch | **17.0 × 3.0 mm slot** | Clearance for RPi5 CSI/DSI/PCIe ribbons |
| **Buck `R14` Resistor** | `95.3 kΩ 0.1%` (`AT0603BRD0795K3L`) | **`97.6 kΩ 0.1%` (`AT0603BRD0797K6L`)** | `5.001 V` → **`5.097 V` (5.10 V RPi5 rail)** |
| **I²C1 Pull-Ups (`R9/R10`)** | `4.7 kΩ` populated | **`DNP` (unpopulated)** | RPi5 has onboard 1.8 kΩ; prevents back-powering |
| **HAT+ ID EEPROM** | None (Pins 27/28 NC) | **`U12 CAT24C32` + `C36` + `R29/R30 3.9k` + `R31 1k` + `J7`** | Auto-configures RPi5 DT overlay on boot |
| **50 Ω RF Feed** | 13 mil microstrip (`Z0 ≈ 50 Ω` on 8 mil core) | **CPWG `W = 0.71 mm, S = 0.20 mm` (`Z0 = 50.09 Ω`)** | 13 mil on 2-layer would be `126.8 Ω` mismatch! |
| **UART Device Node** | `/dev/ttyTHS1` | **`/dev/ttyAMA0` (RP1 UART0)** | BCM2712 / RP1 peripheral mapping |
| **SPI Device Node** | `/dev/spidev0.0` (Jetson-IO) | **`/dev/spidev0.0` (RP1 SPI0)** | Same pins (19/21/23/24) |
| **I²C Device Node** | `/dev/i2c-1` | **`/dev/i2c-1` (RP1 I2C1)** | Same pins (3/5) |
| **PPS Input** | Pin 32 (`Jetson.GPIO`) | **Pin 32 (`GPIO12` → `pps-gpio` `/dev/pps0`)** | Kernel-timestamped PPS on RP1 |
| **Power Selection Net** | `5V_JETSON_HDR` | **`5V_RPI_HDR`** | Host-accurate naming |
| **BOM Total Rows** | 92 placed | **98 rows (96 placed, 2 DNP)** | +6 HAT+ EEPROM parts, -2 DNP (`R9/R10`) |
