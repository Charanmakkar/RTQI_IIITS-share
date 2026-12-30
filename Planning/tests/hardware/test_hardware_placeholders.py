"""Hardware-dependent placeholder test cases explicitly skipped in software-only environments."""

import pytest

HARDWARE_SKIP_REASON = (
    "Not Executed on Hardware: requires physical Jetson Nano B01 + RTQI HAT Rev2_Prod"
)


@pytest.mark.hardware
@pytest.mark.skip(reason=HARDWARE_SKIP_REASON)
def test_hw_power_rails_and_uvlo_bench_measurement():
    """Verify V_BUS, 5V_SYS (~5.00V), 3V3_SENS, and LM76005 ~11.38V UVLO under load."""


@pytest.mark.hardware
@pytest.mark.skip(reason=HARDWARE_SKIP_REASON)
def test_hw_gnss_uart_ttyths1_live_nmea_and_1pps():
    """Verify NEO-F10N-01B UART (/dev/ttyTHS1 @ 38400 8N1) NMEA stream & pin 32 1PPS edge."""


@pytest.mark.hardware
@pytest.mark.skip(reason=HARDWARE_SKIP_REASON)
def test_hw_spi_imu_ism330dhcx_and_iis2mdc_whoami():
    """Verify /dev/spidev0.0 mode 3 ISM330DHCX WHO_AM_I=0x6B & IIS2MDC WHO_AM_I=0x40."""


@pytest.mark.hardware
@pytest.mark.skip(reason=HARDWARE_SKIP_REASON)
def test_hw_i2c_ds3231_rtc_read_write_and_temperature():
    """Verify /dev/i2c-1 DS3231SN# (0x68) OSF clear, UTC read/write, and temperature."""


@pytest.mark.hardware
@pytest.mark.skip(reason=HARDWARE_SKIP_REASON)
def test_hw_camera_capture_and_tensorrt_jetson_fps():
    """Verify physical camera capture, calibration matrix, and Jetson TensorRT FP16 FPS."""


@pytest.mark.hardware
@pytest.mark.skip(reason=HARDWARE_SKIP_REASON)
def test_hw_vehicle_road_field_trial():
    """Verify live vehicle road trial across speeds, lighting, weather, and GPS conditions."""
