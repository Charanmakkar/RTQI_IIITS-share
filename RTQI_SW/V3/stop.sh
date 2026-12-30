#!/usr/bin/env bash
# ==============================================================================
# RTQI_SW V3 — Stop the Running Instance Gracefully
#
# Usage:
#   ./stop.sh
# ==============================================================================

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

LOG_DIR="$ROOT_DIR/results/logs"
LOG_FILE="$LOG_DIR/runtime.log"
PID_FILE="$LOG_DIR/rtqi.pid"
mkdir -p "$LOG_DIR"

log_event() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" >> "$LOG_FILE"
}

if [[ ! -f "$PID_FILE" ]]; then
    echo "[INFO] RTQI_SW is not running (no PID file)."
    log_event "STOP requested (not running)"
    exit 0
fi

PID="$(cat "$PID_FILE" 2>/dev/null || true)"
if [[ -z "$PID" ]] || ! kill -0 "$PID" 2>/dev/null; then
    rm -f "$PID_FILE"
    echo "[INFO] RTQI_SW is not running (cleaned up stale PID file)."
    log_event "STOP requested (stale PID=$PID)"
    exit 0
fi

log_event "STOP PID=$PID"
echo "[INFO] Stopping RTQI_SW (PID=$PID)..."
kill -TERM "$PID" 2>/dev/null || true

for _ in 1 2 3 4 5; do
    if ! kill -0 "$PID" 2>/dev/null; then
        break
    fi
    sleep 1
done

if kill -0 "$PID" 2>/dev/null; then
    log_event "FORCE_KILL PID=$PID"
    echo "[WARN] Process did not exit cleanly within 5s; sending SIGKILL..."
    kill -KILL "$PID" 2>/dev/null || true
    sleep 0.5
fi

rm -f "$PID_FILE"
log_event "STOPPED PID=$PID"
echo "[OK] RTQI_SW stopped (PID=$PID)."
