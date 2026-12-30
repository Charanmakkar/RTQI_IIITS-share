#!/usr/bin/env bash
# ==============================================================================
# RTQI_SW V3 — One-Command Environment Setup Script (Linux / Raspberry Pi 5)
#
# Usage:
#   chmod +x setup.sh
#   ./setup.sh              # Full install (venv + deps + optional NCNN export + verify)
#   ./setup.sh --skip-apt   # Skip sudo apt package installation check
#   ./setup.sh --skip-test  # Skip pytest verification at the end
#   ./setup.sh --skip-export# Skip automatic .pt -> NCNN export
#   ./setup.sh --imgsz 320  # Export NCNN at custom imgsz (default: 416)
# ==============================================================================

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

SKIP_APT=0
SKIP_TEST=0
SKIP_EXPORT=0
EXPORT_IMGSZ=416

while [[ $# -gt 0 ]]; do
    case "$1" in
        --skip-apt)    SKIP_APT=1; shift ;;
        --skip-test)   SKIP_TEST=1; shift ;;
        --skip-export) SKIP_EXPORT=1; shift ;;
        --imgsz)       EXPORT_IMGSZ="${2:-416}"; shift 2 ;;
        -h|--help)
            sed -n '2,12p' "$0"
            exit 0
            ;;
        *)
            echo "[ERROR] Unknown option: $1" >&2
            exit 1
            ;;
    esac
done

echo "=================================================================="
echo " RTQI_SW V3 — Automated Setup ($(uname -m))"
echo " Project root: $ROOT_DIR"
echo "=================================================================="

# 1. Check / install OS packages (Debian / Raspberry Pi OS)
if [[ "$SKIP_APT" -eq 0 ]] && command -v apt-get >/dev/null 2>&1; then
    echo "[1/6] Checking required OS packages..."
    MISSING_APT=()
    for pkg in python3-full python3-venv; do
        dpkg -s "$pkg" >/dev/null 2>&1 || MISSING_APT+=("$pkg")
    done
    # Only suggest/install python3-picamera2 on ARM Raspberry Pi
    if uname -m | grep -qiE "arm|aarch64"; then
        dpkg -s python3-picamera2 >/dev/null 2>&1 || MISSING_APT+=("python3-picamera2")
    fi

    if [[ ${#MISSING_APT[@]} -gt 0 ]]; then
        echo "[INFO] Installing OS packages: ${MISSING_APT[*]}"
        sudo apt-get update
        sudo apt-get install -y "${MISSING_APT[@]}"
    else
        echo "[OK] OS packages already installed."
    fi
else
    echo "[1/6] Skipping OS package check."
fi

# 2. Create or reuse .venv (with --system-site-packages so apt picamera2 works)
echo "[2/6] Setting up virtual environment (.venv)..."
VENV_DIR="$ROOT_DIR/.venv"
if [[ -x "$VENV_DIR/bin/python" ]]; then
    echo "[OK] Found existing virtual environment at $VENV_DIR"
else
    if ! command -v python3 >/dev/null 2>&1; then
        echo "[ERROR] python3 not found. Install Python 3.10+ and retry." >&2
        exit 1
    fi
    python3 -m venv --system-site-packages "$VENV_DIR"
    echo "[OK] Created virtual environment at $VENV_DIR"
fi

VENV_PY="$VENV_DIR/bin/python"

# 3. Upgrade pip and install Python dependencies
echo "[3/6] Installing Python dependencies..."
"$VENV_PY" -m pip install --upgrade pip setuptools wheel

if uname -m | grep -qiE "arm|aarch64"; then
    echo "[INFO] Detected ARM64 ($(uname -m)) — installing requirements-rpi5.txt..."
    "$VENV_PY" -m pip install -r "$ROOT_DIR/requirements-rpi5.txt"
else
    echo "[INFO] Detected x86/other ($(uname -m)) — installing requirements.txt + extras..."
    "$VENV_PY" -m pip install -r "$ROOT_DIR/requirements.txt" reportlab psutil pypdf onnxruntime
fi

# 4. Ensure runtime directories and executable permissions on shell scripts
echo "[4/6] Preparing folders and script permissions..."
mkdir -p "$ROOT_DIR/data/models" "$ROOT_DIR/results/images" "$ROOT_DIR/results/reports" "$ROOT_DIR/results/logs" "$ROOT_DIR/sample_inputs"
chmod +x "$ROOT_DIR"/*.sh 2>/dev/null || true
echo "[OK] Directories ready and *.sh scripts marked executable."

# 5. Export master .pt -> NCNN (ARM) if weights exist and artifact is missing
echo "[5/6] Checking model weights..."
PT_FILE="$ROOT_DIR/data/models/yolo11n_pothole.pt"
NCNN_DIR="$ROOT_DIR/data/models/yolo11n_pothole_ncnn_model"
if [[ "$SKIP_EXPORT" -eq 0 ]] && [[ -f "$PT_FILE" ]]; then
    if uname -m | grep -qiE "arm|aarch64"; then
        if [[ ! -f "$NCNN_DIR/model.ncnn.param" ]] || [[ ! -f "$NCNN_DIR/model.ncnn.bin" ]]; then
            echo "[INFO] Exporting $PT_FILE -> NCNN (imgsz=$EXPORT_IMGSZ)..."
            "$VENV_PY" "$ROOT_DIR/scripts/export_model.py" --model "$PT_FILE" --format ncnn --imgsz "$EXPORT_IMGSZ"
        else
            echo "[OK] NCNN model already exported at $NCNN_DIR"
        fi
    else
        ONNX_FILE="$ROOT_DIR/data/models/yolo11n_pothole.onnx"
        if [[ ! -f "$ONNX_FILE" ]]; then
            echo "[INFO] Exporting $PT_FILE -> ONNX (imgsz=$EXPORT_IMGSZ)..."
            "$VENV_PY" "$ROOT_DIR/scripts/export_model.py" --model "$PT_FILE" --format onnx --imgsz "$EXPORT_IMGSZ" || \
                echo "[WARN] ONNX export skipped/failed; PyTorch .pt will be used as fallback."
        else
            echo "[OK] ONNX model already exported at $ONNX_FILE"
        fi
    fi
else
    if [[ ! -f "$PT_FILE" ]]; then
        echo "[WARN] Master weights not found at $PT_FILE"
        echo "       Copy your trained .pt file there and re-run ./setup.sh (or scripts/export_model.py)."
    else
        echo "[INFO] Skipping model export (--skip-export)."
    fi
fi

# 6. Verify installation and run pytest
echo "[6/6] Verifying installation..."
"$VENV_PY" -c "
import cv2, ultralytics, numpy, yaml, PySide6, matplotlib, pytest, torch, reportlab, psutil
print('[OK] Core imports succeeded:')
print('     Python      :', __import__('sys').version.split()[0])
print('     PyTorch     :', torch.__version__)
print('     Ultralytics :', ultralytics.__version__)
print('     OpenCV      :', cv2.__version__)
print('     PySide6     :', PySide6.__version__)
for opt in ('ncnn', 'onnxruntime', 'serial', 'pynmea2', 'smbus2', 'picamera2', 'pypdf'):
    try:
        m = __import__(opt)
        print(f'     {opt:12s}:', getattr(m, '__version__', 'installed'))
    except Exception:
        print(f'     {opt:12s}: NOT installed (optional on this host)')
"

if [[ "$SKIP_TEST" -eq 0 ]]; then
    echo "[INFO] Running pytest suite..."
    "$VENV_PY" -m pytest "$ROOT_DIR/tests" -q
fi

echo "=================================================================="
echo " Setup Complete!"
echo "   Start headless : ./start_headless.sh"
echo "   Start GUI      : ./start_gui.sh"
echo "   Restart        : ./restart.sh"
echo "   Stop           : ./stop.sh"
echo "=================================================================="
