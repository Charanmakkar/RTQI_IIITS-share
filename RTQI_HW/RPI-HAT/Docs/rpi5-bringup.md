# RTQI RPi5 HAT+ Bring-Up Guide (Raspberry Pi OS Bookworm / RP1)

This guide covers first power-up, HAT+ ID EEPROM programming, device-tree overlay configuration, and hardware sensor verification on the **Raspberry Pi 5** using the **2-layer RTQI RPi5 HAT+**.

## 1. Safety Checklist Before Powering On

1. Confirm **`J5` (`5V SEL`) shunts are REMOVED** for initial dual-supply testing.
2. Confirm **`R9` and `R10` are DNP** (unpopulated) — Raspberry Pi 5 has onboard `1.8 kΩ` pull-ups on `I2C1`.
3. Confirm **`J2` (`SAFEBOOT_N`) is open** for normal GNSS startup.
4. Use **15–16 mm standoffs and tall stacking header** if the Raspberry Pi 5 Active Cooler is installed.
5. Attach a **3.0 V-compatible active L1/L5 50 Ω U.FL antenna** to `J1` (or use an inline DC block for passive antennas).

## 2. Enable Interfaces & Compile Device Tree Overlay

On Raspberry Pi OS Bookworm (64-bit), compile and install the supplied overlay from [rtqi-rpi5-hat.dts](../Outputs/EEPROM/rtqi-rpi5-hat.dts):

```bash
sudo apt update
sudo apt install -y device-tree-compiler i2c-tools pps-tools python3-smbus python3-spidev python3-serial

# Compile and install the RPi5 HAT+ overlay
dtc -@ -I dts -O dtb -o rtqi-rpi5-hat.dtbo Outputs/EEPROM/rtqi-rpi5-hat.dts
sudo cp rtqi-rpi5-hat.dtbo /boot/firmware/overlays/
```

Add the following to `/boot/firmware/config.txt` (before flashing the EEPROM, or as fallback):

```ini
dtparam=i2c_arm=on
dtparam=spi=on
# On Raspberry Pi 5 (RP1), header pins 8/10 require dtparam=uart0=on (/dev/ttyAMA0)!
# (enable_uart=1 alone only enables the 3-pin debug UART /dev/ttyAMA10.)
dtparam=uart0=on
dtoverlay=rtqi-rpi5-hat
# Add ONLY when intentionally powering RPi5 from the HAT via J5 (unlocks 1.6 A USB):
usb_max_current_enable=1
```

Reboot and verify Linux device nodes:

```bash
sudo reboot
ls -l /dev/i2c-1 /dev/spidev0.0 /dev/ttyAMA0 /dev/pps0
```

## 3. Program the HAT+ ID EEPROM (`U12 CAT24C32`)

Once tested, flash the EEPROM so the Raspberry Pi 5 automatically detects and configures the HAT+ on every boot:

```bash
# Normal operation: J7 OPEN -> R31 (10k) pulls U12 WP HIGH (write-protected).
# Flashing ONLY: Fit J7 jumper to GND (pulls WP LOW) to enable writes!
eepmake Outputs/EEPROM/eeprom_settings.txt rtqi_rpi5_hat.eep rtqi-rpi5-hat.dtbo
sudo eepflash.sh -w -f=rtqi_rpi5_hat.eep -t=24c32
# Remove J7 jumper immediately after flashing to re-lock write-protection!
```

## 4. Verify Every Subsystem Using the POC Script

Run the hardware POC script in live mode on the Raspberry Pi 5:

```bash
python3 POC/rtqi_rpi5_hat_poc.py --hardware
```

Manual quick checks:

```bash
# DS3231 RTC on I2C1 (0x68 - "UU" means kernel driver bound correctly)
sudo i2cdetect -y 1 0x68 0x68
sudo hwclock -r -f /dev/rtc1

# GNSS NMEA output at 38400 8N1
stty -F /dev/ttyAMA0 38400 cs8 -cstopb -parenb raw -echo
head -n 10 /dev/ttyAMA0

# Kernel 1PPS edge verification
sudo ppstest /dev/pps0
```
