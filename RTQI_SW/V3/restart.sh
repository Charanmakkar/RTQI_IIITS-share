#!/usr/bin/env bash
# ==============================================================================
# RTQI_SW V3 — Restart RTQI_SW (Headless or GUI)
#
# Usage:
#   ./restart.sh                                  # Reuses last mode & config (default: headless)
#   ./restart.sh headless                         # Restarts in headless mode (config/settings.rpi5.yaml)
#   ./restart.sh gui                              # Restarts in GUI mode (config/settings.yaml)
#   ./restart.sh headless config/settings.yaml    # Restarts in headless with custom config
#   ./restart.sh gui config/settings.yaml         # Restarts in GUI with custom config
# ==============================================================================

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

LOG_DIR="$ROOT_DIR/results/logs"
LOG_FILE="$LOG_DIR/runtime.log"
MODE_FILE="$LOG_DIR/rtqi.mode"
mkdir -p "$LOG_DIR"

MODE="${1:-}"
CONFIG="${2:-}"

if [[ -z "$MODE" ]] && [[ -f "$MODE_FILE" ]]; then
    read -r SAVED_MODE SAVED_CONFIG < "$MODE_FILE" || true
    MODE="${SAVED_MODE:-headless}"
    CONFIG="${CONFIG:-${SAVED_CONFIG:-}}"
fi

MODE="${MODE:-headless}"
if [[ -z "$CONFIG" ]]; then
    if [[ "$MODE" == "gui" ]]; then
        CONFIG="config/settings.yaml"
    else
        CONFIG="config/settings.rpi5.yaml"
    fi
fi

echo "[$(date '+%Y-%m-%d %H:%M:%S')] RESTART requested mode=$MODE config=$CONFIG" >> "$LOG_FILE"

"$ROOT_DIR/stop.sh"
sleep 1

case "$MODE" in
    headless)
        exec "$ROOT_DIR/start_headless.sh" "$CONFIG"
        ;;
    gui)
        exec "$ROOT_DIR/start_gui.sh" "$CONFIG"
        ;;
    *)
        echo "[ERROR] Invalid mode '$MODE'. Use 'headless' or 'gui'." >&2
        exit 1
        ;;
esac
