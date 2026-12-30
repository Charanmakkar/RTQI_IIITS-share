# RTQI RPi5 HAT+ Hardware Review (2-Layer PCB)

The **RTQI RPi5 HAT+ (`Rev1_RPi5_2Layer`)** is a strict **2-layer FR-4** expansion board designed specifically for the **Raspberry Pi 5** (BCM2712 + RP1 southbridge). It preserves every sensor capability of the original Jetson Nano B01 `Rev2_Prod` HAT while updating the mechanical outline, mounting holes, FPC cable clearance, HAT+ ID EEPROM, I²C1 pull-ups, buck output voltage, and 50 Ω RF feed for Raspberry Pi 5 compatibility.

> [!IMPORTANT]
> **First Bring-Up Rule:** Leave both `J5` shunts **OPEN**, power the Raspberry Pi 5 through its official 5.1 V / 5 A USB-C PD supply, and verify the HAT rails standalone (15 V USB-C PD at `J4` or 12.5 V bench supply at `J3`) before mating the 40-pin header `J6`.

## 1. J6 Raspberry Pi 5 40-Pin Header Map

All signals connect to the Raspberry Pi 5 **RP1** controller at **3.3 V logic** (strictly **NOT 5 V tolerant**). Pins 27 and 28 are now dedicated to the mandatory **HAT+ ID EEPROM (`U12 CAT24C32`)**.

| Pin | RPi5 RP1 Function | HAT+ Net & Role | Pin | RPi5 RP1 Function | HAT+ Net & Role |
| ---: | --- | --- | ---: | --- | --- |
| 1 | `3V3` | `3V3_RPI_HDR` (U12 EEPROM & pull-ups only) | 2 | `5V` | `5V_RPI_HDR` via J5 |
| 3 | `GPIO2 / I2C1_SDA` | `I2C_SDA` · U4 DS3231 (`R9` **DNP**) | 4 | `5V` | `5V_RPI_HDR` via J5 |
| 5 | `GPIO3 / I2C1_SCL` | `I2C_SCL` · U4 DS3231 (`R10` **DNP**) | 6 | `GND` | GND |
| 7 | `GPIO4` | `RTC_INT_N` · open-drain alarm (`R8` 100 kΩ) | 8 | `GPIO14 / UART0_TXD` | `GNSS_RX_HOST_TX` → `R4` 100 Ω → U1 RXD |
| 9 | `GND` | GND | 10 | `GPIO15 / UART0_RXD` | `GNSS_TX_HOST_RX` ← `R3` 100 Ω ← U1 TXD |
| 11 | `GPIO17` | `GNSS_PWR_EN` · active-high U10 (`R25` 100 kΩ) | 12 | `GPIO18` | `IMU_PWR_EN` · active-high U11 (`R27` 100 kΩ) |
| 13 | `GPIO27` | NC (Spare) | 14 | `GND` | GND |
| 15 | `GPIO22` | `GNSS_RST_N` · active-low U1 reset | 16 | `GPIO23` | NC (Spare) |
| 17 | `3V3` | NC | 18 | `GPIO24` | NC (Spare) |
| 19 | `GPIO10 / SPI0_MOSI` | `IMU_MOSI` → U2 SDA/SDI | 20 | `GND` | GND |
| 21 | `GPIO9 / SPI0_MISO` | `IMU_MISO` ← U2 SDO | 22 | `GPIO25` | NC (Spare) |
| 23 | `GPIO11 / SPI0_SCLK` | `IMU_SCLK` → U2 SCL/SPC | 24 | `GPIO8 / SPI0_CE0_N` | `IMU_CS_N` → U2 CS (`R7` 100 kΩ) |
| 25 | `GND` | GND | 26 | `GPIO7 / SPI0_CE1_N` | NC (Spare) |
| **27** | **`GPIO0 / ID_SD`** | **`HAT_ID_SD` · U12 CAT24C32 (`R29` 3.9 kΩ)** | **28** | **`GPIO1 / ID_SC`** | **`HAT_ID_SC` · U12 CAT24C32 (`R30` 3.9 kΩ)** |
| 29 | `GPIO5` | `IMU_INT1` · U2 INT1 | 30 | `GND` | GND |
| 31 | `GPIO6` | `IMU_INT2` · U2 INT2 | 32 | `GPIO12` | `GNSS_1PPS` · U1 TIMEPULSE (`R1` 100 Ω) |
| 33 | `GPIO13` | NC (Spare) | 34 | `GND` | GND |
| 35 | `GPIO19` | NC (Spare) | 36 | `GPIO16` | NC (Spare) |
| 37 | `GPIO26` | NC (Spare) | 38 | `GPIO20` | NC (Spare) |
| 39 | `GND` | GND | 40 | `GPIO21` | NC (Spare) |

## 2. Critical RPi5 Engineering Findings & Fixes Applied

1. **RPi5 Onboard I²C1 Pull-Ups (`R9`, `R10` marked DNP):** Raspberry Pi 5 already includes **1.8 kΩ pull-ups** to 3.3 V on `GPIO2`/`GPIO3`. Leaving the Jetson HAT's `4.7 kΩ` pull-ups populated creates `1.30 kΩ` parallel resistance (`2.23 mA` sink) AND creates a back-powering path from `3V3_SENS` into an unpowered Pi 5. Setting `R9` and `R10` **DNP** gives clean `1.61 mA` sink current (`t_r = 91.5 ns` @ 60 pF) and eliminates back-powering.
2. **5.10 V Buck Output (`R14 = 97.6 kΩ 0.1%`):** Upgraded from `95.3 kΩ` (`5.001 V`) to **`97.6 kΩ` (`AT0603BRD0797K6L`)** yielding **`5.097 V` nominal (`5.038–5.156 V` worst-case)**. This matches the official Raspberry Pi 5 5.1 V supply spec and compensates ~100 mV drop across `J5`, `J6`, and 2-layer copper.
3. **2-Layer FR-4 50 Ω RF CPWG (`W = 0.71 mm, S = 0.20 mm`):** Reusing the old 4-layer 13 mil trace on a 2-layer `H = 1.53 mm` FR-4 board would produce **`126.8 Ω` impedance** (severe VSWR mismatch!). Exact elliptic-integral synthesis sets the 2-layer Grounded Coplanar Waveguide to **`W = 0.71 mm, S = 0.20 mm`**, giving **`Z0 = 50.09 Ω`** (`49.1–51.1 Ω` across `εr = 4.2–4.6`) above a solid `B.Cu` ground plane with stitching vias `≤ 3.0 mm`.
4. **Mandatory HAT+ ID EEPROM (`U12 CAT24C32WI-GT3`):** Enables automatic device-tree overlay loading at boot on Raspberry Pi OS Bookworm via pins 27/28. Powered directly from RPi5 pin 1 (`3V3_RPI_HDR`) with `3.9 kΩ` pull-ups (`R29`/`R30`), `100 nF` bypass (`C36`), `1 kΩ` WP pull-up (`R31`), and `J7` write-protect jumper.
5. **Thermal & High-Current 2-Layer Copper:** `LM76005` achieves **93.8% efficiency (`Tj = 64.7 °C` @ 3 A)** and **91.0% (`Tj = 97.5 °C` @ 5 A)** at `Ta = 40 °C`. IPC-2221 minimum width for 5 A / 20 °C rise is `1.82 mm` (1 oz) or `0.91 mm` (2 oz). Specifying **2 oz copper** on fabrication is recommended for continuous 5 A RPi5 operation.
6. **Mechanical & Active Cooler Clearance:** Standard **65.0 × 56.0 mm** outline, `R = 3.0 mm` corners, **4× M2.5 (2.75 mm) @ 58.0 × 49.0 mm**, and a **`17.0 × 3.0 mm` CSI/DSI/PCIe FPC clearance slot**. Use a **15–16 mm stacking header + standoffs** when installing over the Raspberry Pi 5 Active Cooler.

## 3. Bench Verification Sequence

1. **Unpowered Inspection:** Verify `J5` is open, no shorts on `5V_SYS`, `3V3_SENS`, `V_BUS`, `J6` pin 1 matches orientation, and `R9`/`R10` are unpopulated.
2. **Standalone HAT Power:** Apply 15 V USB-C PD to `J4` (or 12.5 V current-limited to `J3`). Confirm `TP5 ≈ 15 V` (or `12.5 V`), `TP7 = 5.10 V ± 0.06 V`, and `TP8 = 3.30 V ± 0.05 V`.
3. **Mated Dual-Supply Bring-Up:** Power off both boards, stack onto RPi5 with `15–16 mm` standoffs, keep `J5` open, and power RPi5 via its official USB-C PD adapter. Follow [rpi5-bringup.md](rpi5-bringup.md).
4. **Optional Single-Supply (HAT Powers RPi5):** Only after qualifying `5.10 V` regulation under sustained 3–5 A dummy load, disconnect RPi5 USB-C PD and install **both** `J5` across-row shunts (`1–2` and `3–4`). Monitor `5V_RPI_HDR` voltage droop and `L2`/`U6` temperature under load.
