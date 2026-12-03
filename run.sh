#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "============================================================"
echo " AeroSim 1.0.0 - Understand flight. Explore physics."
echo "============================================================"

PYTHON_CMD="${PYTHON_CMD:-}"
if [[ -z "$PYTHON_CMD" ]]; then
  if command -v python3.11 >/dev/null 2>&1; then PYTHON_CMD=python3.11
  elif command -v python3 >/dev/null 2>&1; then PYTHON_CMD=python3
  elif command -v python >/dev/null 2>&1; then PYTHON_CMD=python
  else echo "Python 3.11+ is required."; exit 1; fi
fi
"$PYTHON_CMD" -c 'import sys; assert sys.version_info >= (3,11), "Python 3.11+ is required"'

if [[ ! -x .venv/bin/python ]]; then
  echo "[1/4] Creating local virtual environment..."
  "$PYTHON_CMD" -m venv .venv
else
  echo "[1/4] Virtual environment found."
fi

echo "[2/4] Activating environment and checking dependencies..."
source .venv/bin/activate
python -m pip install --disable-pip-version-check -q -r requirements.txt

echo "[3/4] Initializing local aircraft database..."
python -m app.data_seed
mkdir -p data/recordings data/reports

echo "[4/4] Starting AeroSim at http://127.0.0.1:8000"
if command -v xdg-open >/dev/null 2>&1; then (sleep 3; xdg-open http://127.0.0.1:8000 >/dev/null 2>&1) & fi
if command -v open >/dev/null 2>&1; then (sleep 3; open http://127.0.0.1:8000 >/dev/null 2>&1) & fi
exec python -m uvicorn app.main:app --host 127.0.0.1 --port 8000