#!/usr/bin/env bash
# run.sh — set up venv and launch SpecBuilder (macOS / Linux)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"
PYTHON="${VENV_DIR}/bin/python"

cd "$SCRIPT_DIR"

# Create venv if it doesn't exist
if [ ! -f "$PYTHON" ]; then
    echo "Creating virtual environment at .venv …"
    python3 -m venv "$VENV_DIR"
fi

# Install / upgrade dependencies
echo "Installing dependencies …"
"$PYTHON" -m pip install --quiet --upgrade pip
"$PYTHON" -m pip install --quiet -r specbuilder/requirements.txt

echo "Launching SpecBuilder …"
"$PYTHON" specbuilder/main.py
