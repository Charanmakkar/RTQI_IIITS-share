#!/usr/bin/env bash
set -euo pipefail

# RTQI Central Server Native Installation Script (Ubuntu 22.04 / 24.04 LTS)
RTQI_HOME="${RTQI_HOME:-/opt/rtqi}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVER_SRC="$(cd "${SCRIPT_DIR}/.." && pwd)"
REPO_ROOT="$(cd "${SERVER_SRC}/.." && pwd)"

echo "[1/6] Installing OS packages (Python, PostgreSQL, Nginx)..."
sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-pip postgresql postgresql-contrib nginx openssl

echo "[2/6] Creating service user and directories..."
sudo id -u rtqi >/dev/null 2>&1 || sudo useradd --system --create-home --shell /usr/sbin/nologin rtqi
sudo mkdir -p "${RTQI_HOME}/server/data/evidence" /var/log/rtqi
sudo rsync -a --delete --exclude='data/' --exclude='.env' --exclude='*.db' "${SERVER_SRC}/" "${RTQI_HOME}/server/"
if [ -d "${REPO_ROOT}/dashboard" ]; then
    sudo mkdir -p "${RTQI_HOME}/dashboard"
    sudo rsync -a --delete "${REPO_ROOT}/dashboard/" "${RTQI_HOME}/dashboard/"
fi

if [ ! -f "${RTQI_HOME}/server/.env" ]; then
    sudo cp "${RTQI_HOME}/server/.env.example" "${RTQI_HOME}/server/.env"
    echo "Created ${RTQI_HOME}/server/.env from template — update secrets before starting!"
fi

echo "[3/6] Creating Python virtual environment and installing dependencies..."
sudo python3 -m venv "${RTQI_HOME}/venv"
sudo "${RTQI_HOME}/venv/bin/pip" install --upgrade pip
sudo "${RTQI_HOME}/venv/bin/pip" install -r "${RTQI_HOME}/server/requirements.txt"

echo "[4/6] Setting ownership and running migrations..."
sudo chown -R rtqi:rtqi "${RTQI_HOME}" /var/log/rtqi
(
    cd "${RTQI_HOME}/server"
    sudo -u rtqi "${RTQI_HOME}/venv/bin/alembic" upgrade head
    sudo -u rtqi "${RTQI_HOME}/venv/bin/python" -m app.cli seed-admin
)

echo "[5/6] Installing systemd unit..."
sudo cp "${RTQI_HOME}/server/systemd/rtqi-server.service" /etc/systemd/system/rtqi-server.service
sudo systemctl daemon-reload
sudo systemctl enable rtqi-server

echo "[6/6] Installation complete. Start with: sudo systemctl start rtqi-server"
