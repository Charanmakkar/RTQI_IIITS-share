#!/usr/bin/env bash
# ==============================================================================
# RTQI_SW V3 — Start in Headless Mode (Raspberry Pi 5 / Production)
#
# Usage:
#   ./start_headless.sh                           # Uses config/settings.rpi5.yaml
#   ./start_headless.sh config/settings.yaml      # Uses custom YAML config
# ==============================================================================

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

CONFIG="${1:-config/settings.rpi5.yaml}"
LOG_DIR="$ROOT_DIR/results/logs"
LOG_FILE="$LOG_DIR/runtime.log"
PID_FILE="$LOG_DIR/rtqi.pid"
MODE_FILE="$LOG_DIR/rtqi.mode"
mkdir -p "$LOG_DIR"

if [[ ! -f "$CONFIG" ]]; then
    echo "[ERROR] Config file not found: $CONFIG" >&2
    exit 1
fi

# Prefer local virtual environment
if [[ -x "$ROOT_DIR/.venv/bin/python" ]]; then
    PYTHON_BIN="$ROOT_DIR/.venv/bin/python"
elif [[ -x "$ROOT_DIR/venv/bin/python" ]]; then
    PYTHON_BIN="$ROOT_DIR/venv/bin/python"
else
    PYTHON_BIN="$(command -v python3 || command -v python)"
fi

log_event() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" >> "$LOG_FILE"
}

if [[ -f "$PID_FILE" ]]; then
    OLD_PID="$(cat "$PID_FILE" 2>/dev/null || true)"
    if [[ -n "$OLD_PID" ]] && kill -0 "$OLD_PID" 2>/dev/null; then
        echo "[INFO] RTQI_SW is already running (PID=$OLD_PID). Use './restart.sh headless' or './stop.sh'."
        exit 0
    fi
    rm -f "$PID_FILE"
fi

log_event "START mode=headless config=$CONFIG python=$PYTHON_BIN"
nohup "$PYTHON_BIN" -u "$ROOT_DIR/main.py" --headless --config "$CONFIG" >> "$LOG_FILE" 2>&1 &
PID=$!
echo "$PID" > "$PID_FILE"
echo "headless $CONFIG" > "$MODE_FILE"

sleep 1.5
if kill -0 "$PID" 2>/dev/null; then
    log_event "STARTED PID=$PID mode=headless config=$CONFIG"
    echo "[OK] RTQI_SW started in HEADLESS mode (PID=$PID)."
    echo "     Config : $CONFIG"
    echo "     Python : $PYTHON_BIN"
    echo "     Logs   : $LOG_FILE"
    echo "     AppLog : $LOG_DIR/rtqi.log"
else
    rm -f "$PID_FILE"
    log_event "ERROR failed to start mode=headless config=$CONFIG"
    echo "[ERROR] RTQI_SW failed to start. Check last lines of $LOG_FILE:" >&2
    tail -n 20 "$LOG_FILE" >&2 || true
    exit 1
fi
