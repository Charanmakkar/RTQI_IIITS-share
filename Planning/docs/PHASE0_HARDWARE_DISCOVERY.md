# Phase 0: Hardware Discovery, PCB Reverse Engineering & Connection Plan

**Project:** AI-Powered Pothole Detection, Geo-Tagging & Monitoring System (`RTQI_pcb`)  
**Document Status:** Baseline Discovery Complete (Bench Hardware Verification Pending)  
**Primary Hardware Target:** NVIDIA Jetson Nano 4 GB Developer Kit (`P3449` B01 carrier) + `RTQI_Jetson_HAT` `Rev2_Prod`  
**Authoritative Evidence:** `RTQI_Jetson_HAT_Rev2_Prod_BOM.csv`, `KiCad_Conversion/Verification/schematic-netlist.xml`, `docs/hardware-review.md`, `docs/jetson-bringup.md`, `docs/pi-to-jetson-migration.md`, `examples/rtqi_hat.py`

> **Verification Classification Legend:**
> - **CONFIRMED:** Directly verified from Altium schematic/PCB, KiCad netlist export, production BOM, pick-and-place CSV, or official NVIDIA/IC datasheets.
> - **PROBABLE:** Inferred from sibling project documentation or standard carrier kit configuration; requires physical confirmation on the bench unit.
> - **UNVERIFIED / MISSING:** Absent from supplied materials or dependent on physical electrical/RF/thermal/mechanical bench measurement. **Never assume or fabricate.**

---

## 1. Platform & PCB Identification Report (Section 4.1)

### 1.1 Edge Compute Target & Physical Unit Status

| Parameter | Value / Specification | Classification | Evidence / Notes |
|---|---|---|---|
| **Edge Compute Target** | NVIDIA Jetson Nano 4 GB Developer Kit with **P3449 B01** carrier board | **CONFIRMED (Design Target)** | `README.md`, `docs/hardware-review.md`, `docs/jetson-bringup.md` |
| **Compute Module / SoC** | Jetson Nano (Tegra X1 `T210`: quad-core ARM Cortex-A57 @ 1.43 GHz, 128-core Maxwell GPU) | **CONFIRMED (Platform Spec)** | Standard NVIDIA Jetson Nano 4 GB specification |
| **System Memory (RAM)** | 4 GB 64-bit LPDDR4 @ 1600 MHz (25.6 GB/s) | **CONFIRMED (Platform Spec)** | 4 GB Developer Kit target |
| **OS / Software Baseline** | JetPack 4.6.x (final release: JetPack 4.6.6 / L4T R32.7.6, Ubuntu 18.04 LTS, Python 3.6.9) | **CONFIRMED (Design Target)** | `docs/jetson-bringup.md`; physical unit L4T build **UNVERIFIED** |
| **Storage Configuration** | microSD card slot (Developer Kit default) or eMMC (if production module variant); exact capacity/speed class on bench unit unknown | **UNVERIFIED / MISSING** | Capacity (e.g., 64 GB/128 GB UHS-I A2) and endurance rating not supplied |
| **Physical Unit Identity** | Board serial number, MAC address, installed `nvgetty` / `Jetson-IO` pinmux state, CUDA/TensorRT runtime versions | **UNVERIFIED / MISSING** | Must be captured during Stage 4/5 bench bring-up |
| **Carrier Power Inputs** | `J28` Micro-USB (5 V, max 2 A), `J25` barrel jack (5 V, 4 A, requires `J48` jumper fitted), `J41` pins 2 & 4 (5 V, 2.5 A/pin max, module min 4.75 V) | **CONFIRMED (Carrier Spec)** | `docs/pi-to-jetson-migration.md`, NVIDIA DA_09402_004 |
| **Carrier Interfaces** | `J41` 40-pin expansion header (3.3 V logic via level shifters), 4× USB 3.0 Type-A, 2× MIPI CSI-2 (B01 carrier), Gigabit Ethernet (`RJ45`), HDMI/DP, `M.2` Key E | **CONFIRMED (Carrier Spec)** | P3449 B01 carrier specification |

### 1.2 HAT PCB Identification

| Parameter | Value / Specification | Classification | Evidence / Notes |
|---|---|---|---|
| **PCB Name & Revision** | `RTQI_Jetson_HAT`, Variant **`Rev2_Prod`** | **CONFIRMED** | `RTQI_Jetson_HAT.PrjPcb`, `RTQI_Jetson_HAT_Rev2_Prod_BOM.csv` |
| **Board Geometry & Stackup** | 4-layer Altium PCB (~100 × 79 mm nominal GKO envelope with ~62.7 × 43.5 mm upper-center notch; 4 unplated 2.743 mm mounting holes on ~86 × 58 mm rectangle; 4 × 1.4 mil Cu, 8/42/8 mil FR-4 dielectrics ≈ 1.62 mm) | **CONFIRMED (CAD)** | `RTQI_Jetson_HAT.GKO`, `docs/hardware-review.md`; fab stack impedance **UNVERIFIED** |
| **Designator Count** | **103** total designators: **92 assembled placements** + **11 variant-omitted** (`R26`, `R28` 0 Ω rail bypasses; `TP1`–`TP9` copper pads remain) | **CONFIRMED** | `RTQI_Jetson_HAT_Rev2_Prod_BOM.csv`, `schematic-netlist.xml` |
| **KiCad Conversion Audit** | 16 ERC findings (15 power-pin classifications + 1 wire end) and 340 DRC findings (51 malformed courtyards, 46 starved thermals, 0 unrouted nets) in KiCad port; native Altium DRC had 0 violations on 2026-12-17 | **CONFIRMED** | `docs/pi-to-jetson-migration.md`, `KiCad_Conversion/Verification/DRC.json` |
| **Sibling PCB Variant Warning** | **`V3` 2-layer HAT** exists in sibling workspace (`04_Jetson_Nano_B01_HAT_V3_2Layer`). Shares 35/40 `J6` pins but differs on pin 11 (`IGN_SENSE` vs `GNSS_PWR_EN`), pin 12 (`NC` vs `IMU_PWR_EN`), pins 33/36/37 (`J7`), `J3`/`J4`, and buck UVLO (7.95 V vs 11.38 V). | **CONFIRMED (External Ref)** | **NEVER run `Rev2_Prod` GPIO power-control code on `V3`**. Verify silkscreen before powering. |

---

## 2. Complete Hardware Inventory (BOM + External Peripherals)

### 2.1 Active ICs, Connectors, Protection & Mechanical Parts (`Rev2_Prod`)

| Component ID | Component Name | Model / MPN | Manufacturer | PCB Location / Function | Operating Voltage | Interface | Datasheet / Source | Identification Status |
|---|---|---|---|---|---|---|---|---|
| `U1` | Dual-band GNSS Receiver | `NEO-F10N-01B` (footprint `NEOF10N00B`) | u-blox | L1/L5 GNSS with Flash, TCXO, SAW, LNA | `3V3_GNSS` (pin 23 via `FB1`), `V_BCKP` (pin 22, ≥1.65 V) | UART (`TXD`/`RXD` via `R3`/`R4` 100 Ω, default 38,400 8N1), `TIMEPULSE` (`R1`), `RESET_N`, `SAFEBOOT_N`, `EXTINT`, RF | u-blox `UBX-23002117` | **CONFIRMED** (firmware version **UNVERIFIED**) |
| `U2` | 6-Axis IMU + Sensor Hub | `ISM330DHCXTR` | STMicroelectronics | 3D accel + 3D gyro + aux I²C master | `3V3_IMU` (pins 5, 8) | 4-wire SPI Mode 3 (`J6.19/21/23/24`), `INT1`/`INT2` (`J6.29/31`), `SCx`/`SDx` (`SHUB_SCL`/`SDA`), `WHO_AM_I=0x6B` @ `0x0F` | ST `ISM330DHCX` | **CONFIRMED** |
| `U3` | 3-Axis Magnetometer | `IIS2MDCTR` | STMicroelectronics | 3D magnetic field sensor | `3V3_IMU` (pins 9, 10; `CS` pin 3 tied high) | Private sensor-hub I²C behind `U2`, 7-bit addr `0x1E`, `WHO_AM_I=0x40` @ `0x4F` | ST `IIS2MDC` | **CONFIRMED** (in-situ calibration **UNVERIFIED**) |
| `U4` | Precision RTC + Temp | `DS3231SN#` | Analog Devices / Maxim | Battery-backed UTC clock & temp sensor | `3V3_SENS` (pin 2), `BT1_POS` (`VBAT` pin 14) | Host I²C (`J6.3`/`J6.5`), 7-bit addr `0x68`, open-drain `~INT/SQW` (`J6.7`) | ADI `DS3231` | **CONFIRMED** |
| `U5`, `U9` | Ideal Diode Controllers | `LM74700QDBVRQ1` | Texas Instruments | Reverse-polarity & ORing control (`J3`, `J4`) | 3.2–65 V (`V_FUSED` / `USBC_FUSED` → `V_BUS`) | Analog gate drive to `Q1`, `Q2` | TI `LM74700-Q1` | **CONFIRMED** |
| `Q1`, `Q2` | Ideal Diode Power MOSFETs | `SQJA60EP-T1_GE3` | Vishay Siliconix | 60 V, 30 A N-CH PowerPAK SO-8 switches | Up to 60 V | Driven by `U5`/`U9` (`IDEAL_GATE`, `IDEAL_B_GATE`) | Vishay `SQJA60EP` | **CONFIRMED** (plug-in body-diode inrush **UNVERIFIED**) |
| `U6` | Synchronous Buck Regulator | `LM76005RNPR` | Texas Instruments | `V_BUS` → `5V_SYS` (3.5–60 V, 5 A max IC rating) | Input `V_BUS` (~11.38 V nom rising UVLO); Output ~5.00 V | `PGOOD` (`TP6`), `SYNC/MODE` GND (DCM/PFM), `RT`/`SS` open (400 kHz / 6.3 ms) | TI `LM76005` | **CONFIRMED** (loaded sag & thermal **UNVERIFIED**) |
| `U7` | 3.3 V Linear Regulator | `TPS7A2033PDBVR` | Texas Instruments | `5V_SYS` → `3V3_SENS` (300 mA LDO) | 5.0 V in → 3.3 V out | Always enabled (`EN` tied to `IN`) | TI `TPS7A20` | **CONFIRMED** |
| `U8` | USB-C PD Sink Controller | `CH224K` | WCH | Requests **15 V PD** profile via `R24` (56 kΩ) on `CFG1` | Internal ~3.3 V via `R22` (1 kΩ from `USBC_IN`) | USB-C `CC1`/`CC2` (`J4`), `DP`/`DM` tied together, `PG` drives `D9` | WCH `CH224DS1` | **CONFIRMED** |
| `U10`, `U11` | High-Side Load Switches | `TPS22917DBVR` | Texas Instruments | Switch `3V3_SENS` → `3V3_GNSS` (`U10`) & `3V3_IMU` (`U11`) | 3.3 V | Active-high `ON` (`J6.11`, `J6.12`), 100 kΩ PU (`R25`, `R27`) | TI `TPS22917` | **CONFIRMED** (off-state host leakage **UNVERIFIED**) |
| `BT1` | Coin-Cell Battery Holder | `3034TR` (CR2032) | Keystone Electronics | Retains 20 mm 3 V coin cell for `U4` + `U1` | ~3.0 V nominal | Direct to `U4.VBAT`; via `R11`+`D3` to `U1.V_BCKP` | Keystone `3034TR` | **CONFIRMED** (physical cell installed status **UNVERIFIED**) |
| `J1` | GNSS RF Receptacle | `U.FL-R-SMT-1(10)` | Hirose | 50 Ω RF input + DC antenna bias (`VCC_RF`) | `VCC_RF` via `R2`/`L1`/`C1` | Coaxial RF + DC bias | Hirose `U.FL` | **CONFIRMED** (trace Z0 & antenna **UNVERIFIED**) |
| `J2` | GNSS Safeboot Header | `61300211121` | Wurth Elektronik | 2-pin THT header (`GNSS_SAFEBOOT_N` / `GND`) | 3.3 V | Jumper (leave OPEN for normal boot) | WE `61300211121` | **CONFIRMED** |
| `J3` | DC Battery Input Connector | `XT30PW-M` | AMASS | 2-pin THT (`P`=`VBATT_IN`, `N`=`GND`) | >11.4 V to 28 V TVS standoff | DC Power | AMASS `XT30` | **CONFIRMED** |
| `J4` | USB-C Power-Only Receptacle | `USB4105-GF-A` | GCT | USB-C PD power input (data pins `D+`/`D-`/`SBU` open) | 15 V PD target | `VBUS`, `CC1`, `CC2`, `GND` | GCT `USB4105` | **CONFIRMED** |
| `J5` | 5 V Rail Select Header | `61300421121` | Wurth Elektronik | 2×2 shunt header (`5V_SYS` ↔ `5V_JETSON_HDR`) | 5.0 V | Jumper shunts (1–2 and 3–4; **OPEN for bring-up**) | WE `61300421121` | **CONFIRMED** |
| `J6` | Jetson Expansion Receptacle | `ESQ-120-44-G-D` | Samtec | Bottom-mounted 40-pin receptacle mating `J41` | 5 V power / 3.3 V logic | I²C, SPI0, UART, GPIO | Samtec `ESQ` | **CONFIRMED** |
| `F1`, `F2` | Input Fuses | `0452005.MRL` | Littelfuse | 5 A Nano2 SMD fuses on `J3` & `J4` inputs | 125 V / 5 A | Series overcurrent protection | Littelfuse `452` | **CONFIRMED** |
| `D4`, `D10` | Input TVS Diodes | `5.0SMDJ28CA` | Littelfuse | Bidirectional 28 V standoff / 45.4 V clamp TVS | 28 V standoff | Shunt surge protection (`V_FUSED`, `USBC_FUSED`) | Littelfuse `5.0SMDJ` | **CONFIRMED** |
| `D1` | RF ESD Diode | `PESD0402-140` | Littelfuse | Ultra-low capacitance ESD protection on `RF_ANT` | 14 V standoff | Shunt on `RF_ANT` | Littelfuse | **CONFIRMED** |
| `D2`, `D3` | Backup ORing Diodes | `1N4148W-7-F` | Diodes Inc. | Diode-OR `3V3_SENS` (`D2`) & `BT1` (`D3`+`R11`) to `U1.V_BCKP` | 100 V / 150 mA | Blocks back-charging coin cell | Diodes `1N4148W` | **CONFIRMED** |
| `D7`, `D8`, `D9` | Status LEDs | `LTST-C191KGKT` (green ×2), `LTST-C191KFKT` (orange ×1) | Lite-On | `D7`: `5V_SYS`; `D8`: `3V3_SENS`; `D9`: `PD_PG_N` | 2 V LED via 1 kΩ (`R19`–`R21`) | Visual rail / PD contract indicators | Lite-On `LTST-C191` | **CONFIRMED** |
| `L2` | Buck Power Inductor | `SRP7050TA-6R8M` | Bourns | 6.8 µH, 5.5 A Idc, 46 mΩ typ DCR | `5V_SYS` buck | Switching inductor | Bourns `SRP7050TA` | **CONFIRMED** |
| `L1`, `FB1` | RF & GNSS Filtering | `LQG15HS47NJ02J` (47 nH), `BLM18SG121TZ1D` (120 Ω @ 100 MHz, 3 A) | Murata | `L1`: `VCC_RF` bias choke; `FB1`: `3V3_GNSS` filter | 3.3 V | RF/power filtering | Murata | **CONFIRMED** |

### 2.2 Complete Passive Component Summary (`Rev2_Prod` BOM — 92 Assembled + 11 Omitted = 103 Total)

- **Resistors (24 assembled, 2 omitted — 33 active/connector/inductor/diode/LED/fuse/holder/ferrite + 24 resistors + 35 capacitors = 92 assembled placements + 11 DNP = 103 total):**
  - `R1`, `R3`, `R4`: 100 Ω 1% 0402 (`TIMEPULSE`, `TXD`, `RXD` series damping).
  - `R2`: 10 Ω 1% 0.5 W 0805 (`CRCW080510R0FKEAHP`, `VCC_RF` bias current limiter).
  - `R5`, `R6`: 4.7 kΩ 1% 0603 (`SHUB_SCL`, `SHUB_SDA` pull-ups to `3V3_IMU`).
  - `R7`: 100 kΩ 1% 0603 (`IMU_CS_N` pull-up to `3V3_IMU`).
  - `R8`: 100 kΩ 1% 0603 (`RTC_INT_N` pull-up to `3V3_SENS`).
  - `R9`, `R10`: 4.7 kΩ 1% 0603 (`I2C_SDA`, `I2C_SCL` pull-ups to `3V3_SENS`).
  - `R11`: 1 kΩ 1% 0603 (`BT1_POS` to `D3` current limit).
  - `R12`, `R13`: 845 kΩ (`RC0603FR-07845KL`) / 100 kΩ (`U6.EN` divider on `V_BUS` → ~11.38 V rising UVLO).
  - `R14`, `R15`: 95.3 kΩ (`AT0603BRD0795K3L`) / 24 kΩ (`AT0603BRD0724KL`) (`U6` feedback → 5.00 V).
  - `R16`: 100 kΩ 1% 0603 (`PG_5V` pull-up to `3V3_SENS`).
  - `R19`, `R20`, `R21`: 1 kΩ 1% 0603 (`D7`, `D8`, `D9` LED current limit).
  - `R22`: 1 kΩ 1% 0.25 W 1206 (`USBC_IN` to `CH224K_VDD` dropper).
  - `R23`: 10 kΩ 1% 0603 (`USBC_IN` to `U8.VBUS` sense).
  - `R24`: 56 kΩ (`RC0603FR-0756KL`) (`U8.CFG1` → 15 V PD request).
  - `R25`, `R27`: 100 kΩ 1% 0603 (`GNSS_PWR_EN`, `IMU_PWR_EN` pull-ups to `3V3_SENS`).
  - **`R26`, `R28` (OMITTED / DNP in `Rev2_Prod`):** 0 Ω bypass links from `3V3_SENS` to `3V3_GNSS` (`R26`) and `3V3_IMU` (`R28`).
- **Capacitors (35 assembled):**
  - `C1` (10 nF 50 V 0402 RF choke bypass), `C2` (100 nF 50 V `V_BCKP`), `C3` (10 µF 25 V `U1.VCC`), `C4`–`C6`, `C9`, `C11` (100 nF 16 V 0402 decoupling), `C7`, `C10` (10 µF 16 V `3V3_IMU`), `C8` (220 nF 16 V `U3.C1`), `C12`–`C13`, `C17`, `C28`–`C29`, `C31`, `C34` (100 nF 50 V 0603), `C14` (`EEEFK1J470P` 47 µF 63 V alum. elec. on `V_BUS`), `C15`–`C16` (10 µF 50 V X7R 1210 on `V_BUS`), `C18` (2.2 µF 10 V `BUCK_VCC`), `C19` (470 nF 16 V `BUCK_BOOT`), `C20`, `C25`, `C27`, `C30`, `C33` (1 µF 16 V X7R), `C21`–`C23` (3× 47 µF 16 V X5R 1210 on `5V_SYS`), `C24` (47 pF 50 V feed-forward), `C26` (2.2 µF 10 V `3V3_SENS`), `C32`, `C35` (1 nF 50 V soft-start `CT` on `U10`/`U11`).
- **Test Points (`TP1`–`TP9` — OMITTED / DNP pads on PCB):** `TP1` (`GNSS_1PPS`), `TP2` (`EXTINT`), `TP3` (`IMU_INT1`), `TP4` (`IMU_INT2`), `TP5` (`V_BUS`), `TP6` (`PG_5V`), `TP7` (`5V_SYS`), `TP8` (`3V3_SENS`), `TP9` (`USBC_FUSED`).

### 2.3 External / Missing Peripherals (Not in HAT BOM)

| Component ID | Component Name | Model / Spec | Manufacturer | Interface | Status |
|---|---|---|---|---|---|
| `EXT-CAM-01` | Road-Facing Camera | **UNVERIFIED / MISSING** (USB UVC `/dev/video*` is **PROBABLE** per `pi-to-jetson-migration.md`; MIPI CSI-2 is an option on B01) | Unknown | USB 3.0 Type-A (`UVC`) or MIPI CSI-2 | **UNVERIFIED / MISSING** |
| `EXT-ANT-01` | GNSS L1/L5 Antenna | **UNVERIFIED / MISSING** (requires 50 Ω U.FL, L1/L5 band, compatible with `VCC_RF` DC bias or inline DC block if passive) | Unknown | `J1` (`U.FL`) | **UNVERIFIED / MISSING** |
| `EXT-PSU-01` | Primary Power Source / Battery | **UNVERIFIED / MISSING** (candidate Xiaomi `PB2030IN` 15 V/2 A PD vs `PB200LZM` 5 V-only, or 3S+ Li-ion w/ BMS on `J3`, or vehicle 12 V DC-DC) | Unknown | `J3` (XT30) / `J4` (USB-C PD) / Jetson `J25` | **UNVERIFIED / MISSING** |
| `EXT-BAT-01` | CR2032 Coin Cell | 3 V CR2032 20 mm cell for `BT1` | Unknown | `BT1` holder | **UNVERIFIED** (fitted state unknown) |
| `EXT-MODEM-01` | Network / Cellular / Wi-Fi Link | **UNVERIFIED / MISSING** (RJ45 Gigabit Ethernet, optional USB Wi-Fi/LTE dongle or M.2 Key-E Wi-Fi card) | Unknown | Eth / USB / M.2 Key-E | **UNVERIFIED / MISSING** |

---

## 3. PCB Reverse Engineering & Preliminary Pinout Table (Section 4.2)

### 3.1 Critical Pin Numbering Rules
1. **Physical Header Pins (`J6` on HAT ↔ `J41` on Jetson Nano B01):** 2×20 2.54 mm header. Looking through the HAT from the **component side** (notch at top, +X right), pin 1 is the square lower-right pad (`116.662, 47.269` mm); odd pins = right/outside column, even pins = left/inboard column.
2. **Physical vs. Logical Tegra/Linux GPIO:** Jetson `J41` physical pin numbers (`GPIO.BOARD`) are **distinct** from Tegra X1 (`T210`) SoC GPIO names, NVIDIA schematic labels (e.g., `GPIO09` on Pin 7), `GPIO.BCM` aliases, and Linux `/sys/class/gpio/gpioN` sysfs numbers. For example, physical Pin 7 (`RTC_INT_N`) corresponds to NVIDIA schematic label `GPIO09`, Tegra X1 port `PBB.00` (`Linux sysfs 216`), and `GPIO.BCM` alias `4` (distinct from `BCM GPIO9` on physical Pin 21). Because the bench unit's exact L4T R32.7.x kernel DT/pinmux is **UNVERIFIED**, unconfirmed Linux sysfs integer offsets are marked **`sysfs UNVERIFIED (verify via /sys/kernel/debug/gpio)`** and software MUST prefer `Jetson.GPIO` in **`GPIO.BOARD` mode** (physical pin numbers) or kernel device drivers (`/dev/i2c-1`, `/dev/spidev0.0`, `/dev/ttyTHS1`, `pps-gpio`).
3. **Electrical Limits:** All `J41` signal pins operate at **3.3 V LVCMOS** (via TI TXB0108 / level shifters on P3449 B01; max 3.3 V input, ~±1–2 mA continuous drive recommended through carrier level shifters). Never apply 5 V to any signal pin.

### 3.2 Complete 40-Pin `J6` ↔ `J41` Pinout Table

| Phys Pin (`J6`/`J41`) | HAT Net Label | Tegra X1 (`T210`) Signal / Linux Sysfs GPIO | Direction (vs Jetson) | Active Polarity | Pull-Up / Pull-Down (HAT) | Logic Voltage & Max Rating | Interface / Subsystem | Destination on HAT | Verification & Safe Bench Test |
|---:|---|---|---|---|---|---|---|---|---|
| **1** | `NC` | Carrier `3.3V` supply | Open on HAT | — | None | 3.3 V on B01 (unused) | Power | Unconnected | **CONFIRMED** (`NC` on HAT) |
| **2** | `5V_JETSON_HDR` | Carrier `5V_SYS` | Power In (if `J5` closed) | — | None | 5.0 V nom (min 4.75 V @ module; 2.5 A/pin max) | Power via `J5.2` | `J5` pins 2 & 4 | **CONFIRMED** wiring; loaded drop **UNVERIFIED**. *Test:* Leave `J5` open first; verify 0 V on `J6.2/4` with HAT powered. |
| **3** | `I2C_SDA` | `GEN2_I2C_SDA` (I2C1) | I/O (Open-Drain) | Active-low | `R9` 4.7 kΩ PU to `3V3_SENS` (+ B01 carrier PU) | 3.3 V (5 V non-tolerant) | `/dev/i2c-1` | `U4.15` (`DS3231` @ `0x68`) | **CONFIRMED**. *Test:* `sudo i2cdetect -y 1 0x68 0x68`. |
| **4** | `5V_JETSON_HDR` | Carrier `5V_SYS` | Power In (if `J5` closed) | — | None | 5.0 V nom (2.5 A/pin max) | Power via `J5.4` | `J5` pins 2 & 4 | **CONFIRMED** wiring; loaded drop **UNVERIFIED**. |
| **5** | `I2C_SCL` | `GEN2_I2C_SCL` (I2C1) | Out (Open-Drain) | Active-low | `R10` 4.7 kΩ PU to `3V3_SENS` (+ B01 carrier PU) | 3.3 V | `/dev/i2c-1` | `U4.16` (`DS3231` @ `0x68`) | **CONFIRMED**. |
| **6** | `GND` | `GND` | Ground | — | — | 0 V ref | Power Return | HAT `GND` plane | **CONFIRMED**. |
| **7** | `RTC_INT_N` | `AUD_MCLK` / NVIDIA `GPIO09` (`T210` `PBB.00`, `BCM alias 4`, Linux sysfs `216` — confirm DT/pinmux) | In (to Jetson) | **Active-Low** (open-drain) | `R8` 100 kΩ PU to `3V3_SENS` | 3.3 V | GPIO Input | `U4.3` (`~INT/SQW`) | **CONFIRMED** wiring; live pinmux **UNVERIFIED**. *Test:* Configure Jetson pin 7 as input ONLY; verify ~3.3 V idle before enabling RTC alarm. |
| **8** | `GNSS_RX_HOST_TX` | `UART2_TX` (`/dev/ttyTHS1`) | Out (Jetson TX) | Idle-High UART | Series `R4` 100 Ω | 3.3 V | UART (`38400 8N1`) | `R4` → `U1.21` (`RXD`) | **CONFIRMED**. *Test:* Stop `nvgetty.service` before connecting/sending; verify TX idle ~3.3 V. |
| **9** | `GND` | `GND` | Ground | — | — | 0 V ref | Power Return | HAT `GND` plane | **CONFIRMED**. |
| **10** | `GNSS_TX_HOST_RX` | `UART2_RX` (`/dev/ttyTHS1`) | In (Jetson RX) | Idle-High UART | Series `R3` 100 Ω | 3.3 V | UART (`38400 8N1`) | `U1.20` (`TXD`) → `R3` | **CONFIRMED**. *Test:* Read NMEA via `rtqi_hat.py gnss --raw`. |
| **11** | `GNSS_PWR_EN` | `UART2_RTS` / `BCM GPIO17` (`T210` `PG.02` / sysfs **UNVERIFIED**) | Out (when driven) | **Active-High** (`≥1.05 V` ON) | `R25` 100 kΩ PU to `3V3_SENS` (default ON) | 3.3 V | GPIO Output (optional) | `U10.3` (`TPS22917 ON`) | **CONFIRMED** wiring; off-state leakage **UNVERIFIED**. *Test:* Leave undriven (input/Hi-Z) at bring-up; verify 3.3 V on `3V3_GNSS`. Before driving LOW, place UART TX/RST in Hi-Z. |
| **12** | `IMU_PWR_EN` | `DAP4_SCLK` / `BCM GPIO18` (`T210` `PJ.07` / sysfs **UNVERIFIED**) | Out (when driven) | **Active-High** (`≥1.05 V` ON) | `R27` 100 kΩ PU to `3V3_SENS` (default ON) | 3.3 V | GPIO Output (optional) | `U11.3` (`TPS22917 ON`) | **CONFIRMED** wiring; off-state leakage **UNVERIFIED**. *Test:* Leave undriven at bring-up; verify 3.3 V on `3V3_IMU`. |
| **13** | `NC` | `SPI2_SCK` / `BCM GPIO27` | Open | — | — | — | — | Unconnected | **CONFIRMED** (`NC`). |
| **14** | `GND` | `GND` | Ground | — | — | 0 V ref | Power Return | HAT `GND` plane | **CONFIRMED**. |
| **15** | `GNSS_RST_N` | `LCD_TE` / `BCM GPIO22` (`T210` `PY.02` / sysfs **UNVERIFIED**) | Out (when driven) | **Active-Low** (≥1 ms pulse resets `U1`) | Internal PU inside `U1` | 3.3 V | GPIO Output (optional) | `U1.8` (`RESET_N`) | **CONFIRMED** wiring; Jetson boot glitch behavior **UNVERIFIED**. *Test:* Leave undriven (input/Hi-Z) initially; verify pin sits at ~3.3 V when `3V3_GNSS` is up. |
| **16** | `NC` | `SPI2_CS1` / `BCM GPIO23` | Open | — | — | — | — | Unconnected | **CONFIRMED** (`NC`). |
| **17** | `NC` | Carrier `3.3V` supply | Open on HAT | — | — | 3.3 V on B01 (unused) | Power | Unconnected | **CONFIRMED** (`NC`). |
| **18** | `NC` | `SPI2_CS0` / `BCM GPIO24` | Open | — | — | — | — | Unconnected | **CONFIRMED** (`NC`). |
| **19** | `IMU_MOSI` | `SPI1_MOSI` (`/dev/spidev0.0`) | Out | SPI Mode 3 | None on HAT | 3.3 V | SPI0 (`1–10 MHz`) | `U2.14` (`SDA/SDI`) | **CONFIRMED** (requires `Jetson-IO` pinmux). |
| **20** | `GND` | `GND` | Ground | — | — | 0 V ref | Power Return | HAT `GND` plane | **CONFIRMED**. |
| **21** | `IMU_MISO` | `SPI1_MISO` (`/dev/spidev0.0`; `BCM GPIO9` when GPIO) | In | SPI Mode 3 | None on HAT | 3.3 V | SPI0 | `U2.1` (`SDO/SA0`) | **CONFIRMED** (requires `Jetson-IO` pinmux). |
| **22** | `NC` | `SPI2_MISO` / `BCM GPIO25` | Open | — | — | — | — | Unconnected | **CONFIRMED** (`NC`). |
| **23** | `IMU_SCLK` | `SPI1_SCK` (`/dev/spidev0.0`) | Out | SPI Mode 3 (CPOL=1, CPHA=1) | None on HAT | 3.3 V | SPI0 | `U2.13` (`SCL/SPC`) | **CONFIRMED** (requires `Jetson-IO` pinmux). |
| **24** | `IMU_CS_N` | `SPI1_CS0` (`/dev/spidev0.0`) | Out | **Active-Low** | `R7` 100 kΩ PU to `3V3_IMU` | 3.3 V | SPI0 CS0 | `U2.12` (`CS`) | **CONFIRMED**. |
| **25** | `GND` | `GND` | Ground | — | — | 0 V ref | Power Return | HAT `GND` plane | **CONFIRMED**. |
| **26** | `NC` | `SPI1_CS1` (`/dev/spidev0.1`) | Open | — | — | — | — | Unconnected | **CONFIRMED** (`NC`). |
| **27** | `NC` | `I2C0_SDA` (ID EEPROM) | Open | — | — | — | — | Unconnected | **CONFIRMED** (`NC` — no HAT ID EEPROM). |
| **28** | `NC` | `I2C0_SCL` (ID EEPROM) | Open | — | — | — | — | Unconnected | **CONFIRMED** (`NC` — no HAT ID EEPROM). |
| **29** | `IMU_INT1` | `CAM_AF_EN` / `BCM GPIO5` (`T210` `PS.05` / sysfs **UNVERIFIED**) | In (to Jetson) | Configurable (Active-High default on `U2`) | None on HAT | 3.3 V | GPIO Input | `U2.4` (`INT1`), `TP3` | **CONFIRMED** wiring; sysfs **UNVERIFIED**. *Test:* Configure pin 29 as input ONLY; verify `U2` interrupt routing before enabling edge IRQ. |
| **30** | `GND` | `GND` | Ground | — | — | 0 V ref | Power Return | HAT `GND` plane | **CONFIRMED**. |
| **31** | `IMU_INT2` | `GPIO_PZ0` / `BCM GPIO6` (`T210` `PZ.00` / sysfs **UNVERIFIED**) | In (to Jetson) | Configurable (Active-High default on `U2`) | None on HAT | 3.3 V | GPIO Input | `U2.9` (`INT2`), `TP4` | **CONFIRMED** wiring; sysfs **UNVERIFIED**. *Test:* Same as pin 29. |
| **32** | `GNSS_1PPS` | `LCD_BL_PWM` / `BCM GPIO12` (`T210` `PV.00` / sysfs **UNVERIFIED**) | In (to Jetson) | **Rising-Edge** 1 Hz pulse (default) | Series `R1` 100 Ω | 3.3 V | GPIO Input / `pps-gpio` | `R1` ← `U1.3`, `TP1` | **CONFIRMED**. *Test:* Keep pin 32 in GPIO input mode; verify via `rtqi_hat.py pps`. |
| **33** | `NC` | `GPIO_PE6` / `BCM GPIO13` | Open on `Rev2_Prod` | — | — | — | — | Unconnected (`V3` uses for `J7`) | **CONFIRMED** (`NC`). |
| **34** | `GND` | `GND` | Ground | — | — | 0 V ref | Power Return | HAT `GND` plane | **CONFIRMED**. |
| **35** | `NC` | `DAP4_FS` / `BCM GPIO19` | Open | — | — | — | — | Unconnected | **CONFIRMED** (`NC`). |
| **36** | `NC` | `UART2_CTS` / `BCM GPIO16` | Open on `Rev2_Prod` | — | — | — | — | Unconnected (`V3` uses for `J7`) | **CONFIRMED** (`NC`). |
| **37** | `NC` | `SPI2_MOSI` / `BCM GPIO26` | Open on `Rev2_Prod` | — | — | — | — | Unconnected (`V3` uses for `J7`) | **CONFIRMED** (`NC`). |
| **38** | `NC` | `DAP4_DIN` / `BCM GPIO20` | Open | — | — | — | — | Unconnected | **CONFIRMED** (`NC`). |
| **39** | `GND` | `GND` | Ground | — | — | 0 V ref | Power Return | HAT `GND` plane | **CONFIRMED**. |
| **40** | `NC` | `DAP4_DOUT` / `BCM GPIO21` | Open | — | — | — | — | Unconnected | **CONFIRMED** (`NC`). |

> **Level Shifter Note:** P3449 B01 already includes carrier-side bidirectional voltage translation (`1.8 V` SoC ↔ `3.3 V` `J41` header via TI TXB0108 / open-drain MOSFETs on I²C). Because `RTQI_Jetson_HAT` operates all `J6` signals at **3.3 V**, no additional external level shifter is needed. However, TI TXB0108 auto-direction shifters on B01 have weak drive (~20 µA holding / ~1–2 mA dynamic) and do not tolerate strong external pull-downs (<50 kΩ) or long unbuffered cables. All HAT pull-ups (`R7`, `R8`, `R25`, `R27` = 100 kΩ; `R9`, `R10` = 4.7 kΩ on dedicated I²C1 MOSFET-translated pins) are compatible.

---

## 4. Hardware Connection Plan & Matrix (Section 4.3)

### 4.1 Complete System Connection Matrix

| Source Subsystem | Source Pin / Port | Destination Subsystem | Destination Pin / Port | Signal / Power Function | Voltage / Logic | Verification Status |
|---|---|---|---|---|---|---|
| Camera (`EXT-CAM-01`) | USB-A plug (or CSI-2 ribbon) | Jetson Nano B01 | USB 3.0 Type-A port (or `J13`/`J49` CSI) | Video frame stream (`UVC` `/dev/video*` **PROBABLE**) | 5 V USB / MIPI | **UNVERIFIED / MISSING** (model & cable TBD) |
| GNSS Antenna (`EXT-ANT-01`) | U.FL / SMA-to-U.FL pigtail | `RTQI_Jetson_HAT` | `J1` (`RF_ANT` center, `GND` shield) | L1/L5 RF + DC LNA bias (`VCC_RF` via `R2`/`L1`) | 50 Ω RF + ~3.3 V DC bias | **UNVERIFIED / MISSING** (antenna model TBD) |
| DC Battery / Vehicle PSU | `XT30` female | `RTQI_Jetson_HAT` | `J3` (`P`=`VBATT_IN`, `N`=`GND`) | Primary DC input (>11.4 V to 28 V) | 11.4–28 V DC | **CONFIRMED** HAT input; PSU **UNVERIFIED** |
| USB-C PD Source | USB-C cable | `RTQI_Jetson_HAT` | `J4` (`VBUS`, `CC1`, `CC2`, `GND`) | 15 V PD power-only input (no data) | 15 V DC negotiated | **CONFIRMED** HAT input; PD bank **UNVERIFIED** |
| Jetson Power Supply | Regulated 5 V barrel (`4 A`) | Jetson Nano B01 | `J25` barrel jack (`J48` jumper fitted) | Independent Jetson power (bring-up default) | 5.0 V DC (≥4.75 V) | **CONFIRMED** carrier path; PSU **UNVERIFIED** |
| `RTQI_Jetson_HAT` `5V_SYS` | `J5` pins 1, 3 | `RTQI_Jetson_HAT` `5V_JETSON_HDR` | `J5` pins 2, 4 → `J6.2, J6.4` | Optional single-supply Jetson feed | 5.0 V DC | **CONFIRMED** PCB route; **LEAVE OPEN** until qualified |
| `RTQI_Jetson_HAT` | `J6` (40-pin bottom receptacle) | Jetson Nano B01 | `J41` (40-pin header) | I²C1, SPI0, UART2, 1PPS, INTs, PWR_EN, RST_N, GND | 3.3 V logic / GND | **CONFIRMED** pinout; bench stack **UNVERIFIED** |
| `U2` (`ISM330DHCX`) | `SCx` (3), `SDx` (2) | `U3` (`IIS2MDC`) | `SCL` (1), `SDA` (4) | Private sensor-hub I²C (`0x1E`) | 3.3 V (`3V3_IMU`) | **CONFIRMED** internal PCB trace |
| `BT1` (`3034TR`) | `BT1_POS` (pin 2), `GND` (pin 1) | `U4` (`VBAT`), `U1` (`V_BCKP`) | `U4.14` direct; `U1.22` via `R11`+`D3` | RTC & GNSS hot-start backup | ~3.0 V CR2032 | **CONFIRMED** PCB route; cell fitted **UNVERIFIED** |

### 4.2 Pre-Power-On Inspection Checklist (Mandatory Before First Power)

1. **Board Identity Check:** Visually confirm PCB silkscreen reads `RTQI_Jetson_HAT` **`Rev2_Prod`** (NOT `V3` 2-layer). Confirm `U1` (`NEO-F10N`), `U2`, `U3`, `U4`, `U6`, `U8` are present and free of solder bridges.
2. **Jumper Check (`J5` & `J2`):** Remove **both** shunts from `J5` (`5V SEL`). Verify continuity meter shows **OPEN** between `J5` pins 1–2 and 3–4 (`5V_SYS` isolated from `5V_JETSON_HDR`). Verify `J2` (`GNSS_SAFEBOOT_N`) is **OPEN**.
3. **Unmated Continuity Check:** With HAT off the Jetson, measure resistance between `J6` pin 6 (`GND`) and: `TP5` (`V_BUS`), `TP7` (`5V_SYS`), `TP8` (`3V3_SENS`), `J6` pins 2/4 (`5V_JETSON_HDR`), and `J3` `P` (`VBATT_IN`). Confirm no dead shorts.
4. **Input Polarity Check:** Verify `J3` mating cable polarity (`P` = positive, `N` = negative). Do NOT connect both `J3` and `J4` simultaneously during initial bring-up.
5. **Standalone HAT Power-Up:** Connect current-limited bench supply (12.5 V, 1.0 A limit) to `J3` OR a verified 15 V USB-C PD supply to `J4`. Confirm LEDs `D7` (`5V_SYS`, green) and `D8` (`3V3_SENS`, green) illuminate (`D9` orange if using 15 V PD on `J4`). Probe `TP5` (~12.5 V / ~15 V), `TP7` (~5.00 V ±2%), `TP8` (~3.30 V ±2%), and confirm **0 V** on `J6` pins 2 & 4 (`J5` open).
6. **Power-Down & Mechanical Dry-Fit:** Power off both HAT and Jetson completely. Verify `J6` pin 1 (square pad near `J5`) aligns with `J41` pin 1 on Jetson B01. Confirm brass/nylon standoff height (`M2.5` in 2.743 mm holes) prevents bottom `J6` or SMD parts from fouling B01 heatsink/components. Mate firmly and evenly.
7. **Dual-Supply Bring-Up:** With `J5` still open, power Jetson via `J25` (5 V/4 A) and HAT via `J3`/`J4` simultaneously so neither board back-feeds an unpowered peer through `J41` I/O lines.

---

## 5. Discovery Output Summary (Section 4.4)

### 5.1 Hardware Compatibility Report
- **Electrical Compatibility (`Rev2_Prod` ↔ Jetson Nano B01 `J41`):** **COMPATIBLE** on all routed pins (I²C1 `3/5`, UART2 `8/10`, SPI0 `19/21/23/24`, 3.3 V GPIOs `7/11/12/15/29/31/32`, 5 V `2/4`, GND `6/9/14/20/25/30/34/39`).
- **Software Compatibility (`JetPack 4.6.6` / `L4T R32.7.6`):** Python 3.6.9 + `spidev==3.6`, `smbus2==0.4.3`, `pyserial==3.5`, `Jetson.GPIO` are compatible. `Jetson-IO` must be run to enable SPI0 (`pins 19,21,23,24`) and `nvgetty.service` must be stopped/disabled to free `/dev/ttyTHS1`.
- **Power Compatibility:** Jetson Nano B01 (`5V/4A` peak under GPU+camera) **cannot** run from a 5 V USB-A bank via HAT `J4` (buck UVLO is ~11.38 V). Powering Jetson via HAT `J5` requires a qualified 15 V USB-C PD source (e.g., ≥30 W) or 3S+ Li-ion/12–24 V DC source AND thermal/sag qualification first.

### 5.2 Missing Hardware Information List
1. **Camera:** Make/model, interface (USB UVC vs MIPI CSI-2), native resolution/FPS, FOV, shutter type, mounting height/angle, and calibration intrinsics (`K`, `dist_coeffs`).
2. **GNSS Antenna:** Exact L1/L5 active/passive model, LNA gain, bias current, cable loss, and vehicle roof/dash mounting location.
3. **Power Supply / Battery:** Exact power bank model (`PB2030IN` 15 V PD vs `PB200LZM` 5 V-only), 3S pack/BMS/vehicle DC-DC specs, and whether `J5` single-supply mode will be used in deployment.
4. **Physical Jetson Unit Details:** microSD/eMMC capacity and endurance grade, installed JetPack/L4T version, serial/MAC, active cooling fan (`J15` PWM fan), and enclosure IP rating.
5. **Coin Cell:** Whether a 3 V CR2032 is installed in `BT1` (needed for DS3231 backup and `U1` warm start; DS3231 datasheet requires `VBAT` grounded if permanently omitted).
6. **Central Server & Network Hardware:** Local server CPU/RAM/disk spec and edge-to-server transport (Ethernet, Wi-Fi AP, or 4G/5G LTE cellular modem).

### 5.3 Hardware Risk Register

| Risk ID | Severity | Description | Mitigation / Verification Action |
|---|---|---|---|
| `HRISK-01` | **High** | **`J5` Direct Rail Join:** Bridging `J5` joins `5V_SYS` directly to Jetson 5 V without secondary ideal diode or current limiter; plugging `J25`/`J28` simultaneously causes back-feed/damage. | Keep `J5` open during bench bring-up. Enforce physical lockout/tag on `J25`/`J28` if `J5` is ever bridged after load qualification. |
| `HRISK-02` | **High** | **Partial Power-Down Signal Leakage:** Shared 3.3 V UART/SPI/reset/interrupt lines have no `Ioff` isolation buffers; powering only Jetson or only HAT back-feeds unpowered ICs through ESD diodes. | Keep both boards powered together during normal testing. Put UART TX, SPI, and `GNSS_RST_N` in Hi-Z before asserting `GNSS_PWR_EN`/`IMU_PWR_EN` low. |
| `HRISK-03` | **High** | **Buck UVLO vs 3S Pack Sag (~11.38 V):** `R12`/`R13` set rising UVLO to ~11.38 V (10.77–11.81 V IC tolerance). A partially discharged 3S pack (<11.4 V) will fail to restart `U6`. | Use ≥12.5 V bench supply, 4S Li-ion/12–24 V vehicle DC-DC, or verified 15 V USB-C PD (`PB2030IN` or better). Test cold-start at minimum battery voltage. |
| `HRISK-04` | **Medium** | **USB-C Insertion Inrush:** `Q2` body diode charges 67 µF `V_BUS` bulk capacitance before `CH224K` PD negotiation completes. | Scope `TP9` and `TP5` during hot-plug with target PD cables and power banks. |
| `HRISK-05` | **Medium** | **Thermal & Voltage Drop on `5V_SYS`:** `L2` (46 mΩ) dissipates ~1.15 W at 5 A; narrow 25 mil trace segments on `5V_SYS` may droop below Jetson's 4.75 V minimum during GPU spikes. | Measure `J6.2/4` under peak CUDA/TensorRT + USB camera load with oscilloscope before approving `J5` bridging. |
| `HRISK-06` | **Medium** | **J1 Antenna Bias Short / Unverified RF:** `VCC_RF` bias has only `R2` (10 Ω) series limiting and no external supervisor. A passive DC-shorted antenna will overload `3V3_GNSS`. | Confirm antenna has DC-blocked/active LNA input before connecting to `J1`. Measure `3V3_GNSS` current. |
| `HRISK-07` | **Medium** | **Magnetometer Interference & `U1` Suffix Mismatch:** Switching buck `L2` and high-current wiring distort `U3` heading; BOM specifies `NEO-F10N-01B` on `-00B` footprint. | Confirm module silkscreen/firmware via UBX-MON-VER; calibrate `U3` in final vehicle enclosure. |
| `HRISK-08` | **Low** | **Jetson Nano JetPack 4.6.6 EOL:** NVIDIA ended feature support for original Jetson Nano at JetPack 4.6.6 (Python 3.6.9). | Pin Python 3.6-compatible dependencies (`SPEC.md` §3.1) and avoid Python 3.7+ syntax/APIs in `edge/`. |

### 5.4 Questions Requiring User Confirmation

1. **Camera Selection & Geometry:** What exact camera (model, USB UVC vs MIPI CSI-2, resolution/FPS, lens FOV) will be mounted, and at what height/angle on the test vehicle?
2. **Power Architecture:** Will deployment power Jetson and HAT independently, or power the Jetson from the HAT via `J5`? Which exact power bank (`PB2030IN` vs `PB200LZM`) or vehicle 12 V/battery pack is on hand?
3. **GNSS Antenna & Coin Cell:** What exact L1/L5 antenna model is available for `J1`, and is a CR2032 cell installed in `BT1`?
4. **Jetson Storage & Network:** What is the microSD/eMMC capacity on the Jetson Nano B01, and what wireless/cellular link (Wi-Fi AP, 4G LTE USB dongle, or offline dock-sync via Ethernet) will connect the vehicle to the Central Local Server?
5. **Central Server Target:** Will the Central Local Server run on a dedicated mini-PC/workstation (Option A) or co-hosted on the Jetson for single-device bench demos (Option B)?
