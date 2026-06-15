#!/bin/bash
# Run Ozon review scraper locally.
# Must be run on your own machine (not cloud) — Ozon blocks datacenter IPs.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=== Ozon Review Scraper ==="
echo "Make sure the backend is running: docker-compose up backend postgres"
echo ""

# Check Python
if ! command -v python3 &>/dev/null; then
    echo "Error: python3 not found"
    exit 1
fi

# Create venv if needed
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

source .venv/bin/activate

echo "Installing dependencies..."
pip install -q -r requirements.txt
playwright install chromium --with-deps 2>/dev/null || playwright install chromium

echo ""
echo "Starting scraper..."
python3 ozon_scraper.py
