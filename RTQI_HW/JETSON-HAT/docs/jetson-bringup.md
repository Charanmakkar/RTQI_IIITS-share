# RTQI HAT bring-up on Jetson Nano B01

This guide uses the original Jetson Nano 4 GB Developer Kit with the P3449 B01 carrier and its J41 40-pin header. The RTQI HAT connector is J6. The [Python examples](../examples/rtqi_hat.py) target JetPack 4.6.x and its Python 3 environment. NVIDIA lists JetPack 4.6.6 as the final release for the original Nano. For another Jetson or carrier, verify the physical header, mounting, power path, pinmux and Linux device names before mating the boards. Hardware operation remains to be verified on the bench. [NVIDIA JetPack 4.6.6 announcement](https://forums.developer.nvidia.com/t/announcing-end-of-life-for-nvidia-jetpack-4-with-the-release-of-jetpack-4-6-6/314409)

## First power and connection

1. With both boards unpowered, remove any shunts from HAT J5. It links the HAT's `5V_SYS` to the Jetson's 5 V header rail when bridged. Identify J6 and J41 pin 1 from their board markings, then check connector alignment and clearance. Compare to the [full J6 pinout and power circuit](hardware-review.md).
2. Keep the HAT off the Jetson for first power. Use a current-limited bench supply set to about **12.5 V** on J3 with positive to **P** and ground to **N**, or a USB-C PD source on J4 with a 15 V profile. Use one HAT input at a time during bring-up. The buck turn-on threshold is about 11.4 V at `V_BUS`, so a partly discharged 3S pack or a 5 V USB source can leave the HAT off. Use J6 physical pin 6 or J3 N as the meter ground. Confirm approximately 5.0 V at TP7, 3.3 V at TP8 and 3.3 V on each enabled sensor rail. With J5 open, confirm the HAT does not source 5 V at its J6 pins 2 and 4. [TI LM76005 datasheet](https://www.ti.com/lit/ds/symlink/lm76005.pdf)
3. Power down both boards before mating J6 with J41. Keep J5 open and give the Jetson its ordinary regulated 5 V supply through its own power input. Verify a common ground and power both boards for testing. Avoid leaving the stacked assembly with just one board powered because shared signals can feed an unpowered device. Check the RTQI power rails again after connection. Any later HAT-powered setup needs validated 5 V regulation under the intended Jetson load and only one source on the joined 5 V rail. [NVIDIA Nano B01 setup](https://developer.nvidia.com/embedded/learn/get-started-jetson-nano-devkit)

The header signals use 3.3 V logic. The HAT USB-C connector is for its power input. Use the Jetson UART pins for GNSS data. [NVIDIA Jetson Nano Developer Kit guide, J41 header](https://developer.download.nvidia.com/embedded/L4T/r32-2_Release_v1.0/Jetson_Nano_Developer_Kit_User_Guide.pdf#page=8)

## Install the Python dependencies

Run these commands from the repository root on the Jetson.

```bash
python3 --version
cat /etc/nv_tegra_release
sudo apt-get update
sudo apt-get install python3-pip python3-dev build-essential i2c-tools lsof
python3 -m pip install --user -r examples/requirements.txt
python3 examples/rtqi_hat.py --help
```

The requirements pin `smbus2`, `spidev` and `pyserial` to releases usable on Python 3.6. SPI may build a native extension during installation. For the PPS example, verify that the JetPack-provided `Jetson.GPIO` can be imported. If GPIO access is denied or the package is missing, follow NVIDIA's Jetson.GPIO installation and `gpio` group/udev instructions. For I²C, SPI or UART, check the actual device-node owner and group. For example, a UART owned by `dialout` requires that group or equivalent access. Log out and back in after any group changes. [NVIDIA Jetson.GPIO](https://github.com/NVIDIA/jetson-gpio)

```bash
python3 -c 'import Jetson.GPIO as GPIO; print(GPIO.VERSION)'
ls -l /dev/i2c-* /dev/spidev* /dev/ttyTHS*
id
```

## IMU and magnetometer

Enable SPI with Jetson-IO. Select the 40-pin header, choose **Configure header pins manually**, and enable the SPI function using physical pins **19 MOSI**, **21 MISO**, **23 SCLK** and **24 CS0**. Names vary between the menu, SoC schematic and Linux. Save, reboot and verify the device node. The usual Nano B01 mapping for pin 24 is `/dev/spidev0.0`. If the node is missing, check that the saved Jetson-IO configuration booted and that the selected SPI bus is exposed through `spidev`. Keep pins 29 and 31 in GPIO mode if you plan to use the IMU interrupt outputs. [NVIDIA Jetson-IO guide for L4T R32.7.5](https://docs.nvidia.com/jetson/archives/l4t-archived/l4t-3275/Tegra%20Linux%20Driver%20Package%20Development%20Guide/hw_setup_jetson_io.html) · [NVIDIA forum SPI pin and device mappings](https://forums.developer.nvidia.com/t/jetson-nano-l4t-r32-3-1-spi-not-working-even-after-enabling-via-jetson-io-py/111279)

```bash
sudo /opt/nvidia/jetson-io/jetson-io.py
# After saving and rebooting:
ls -l /dev/spidev*
python3 examples/rtqi_hat.py imu --spi-bus 0 --chip-select 0 --count 10 --no-mag
python3 examples/rtqi_hat.py imu --spi-bus 0 --chip-select 0 --count 10
```

The first run checks the ISM330DHCX identity (`0x6B`) over four-wire SPI and prints acceleration in `g` and angular rate in `°/s`. A stationary board should show a gravity vector with magnitude near `1 g` and a gyro near `0 °/s`, within bias and noise. The second run also checks the IIS2MDC identity (`0x40`) and prints magnetic field in `µT`. That sensor is at `0x1E` on the IMU's auxiliary I²C bus. The Python example reaches it through the IMU sensor hub over SPI. If the IMU works and the magnetometer fails, check the switched rail, U2-to-U3 SCL/SDA and pull-ups, and U3's orientation and solder joints. [ST ISM330DHCX datasheet](https://www.st.com/resource/en/datasheet/ism330dhcx.pdf) · [ST sensor hub application note](https://www.st.com/resource/en/application_note/an5398-ism330dhcx-alwayson-3d-accelerometer-and-3d-gyroscope-with-digital-output-for-industrial-applications-stmicroelectronics.pdf) · [ST IIS2MDC datasheet](https://www.st.com/resource/en/datasheet/iis2mdc.pdf)

Treat each chip's result as its local X/Y/Z axes. Determine a common frame with controlled board rotations before fusing results. Calibrate the magnetometer in its mounted configuration, away from stray steel and with intended supply paths and loads in place. The examples poll for data. For interrupt-based operation, configure the desired U2 interrupt source and edge, then read J41 pin **29** (`IMU_INT1`) or **31** (`IMU_INT2`) as inputs. The magnetometer's own `DRDY` is not carried to J41. [ST ISM330DHCX datasheet](https://www.st.com/resource/en/datasheet/ism330dhcx.pdf)

## RTC

The DS3231 uses J41 pin **3 SDA** and pin **5 SCL** at 7-bit address `0x68`. On a stock Nano B01 this is normally `/dev/i2c-1`. List the adapters and probe only the target address. If the probe reports `UU`, a kernel driver owns that address. Check `/sys/class/rtc/rtc*/name` for the corresponding RTC and use its `/dev/rtcN` through `hwclock -f /dev/rtcN`; do not force raw I²C access to a device already claimed by the kernel. [NVIDIA Nano I²C bus guidance](https://forums.developer.nvidia.com/t/gpio-pin-help/191788) · [Analog Devices DS3231 datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/ds3231.pdf)

```bash
i2cdetect -l
sudo i2cdetect -y 1 0x68 0x68
python3 examples/rtqi_hat.py rtc --i2c-bus 1
```

Expect a UTC calendar timestamp and the RTC's internal temperature in `°C`. If the oscillator-stop flag is set, the example reports that the clock is untrusted and exits. Verify the Jetson's UTC time and then explicitly write it to the RTC. Repeat the read and verify the timestamp advances. To verify backup, record the time, remove primary power safely, wait, restore power and check that the clock kept running with the backup cell installed. For an RTC alarm or square wave, configure the DS3231 first and monitor its open-drain `RTC_INT_N` on J41 pin **7** as an input. [Analog Devices DS3231 datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/ds3231.pdf)

```bash
date -u
python3 examples/rtqi_hat.py rtc-set --i2c-bus 1
python3 examples/rtqi_hat.py rtc --i2c-bus 1
```

## GNSS UART and time pulse

Connect an appropriate 50 Ω L1/L5 GNSS antenna to **HAT J1** with power off. The RF connector carries DC antenna bias. Place the antenna where it has a clear sky view. The Nano transmits at J41 pin **8** into the module RX and receives at pin **10** from module TX. The default NEO-F10N UART format is **38,400 baud, 8 data bits, no parity, one stop bit**, with no flow control. [u-blox NEO-F10N datasheet](https://content.u-blox.com/sites/default/files/documents/NEO-F10N_DataSheet_UBX-23002117.pdf#page=14)

On Nano B01, start with `/dev/ttyTHS1`. Close serial terminals or other consumers of the port. If `nvgetty` is running on this UART and you can use another login path, stop it for the test. Disable it persistently only if the UART will be dedicated to GNSS. If output remains garbled, check the live device name, pinmux, baud rate and whether the kernel command line assigns this port as a console. [NVIDIA developer forum serial login guidance](https://forums.developer.nvidia.com/t/disable-serial-login-on-ttyths1/82293)

```bash
sudo lsof /dev/ttyTHS1
systemctl status nvgetty.service
# Only if nvgetty owns this UART and you have another login path:
sudo systemctl stop nvgetty.service

python3 examples/rtqi_hat.py gnss --port /dev/ttyTHS1 --baud 38400 --count 5 --raw --timeout 30
python3 examples/rtqi_hat.py gnss --port /dev/ttyTHS1 --baud 38400 --count 5 --timeout 30
```

The raw command displays checksum-verified NMEA sentences. The plain command decodes GGA and reports UTC, latitude and longitude in decimal degrees, altitude, fix quality and satellites used when available. GGA fix quality `0` produces `no fix`. Valid sentences can arrive before position is available. If sentences arrive with no fix, give the antenna more time with open sky and check its connection. If no sentences arrive, verify `3V3_GNSS`, the UART device and ownership, and that J2 is open and reset is released. [u-blox NEO-F10N datasheet](https://content.u-blox.com/sites/default/files/documents/NEO-F10N_DataSheet_UBX-23002117.pdf)

`GNSS_1PPS` is wired to J41 pin **32** and HAT TP1. Keep pin 32 in GPIO mode as an input. When the module generates its default 1 Hz pulse, successive rising edges should be about one second apart. Verify GNSS time validity separately. Python timestamps show that edges reached userspace and include Linux scheduling latency. For time synchronization, use a carrier-specific `pps-gpio` configuration with kernel PPS support so the pulse is timestamped in the kernel and exposed as `/dev/ppsN`. [Linux PPS documentation](https://docs.kernel.org/driver-api/pps.html)

```bash
python3 examples/rtqi_hat.py pps --count 5 --timeout 10
```

## Power-enable and reset signals

The HAT pulls `GNSS_PWR_EN` (physical **11**) and `IMU_PWR_EN` (physical **12**) high, so the examples leave these pins undriven. A high level enables the respective load switch. `Rev2_Prod` leaves R26 and R28 unpopulated. Verify the fitted parts on your board before changing either enable. If a 0 Ω bypass is fitted, it ties the switched rail to `3V3_SENS`, and toggling that enable will not remove sensor power. Before intentional rail control, verify the pinmux and the state of all attached host outputs to avoid feeding an unpowered sensor through UART or SPI. [TI TPS22917 datasheet](https://www.ti.com/lit/ds/symlink/tps22917.pdf)

Physical pin **15** is `GNSS_RST_N`. Leave it released with the module's internal pull-up for ordinary readings. The module data sheet calls for a low pulse of at least 1 ms to reset. Only drive it after the GNSS rail is up. J2 is the GNSS safe-boot strap. Leave it open for ordinary startup. The HAT's 5 V, 3.3 V and PD status LEDs and the `PG_5V` test pad are hardware status points with no separate Jetson GPIO connection. [u-blox NEO-F10N integration manual](https://content.u-blox.com/sites/default/files/documents/NEO-F10N_IntegrationManual_UBXDOC-963802114-12193.pdf#page=22)
