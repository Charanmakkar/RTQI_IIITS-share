# RTQI Jetson HAT hardware review

The RTQI HAT is an Altium design for the NVIDIA Jetson Nano 4 GB Developer Kit with the B01 carrier. It gives the Jetson a six-axis accelerometer and gyroscope over SPI, a three-axis magnetometer behind the IMU’s sensor hub, a battery-backed real-time clock over I²C, and a dual-band GNSS receiver over UART with a separate time-pulse output. The HAT also has an optional path to supply the Jetson’s 5 V header rail.

For first bring-up, leave both J5 shunts open, power the Jetson through its normal carrier input, and power the HAT separately with a compatible 15 V USB-C PD source or a regulated, current-limited bench supply set to about 12.5 V at J3. Verify the HAT rails before mating it to the Jetson. The buck needs about **11.38 V on `V_BUS` to start**, so a 3S pack can have usable charge left and still fail to restart the board. A USB-C source that stays at 5 V cannot start the buck. See [Jetson setup and Python examples](jetson-bringup.md).

## Scope and evidence

The review covers `Rev2_Prod` at repository revision `2f30270`, using the exported schematic plus the native PCB’s component, pad, net, track and stack data. The schematic and PCB are the authority for connectivity. The production variant and production BOM govern assembly changes. The circuit behavior below comes from the design and manufacturer documentation. Rail limits under Jetson load, RF impedance, thermal performance, and software behavior on physical hardware still require bench verification.

| Repository evidence | What it establishes |
| --- | --- |
| [Schematic PDF](../Jetson_HAT/Project%20Outputs%20for%20RTQI_Jetson_HAT/RTQI_Jetson_HAT.pdf) and [Altium schematic](../Jetson_HAT/RTQI_Jetson_HAT.SchDoc) | Circuit functions, component values, net names and schematic connector numbering |
| [Altium PCB](../Jetson_HAT/RTQI_Jetson_HAT.PcbDoc) | Routed pad-to-net assignments, geometric orientation, layers and footprints |
| [Project variant](../Jetson_HAT/RTQI_Jetson_HAT.PrjPcb#L137) and [production BOM](../Jetson_HAT/Project%20Outputs%20for%20RTQI_Jetson_HAT/RTQI_Jetson_HAT.xlsx) | `Rev2_Prod` omits the R26/R28 rail bypass links and the TP1–TP9 assembly placements. The test-point copper footprints remain in the PCB. |
| [Production pick-and-place](../Jetson_HAT/Project%20Outputs%20for%20RTQI_Jetson_HAT/Pick%20Place/Pick%20Place%20for%20RTQI_Jetson_HAT%28Rev2_Prod%29.csv) and [DRC export](../Jetson_HAT/Project%20Outputs%20for%20RTQI_Jetson_HAT/Design%20Rule%20Check%20-%20RTQI_Jetson_HAT.drc) | J6 is assembled on the bottom. The committed DRC reports zero violations for the configured rules on 17 December 2026. |

The PCB has 103 designators. The production BOM, SimpleBOM CSV and pick-and-place agree on the 92 placements. The 11 PCB-only designators match the variant omissions. The pick-and-place header still records the earlier revision `0df4e08`.

## Review findings

| Priority | Finding | Verification or action |
| --- | --- | --- |
| High | J5 directly joins the HAT buck output to the Jetson’s 5 V rail. There is no second ideal diode or current limiter between the joined rails. | Use both shunts open when the HAT and Jetson have separate supplies. Install both shunts only when intentionally supplying the Jetson from the validated HAT 5 V rail and its other power inputs are disconnected. |
| High | The 3S input has an estimated buck start threshold of 11.38 V on `V_BUS`. Running cutoff depends on the actual buck threshold and load. | Sweep the input up and down under representative load. Validate pack sag and restart behavior. Use a protected 3S pack with cell-level protection and a suitable external charger. |
| High | J4 needs a PD source that supplies an adequate 15 V contract. The buck's 5 A device rating does not establish the current available at the Jetson header. | Verify negotiated voltage and source current rating. Measure loaded J6 voltage, startup sag, and heating of the buck, inductor, copper transitions, shunts and header before relying on HAT power for the Jetson. |
| Medium | On USB-C insertion, Q2's forward body diode can charge the nominal 67 µF bulk capacitance on `V_BUS` before a PD contract. | Check plug-in current, VBUS droop and negotiation repeatability with `V_BUS` initially discharged and with the intended supplies and cables. [TI LM74700-Q1 datasheet, startup inrush](https://www.ti.com/lit/ds/symlink/lm74700-q1.pdf#page=17) |
| High | The switched sensor interfaces are wired directly to Jetson pins. Host outputs or pull-ups can feed an unpowered sensor, and an active HAT can present signals to an unpowered Jetson. | Keep the sensor rails on for ordinary use. Establish safe pin states and verify off-state leakage before testing independent rail shutdown or power sequencing. Disable UART console output, and place the UART TX, reset and SPI outputs in the appropriate high-impedance state before switching their respective sensor rails off. |
| Medium | J1 carries DC antenna bias on its center conductor. Its LNA supply path lacks a separate antenna supervisor and has only R2 as the external series limiter. | Use a compatible antenna or DC block. Verify antenna current and GNSS supply behavior with the intended cable. Avoid a DC short at the connector. |
| Medium | The assembled GNSS ordering name is `NEO-F10N-01B`, while the library and footprint names carry `-00B`. | Match the purchased module’s full ordering suffix and firmware capabilities to the u-blox documentation. Confirm GNSS output, fix acquisition and time pulse on the fitted unit. |
| Medium | Board-level offsets and switching-load effects can affect magnetic heading. | Compare magnetic readings with the final mechanics, current-carrying leads and representative loads installed. Calibrate offsets, scale and sensor-axis alignment before deriving heading. |

## J6 Jetson header pinout

These are **physical 40-pin positions**. Directions are relative to the Jetson, with `I/O` for bidirectional lines. The design uses nominal 3.3 V logic at the signals in the table. The 5 V and ground rows are power connections.

J6 is the bottom-mounted Samtec `ESQ-120-44-G-D` receptacle. Looking through the board from the **component side**, with the large notch above and the PCB’s positive X direction to the right, pin 1 is the square pad near the lower end of J6, toward J5. Its center is about `(116.662, 47.269)` mm in the Altium PCB coordinate system. Odd pins occupy the right, outside column. Even pins occupy the left, inside column. Pin 2 is at `(114.122, 47.269)` mm and rows increase upward at 2.54 mm pitch. A view from the mating side mirrors the columns. Match physical pin 1 on both boards and check clearance before mating them. [NVIDIA Nano Developer Kit setup](https://developer.nvidia.com/embedded/learn/get-started-jetson-nano-devkit)

| Pin | HAT net and role | Pin | HAT net and role |
| ---: | --- | ---: | --- |
| 1 | NC | 2 | `5V_JETSON_HDR` via J5 |
| 3 | `I2C_SDA` · I/O · U4 RTC | 4 | `5V_JETSON_HDR` via J5 |
| 5 | `I2C_SCL` · out · U4 RTC clock | 6 | GND |
| 7 | `RTC_INT_N` · in · open-drain RTC alarm or square wave | 8 | `GNSS_RX_HOST_TX` · out · Jetson TX to U1 RX |
| 9 | GND | 10 | `GNSS_TX_HOST_RX` · in · U1 TX to Jetson RX |
| 11 | `GNSS_PWR_EN` · out when used · active-high U10 enable | 12 | `IMU_PWR_EN` · out when used · active-high U11 enable |
| 13 | NC | 14 | GND |
| 15 | `GNSS_RST_N` · out when used · active-low U1 reset | 16 | NC |
| 17 | NC | 18 | NC |
| 19 | `IMU_MOSI` · out · SPI data to U2 | 20 | GND |
| 21 | `IMU_MISO` · in · SPI data from U2 | 22 | NC |
| 23 | `IMU_SCLK` · out · SPI clock | 24 | `IMU_CS_N` · out · active-low SPI chip select |
| 25 | GND | 26 | NC |
| 27 | NC | 28 | NC |
| 29 | `IMU_INT1` · in · programmable U2 interrupt | 30 | GND |
| 31 | `IMU_INT2` · in · programmable U2 interrupt | 32 | `GNSS_1PPS` · in · U1 TIMEPULSE |
| 33 | NC | 34 | GND |
| 35 | NC | 36 | NC |
| 37 | NC | 38 | NC |
| 39 | GND | 40 | NC |

`NC` means the physical connector position has no HAT net. The usual Jetson 3.3 V supply positions 1 and 17 are open on the HAT. Pins 27 and 28 are also open, so the HAT provides no identification EEPROM path on those pins.

### Other connectors and test points

| Ref. | Connector and pin assignments | Handling |
| --- | --- | --- |
| J1 | U.FL, pin 1 `RF_ANT`, pins 2/3 GND | Center conductor carries L1/L5 RF and DC bias from `VCC_RF`. |
| J2 | 1 `GNSS_SAFEBOOT_N`, 2 GND | Leave open for normal startup. Pin 1 is toward the notch end in the stated component-side orientation. The module internally couples SAFEBOOT_N to TIMEPULSE through 1 kΩ. Follow the u-blox service procedure when using this jumper. |
| J3 | XT30, `P` is `VBATT_IN`, `N` is GND | `P` is the square, lower pad in the stated view. Check mating cable polarity against P and N. |
| J4 | USB-C, VBUS pairs `A4/B9` and `B4/A9` to `USBC_IN`, A5 CC1, B5 CC2, GND pairs `A1/B12` and `B1/A12` and the shell to GND | USB-C PD power input. Connector D+, D− and SBU pins are open on the HAT. |
| J5 | `5V SEL`, pins 1/3 `5V_SYS`, pins 2/4 `5V_JETSON_HDR` | From the component side, the lower row is 1 outside and 2 inboard. The upper row is 3 outside and 4 inboard. Fit **both** across-row shunts 1–2 and 3–4 for HAT-supplied Jetson power, as marked on the silkscreen. A same-column shunt does not join the rails. |
| BT1 | Keystone `3034TR`, pad 2 `BT1_POS`, pad 1 GND | Accepts a compatible 20 mm cell, such as a 3 V CR2032. Match the holder’s positive contact and PCB markings. [Keystone holder catalog](https://www.keystone-europe.com/wp-content/uploads/2025/08/battery-clips-contacts-holders.pdf) |

| Point | Net | Use |
| --- | --- | --- |
| TP1 | `GNSS_1PPS` | U1 time pulse after R1, also on J6 pin 32 |
| TP2 | U1 `EXTINT` (`NetTP2_1`) | GNSS external interrupt or time-mark input, accessible at this pad |
| TP3, TP4 | `IMU_INT1`, `IMU_INT2` | U2 interrupts, also on J6 pins 29 and 31 |
| TP5 | `V_BUS` | Common protected input to U6 |
| TP6 | `PG_5V` | U6 open-drain power-good with R16 pull-up to `3V3_SENS` |
| TP7 | `5V_SYS` | U6 output, HAT side of J5 |
| TP8 | `3V3_SENS` | U7 output and source for both switched sensor rails |
| TP9 | `USBC_FUSED` | Post-F2 USB-C voltage, before Q2. Use a separate ground reference. |

## Circuit analysis

### Input protection, supply selection and regulation

```mermaid
flowchart LR
    B["J3 XT30"] --> F1["F1 5 A and D4 TVS"] --> Q1["U5 with Q1"] --> VBUS["V_BUS"]
    C["J4 USB-C"] --> F2["F2 5 A and D10 TVS"] --> Q2["U9 with Q2"] --> VBUS
    PD["U8 CH224K requests 15 V"] --- C
    VBUS --> U6["U6 LM76005 buck"] --> SYS["5V_SYS"]
    SYS --> J5["J5 5V SEL"] --> J6["J6 pins 2 and 4"]
    SYS --> U7["U7 TPS7A2033 LDO"] --> S["3V3_SENS"]
    S --> U4["U4 RTC"]
    S --> U10["U10 load switch"] --> U1["3V3_GNSS to U1"]
    S --> U11["U11 load switch"] --> U23["3V3_IMU to U2 and U3"]
```

- **J3 path.** F1 is a 5 A fuse. D4 is a bidirectional 28 V standoff TVS across the fused input. U5 `LM74700-Q1` drives Q1 `SQJA60EP` as an ideal diode from `V_FUSED` to `V_BUS`. The MOSFET stage provides reverse-current blocking and battery reverse-polarity protection for the downstream rail. [TI LM74700-Q1 datasheet](https://www.ti.com/lit/ds/symlink/lm74700-q1.pdf)
- **J4 path.** F2 and D10 provide corresponding fuse and transient protection. U9 and Q2 form the second ideal-diode path. U8 `CH224K` negotiates over CC1/CC2, with R22 of 1 kΩ feeding VDD, C27 of 1 µF decoupling it, R23 of 10 kΩ connecting the VBUS sense pin, and R24 of 56 kΩ on CFG1 selecting a 15 V request. U8’s DP and DM pins are tied to each other on `NetU8_4`, and J4’s data pins are open. The `PD_PG_N` output drives orange D9 through R21 when asserted low. Check TP9 for the actual negotiated voltage. At a nominal 3.3 V internal VDD, R22 dissipates about 137 mW at 15 V. Changing the PD request to 20 V would raise this estimate to 279 mW, exceeding R22’s 250 mW nominal rating. [WCH CH224DS1 Rev 2.1](https://datasheet.lcsc.com/datasheet/pdf/4f12eebccb4eda2c0038806df0155265.pdf?productCode=C970725)
- **Input ORing.** The two ideal-diode paths feed a common `V_BUS`. The higher available input normally supplies the load, so a negotiated 15 V USB-C source normally takes over from a 3S pack. There is no fixed priority controller or battery charging circuit. Validate switchover under load if the application depends on uninterrupted power. [TI LM74700-Q1 datasheet](https://www.ti.com/lit/ds/symlink/lm74700-q1.pdf)
- **5 V buck.** U6 `LM76005` switches through L2, 6.8 µH. C14–C17 bypass `V_BUS`. C21–C23 provide three nominal 47 µF output capacitors, with less effective capacitance under DC bias. C19 is the 470 nF bootstrap capacitor, C18 bypasses the internal regulator, C20 bypasses BIAS, and C24 is the 47 pF feed-forward capacitor across R14. R14/R15 are 95.3 kΩ/24 kΩ, giving `1.006 × (1 + 95.3 / 24) ≈ 5.00 V` using TI’s typical feedback reference. Open RT and SS/TRK mean internal defaults of 400 kHz and 6.3 ms soft start. Grounded SYNC/MODE selects the light-load DCM/PFM behavior. D7 indicates `5V_SYS`. [TI LM76005 datasheet](https://www.ti.com/lit/ds/symlink/lm76005.pdf)
- **Battery restart threshold.** R12 of 845 kΩ and R13 of 100 kΩ divide `V_BUS` into U6 EN. Ignoring leakage, resistor tolerance and upstream voltage drops, TI’s 1.204 V typical rising threshold gives `1.204 × 9.45 = 11.38 V`. The rising range from the IC threshold limits alone is approximately 10.77–11.81 V. TI’s electrical table implies about 9.96 V falling from its 150 mV typical hysteresis, while its design example gives a threshold that would imply about 9.36 V with these resistors. Measure the actual running cutoff under load. A 3S BMS remains responsible for cell-level cutoff and balancing. [TI LM76005 datasheet](https://www.ti.com/lit/ds/symlink/lm76005.pdf)
- **3.3 V rail and gates.** U7 `TPS7A2033` derives `3V3_SENS` from `5V_SYS` and is rated for up to 300 mA subject to thermals. C25/C26 are 1 µF/2.2 µF input and output capacitors. D8 indicates the LDO rail. U10 and U11 are active-high `TPS22917` load switches. R25/R27 pull their respective enables up to `3V3_SENS` through 100 kΩ, so the design defaults to both switches on with the corresponding Jetson pins undriven. The 1 nF CT capacitors C32/C35 set the output rise, and QOD is tied to VOUT for discharge when off. R26/R28 are unpopulated 0 Ω bypass options. [TI TPS7A20](https://www.ti.com/product/TPS7A20) and [TI TPS22917 datasheet](https://www.ti.com/lit/ds/symlink/tps22917.pdf)

### U2 ISM330DHCX accelerometer and gyroscope

U2 VDD and VDDIO use `3V3_IMU`, with C5/C6 of 100 nF and C7 of 10 µF. The primary host connection is 4-wire SPI. U2 pin 13 is SCLK, pin 14 is MOSI, pin 1 is MISO, and pin 12 is active-low CS with R7 of 100 kΩ to `3V3_IMU`. Pins 4 and 9 reach J6 and TP3/TP4 as INT1 and INT2. Auxiliary OIS pins 10 and 11 are open. The SPI identity is `WHO_AM_I = 0x6B` at register `0x0F`. A normal read can start with polling, then use an interrupt after the specific data-ready route and electrical mode are configured. This device provides acceleration and angular velocity. Orientation requires estimating it from those readings and, where applicable, a calibrated magnetic reference. [ST ISM330DHCX datasheet](https://www.st.com/resource/en/datasheet/ism330dhcx.pdf)

### U3 IIS2MDC magnetometer

U2’s SCx/SDx pins 3/2 serve as the sensor-hub I²C master on `SHUB_SCL`/`SHUB_SDA`. R5/R6 pull the two lines up to `3V3_IMU` through 4.7 kΩ. U3’s CS is tied high for I²C, U3 VDD and VDDIO share `3V3_IMU`, and C8 of 220 nF connects its C1 pin to ground. U3 DRDY has no routed connection. U3 uses 7-bit address `0x1E` and returns `0x40` from `WHO_AM_I` at register `0x4F`. The Jetson configures sensor-hub transactions through U2 SPI and reads their results back through U2. Only U4 is routed to the Jetson I²C bus. [ST ISM330DHCX sensor-hub application note](https://www.st.com/resource/en/application_note/an5398-ism330dhcx-alwayson-3d-accelerometer-and-3d-gyroscope-with-digital-output-for-industrial-applications-stmicroelectronics.pdf#page=62) and [ST IIS2MDC datasheet](https://www.st.com/resource/en/datasheet/iis2mdc.pdf)

### U4 DS3231 RTC and shared backup source

U4 VCC connects to `3V3_SENS` and C11 provides 100 nF local decoupling. R9/R10 are 4.7 kΩ pull-ups on SDA/SCL. R8 is a 100 kΩ pull-up to `3V3_SENS` on the open-drain `RTC_INT_N` output. The DS3231 uses 7-bit address `0x68` and supplies clock/calendar registers, two alarms and an internal temperature reading. Use the oscillator-stop flag to determine whether RTC contents should be trusted after loss of power. The `32kHz` and `RST` pins are open, and pins 5–12 are grounded as specified. The coin cell connects directly to U4 VBAT. For a battery-free build, the DS3231 datasheet specifies a ground connection at the unused VBAT pin. The stock circuit relies on the fitted cell for that pin’s termination and backup. [Analog Devices DS3231 datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/DS3231.pdf)

U1 `V_BCKP` is diode-ORed from `3V3_SENS` through D2 and from `BT1_POS` through R11 of 1 kΩ and D3. This shares the coin cell with GNSS backup while blocking a direct charging path from the main rail. U4 uses the cell voltage directly. U1 sees the cell voltage minus diode and resistor drops and needs at least 1.65 V at `V_BCKP` for backup operation. Check backup voltage and retention with the main rail off if fast GNSS restart matters. [u-blox NEO-F10N datasheet](https://content.u-blox.com/sites/default/files/documents/NEO-F10N_DataSheet_UBX-23002117.pdf)

### U1 NEO-F10N GNSS and RF

U1 pin 23 takes `3V3_GNSS` through ferrite FB1 and C3/C4 provide local filtering. U1 TX and RX each pass through a 100 Ω series resistor, R3 and R4 respectively. The factory UART setting is 38,400 baud, 8 data bits, no parity and one stop bit. Start by reading NMEA sentences, then check whether their fix fields report a valid position. U1 TIMEPULSE reaches J6 pin 32 through R1 of 100 Ω. It is configurable, and a pulse edge by itself does not establish GNSS time lock. Pin 8 `RESET_N` has an internal pull-up and can remain undriven during ordinary use. A hardware reset can clear backup state and trigger a cold start. [u-blox NEO-F10N datasheet](https://content.u-blox.com/sites/default/files/documents/NEO-F10N_DataSheet_UBX-23002117.pdf) and [u-blox integration manual](https://content.u-blox.com/sites/default/files/documents/NEO-F10N_IntegrationManual_UBXDOC-963802114-12193.pdf)

`RF_ANT` joins U1 pin 11 to J1 with D1 for ESD protection. U1 pin 9 `VCC_RF` supplies antenna bias through the R2 10 Ω, C1 10 nF and L1 47 nH network. `LNA_EN` is open, so there is no firmware-controlled external antenna power switch. Choose an active L1/L5 50 Ω antenna that operates on the available bias and falls within the fitted module’s external-gain limits. A passive antenna needs a DC-open feed or an appropriate inline DC block. For initial fix testing, use a clear sky view and check the antenna cable and DC bias before debugging UART traffic. [u-blox NEO-F10N datasheet](https://content.u-blox.com/sites/default/files/documents/NEO-F10N_DataSheet_UBX-23002117.pdf) and [u-blox integration manual](https://content.u-blox.com/sites/default/files/documents/NEO-F10N_IntegrationManual_UBXDOC-963802114-12193.pdf)

## Layout and bench verification

The GKO artwork has a roughly 100 × 79 mm envelope and an upper-center notch about 62.7 × 43.5 mm. Four unplated mounting holes are 2.743 mm in the drill file on an approximately 86 × 58 mm rectangle. The Altium stack nominally uses four 1.4 mil copper layers and 8/42/8 mil FR-4 dielectrics, for about 1.62 mm excluding solder mask. Confirm the actual fabrication stack and fit, especially J6 pin alignment, carrier clearance and standoffs. [Gerber outline](../Jetson_HAT/Project%20Outputs%20for%20RTQI_Jetson_HAT/Gerber/RTQI_Jetson_HAT.GKO) and [nonplated drill output](../Jetson_HAT/Project%20Outputs%20for%20RTQI_Jetson_HAT/NC%20Drill/RTQI_Jetson_HAT-RoundHoles-NonPlated.TXT)

The `RF_ANT` route uses 13 mil top copper above the 8 mil top dielectric and a ground polygon on the first inner layer. Its top-layer segments total about 15.1 mm including branches, with no RF-net vias. Verify the fabricator’s actual impedance for the connector launch and trace if RF performance is material. The long `5V_SYS` route to J5 includes a bottom 65 mil run with narrower 25 mil segments. J5 to J6 uses 45 mil traces on top and bottom. At 5 A, L2’s 46 mΩ typical DC resistance alone would dissipate about 1.15 W before ripple and temperature effects. Check voltage drop and temperature with the expected Jetson startup and peripheral load. [Altium PCB](../Jetson_HAT/RTQI_Jetson_HAT.PcbDoc), [DRC export](../Jetson_HAT/Project%20Outputs%20for%20RTQI_Jetson_HAT/Design%20Rule%20Check%20-%20RTQI_Jetson_HAT.drc) and [Bourns L2 datasheet](https://www.bourns.com/docs/Product-Datasheets/SRP7050TA.pdf)

1. With power disconnected and J5 open, verify J3 polarity, J6 pin 1, J6 grounds and separation of the J5 rail columns. Leave J2 open.
2. Power the HAT by itself. Starting with one input, check TP5 for a valid `V_BUS`, TP7 for about 5.0 V and TP8 for about 3.3 V. Expect both sensor rails near 3.3 V with the enable pins undriven. Use TP9 to check the USB-C PD path when using J4. A missing 5 V rail with 5 V or 9 V at TP5 is consistent with the enable divider threshold.
3. Power both boards down before mating. With independent supplies, keep J5 open. On startup, verify the RTC first, then SPI identity and sensor-hub identity, then GNSS UART sentences and time pulse using the [Jetson bring-up steps](jetson-bringup.md).
4. For HAT-supplied Jetson power, first validate 5 V on the isolated HAT under a representative load. Then install both J5 shunts with the Jetson’s other power inputs disconnected. Check J6 voltage during startup and sustained load and inspect for heating or resets. Budget for downstream voltage drop because NVIDIA specifies a minimum of 4.75 V at the Nano module. NVIDIA rates the two J41 power pins at 2.5 A each. Establish the HAT’s current capability by measurement under its expected load and cooling conditions. [NVIDIA Jetson Nano Developer Kit User Guide, DA_09402_004](https://device.report/m/96e07c785c55969e35b0a69fc58fdea0542b2c3ce8f565a659240e53c6ce3f34)
