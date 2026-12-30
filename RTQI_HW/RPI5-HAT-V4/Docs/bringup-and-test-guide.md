# Bring-Up & 14 Essential Test Pads Guide — RTQI RPi5 HAT V4

**Revision:** `V4.0` · **100% Routed** (`44/44` nets, `513` segments, `139` vias, `21/21 PASS`) · **Visual Reference:** [3D Top](../Previews/RTQI_RPi5_V4_3D_Top.png) · [3D Close-Up](../Previews/RTQI_RPi5_V4_3D_CloseUp.png) · [Pinout & 14-TP Card](../Previews/RTQI_RPi5_V4_Pinout_And_TestPoints.png) · [Side Stack Clearance](../Previews/RTQI_RPi5_V4_3D_Side_Clearance.png)

> [!CAUTION]
> **First Bring-Up Safety Rule:** Keep **`JP1` OPEN** on first power-up! Never plug RPi5 USB-C PD while `JP1` shunts are installed (**Mode B**). Always verify `TP5` (`5V1`) = **`5.10 V ± 0.06 V`** standalone before closing `JP1` onto the Raspberry Pi 5.

## 1. Power-Source Selector Truth Table (`JP1` — 2×2 Parallel 6 A Header)

| Mode | `JP1` (2×2 Shunts) | `J1` Battery (11–24 V DC) | RPi5 USB-C PD | What Happens |
| --- | --- | --- | --- | --- |
| **Mode A — Bench / Bring-Up Default** | **OPEN** (no shunts) | OFF *(or test buck standalone)* | **ON** (5.1 V / 5 A PD) | RPi5 5 V → `F2` → `5V_RPI_HDR` → `U3 AP2112K-3.3` → `3V3` → GNSS + IMU |
| **Mode B — Field / Vehicle Battery** | **CLOSED** (both shunts!) | **ON** (11–24 V DC) | **DISCONNECTED!** | `J1` → `F1` → `Q1` → `AP64501` `5.10 V/5 A` → `JP1` → RPi5 + `U3` |

*Note: Single unified `GND` plane — no `JP2` ground-link jumper needed.*

## 2. All 14 Essential Labeled SMD Test Pads (`1.5 mm` Diameter)

| Ref | Silk Label | Net | Expected Value | Purpose |
| --- | --- | --- | --- | --- |
| `TP1` | `VIN` | `VIN_RAW` | 11.0–24.0 V | Raw green terminal `J1` input |
| `TP2` | `VFUS` | `VIN_FUSED` | 11.0–24.0 V | Post-`F1` (6.3 A Slo-Blo) & `D1` TVS |
| `TP3` | `VPRO` | `VIN_PROT` | 11.0–24.0 V | Post-`Q1` (`AOD409` P-MOSFET) |
| `TP4` | `SW5` | `SW_5V` | 570 kHz square wave | `AP64501` switch-node ringing check |
| `TP5` | `5V1` | `5V1_BUCK` | **`5.10 V ± 0.06 V`** | `AP64501` regulated output |
| `TP6` | `5RPI` | `5V_RPI_HDR` | **`5.10 V`** (M-A or M-B) | Common 5 V rail feeding RPi5 / `U3` |
| `TP7` | `3V3` | `3V3` | **`3.30 V ± 0.07 V`** | `AP2112K-3.3` LDO output |
| `TP8` | `GND1` | `GND` | 0 V ref | Sensor-zone ground probe clip |
| `TP9` | `GND2` | `GND` | 0 V ref | Power-zone ground probe clip |
| `TP10` | `TX` | `GNSS_TX` | 3.3 V UART NMEA/UBX | `NEO-F10N` → `R_S2` → RP1 RX |
| `TP11` | `RX` | `GNSS_RX` | 3.3 V UART | RP1 TX → `R_S1` → `NEO-F10N` |
| `TP12` | `1PPS` | `GNSS_1PPS` | 1 Hz rising-edge TTL | Unloaded timing pulse (check w/ scope) |
| `TP13` | `SCLK` | `IMU_SCLK` | SPI0 clock (up to 10 MHz) | `ISM330DHCX` SPI clock |
| `TP14` | `CS` | `IMU_CS_N` | Active-low chip select | `100 kΩ` pulled high at boot |

## 3. Step-by-Step Bring-Up Checklist
1. **Unpowered Continuity:** Confirm `> 10 kΩ` between `VIN_RAW ↔ GND`, `5V1 ↔ GND`, `5RPI ↔ GND`, and `3V3 ↔ GND`.
2. **Standalone Buck Check (`JP1` OPEN, RPi5 unmated):** Apply current-limited **12.0 V / 0.5 A** to `J1` (`+` Pin 1, `–` Pin 2). Confirm green `D_VIN` and `D_5PG` LEDs light, `TP3 ≈ 12.0 V`, and `TP5 = 5.10 V ± 0.06 V`. Sweep `11.0 V → 24.0 V`; verify steady regulation.
3. **Optional Reverse-Polarity Check:** At `50 mA` limit, apply `-12 V` to `J1`. Confirm `0 mA` draw, `TP1 = -12 V`, `TP3 = 0 V` (`AOD409` blocking cleanly).
4. **Mode A Check (RPi5 USB-C):** Keep `JP1` OPEN, disconnect `J1`, mount HAT with **4× 20 mm M2.5 standoffs** (no overhang wing or Kapton film needed!), power RPi5 USB-C. Confirm orange `D_3V` ON, `TP7 = 3.30 V`, `/dev/ttyAMA0`, `/dev/spidev0.0`, `/dev/pps0` active per [config_txt_snippet.txt](../Outputs/Config/config_txt_snippet.txt).
5. **Mode B Check (Battery Powers RPi5):** Power down, **unplug RPi5 USB-C**, install **both** `JP1` shunts, apply 11–24 V to `J1`. Confirm clean boot and `vcgencmd get_throttled` → `0x0`.

*Note: Superseded draft `bringup-and-testpoints-guide.md` (`JP1 2×3` / `12` test pads / `ATGM336H` / `LSM6DS3TR-C`) was removed — this document is the single authoritative V4 bring-up guide.*
