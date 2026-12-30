#!/usr/bin/env bash
set -euo pipefail

# RTQI Edge Installation Script for NVIDIA Jetson Nano 4GB B01 (JetPack 4.6.x / Python 3.6.9)
# Review docs/jetson-bringup.md and docs/PHASE0_HARDWARE_DISCOVERY.md before connecting HAT hardware.

INSTALL_DIR="/opt/rtqi/edge"
VENV_DIR="/opt/rtqi/venv"
CONFIG_DIR="/etc/rtqi-edge"
DATA_DIR="/var/lib/rtqi-edge"
LOG_DIR="/var/log/rtqi-edge"
SERVICE_USER="rtqi"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EDGE_SRC="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "[1/7] Installing system packages..."
sudo apt-get update
sudo apt-get install -y python3-pip python3-venv python3-dev build-essential i2c-tools lsof python3-opencv sqlite3

echo "[2/7] Creating system user '${SERVICE_USER}' and configuring hardware groups..."
if ! id -u "${SERVICE_USER}" >/dev/null 2>&1; then
    sudo useradd --system --user-group --no-create-home --shell /usr/sbin/nologin "${SERVICE_USER}"
fi
for grp in video dialout i2c spi gpio; do
    if getent group "${grp}" >/dev/null 2>&1; then
        sudo usermod -a -G "${grp}" "${SERVICE_USER}"
    fi
done

echo "[3/7] Creating Python virtualenv (${VENV_DIR}) with JetPack system site-packages..."
sudo mkdir -p /opt/rtqi
if [ ! -d "${VENV_DIR}" ]; then
    sudo python3 -m venv --system-site-packages "${VENV_DIR}"
fi
sudo "${VENV_DIR}/bin/python3" -m pip install -r "${EDGE_SRC}/requirements.txt"

echo "[4/7] Creating runtime directories and setting ownership..."
sudo mkdir -p "${INSTALL_DIR}" "${CONFIG_DIR}" "${DATA_DIR}/evidence" "${LOG_DIR}"
sudo cp -r "${EDGE_SRC}/." "${INSTALL_DIR}/"
if [ ! -f "${CONFIG_DIR}/edge.yaml" ]; then
    sudo cp "${EDGE_SRC}/config/edge.example.yaml" "${CONFIG_DIR}/edge.yaml"
fi
if [ ! -f "${CONFIG_DIR}/edge.env" ]; then
    sudo cp "${EDGE_SRC}/.env.example" "${CONFIG_DIR}/edge.env"
fi
sudo chown -R "${SERVICE_USER}:${SERVICE_USER}" "${INSTALL_DIR}" "${VENV_DIR}" "${DATA_DIR}" "${LOG_DIR}" "${CONFIG_DIR}"

echo "[5/7] Checking Jetson UART/I2C/SPI/GPIO group notes..."
echo "  - Ensure nvgetty.service is stopped/disabled if using /dev/ttyTHS1 for NEO-F10N GNSS."
echo "  - Enable SPI0 (pins 19,21,23,24) via: sudo /opt/nvidia/jetson-io/jetson-io.py"
echo "  - Service user '${SERVICE_USER}' configured with SupplementaryGroups=dialout i2c spi gpio video."

echo "[6/7] Installing systemd unit..."
sudo cp "${EDGE_SRC}/systemd/rtqi-edge.service" /etc/systemd/system/rtqi-edge.service
sudo systemctl daemon-reload

echo "[7/7] Running software-only mock smoke test..."
SMOKE_DIR="$(mktemp -d)"
sudo chown "${SERVICE_USER}:${SERVICE_USER}" "${SMOKE_DIR}"
(
    cd "${SMOKE_DIR}"
    sudo -u "${SERVICE_USER}" "${VENV_DIR}/bin/python3" "${INSTALL_DIR}/main.py" --mock --once --no-sync
)
sudo rm -rf "${SMOKE_DIR}"
echo "Installation complete. Edit ${CONFIG_DIR}/edge.yaml and ${CONFIG_DIR}/edge.env, then run:"
echo "  sudo systemctl enable --now rtqi-edge.service"
