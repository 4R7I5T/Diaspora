#!/bin/bash
# Diaspora - LunarCrush Social Intelligence Suite
# ================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Check for Python
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is required but not found."
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies if requirements.txt is newer than installed marker
if [ ! -f "venv/.installed" ] || [ "requirements.txt" -nt "venv/.installed" ]; then
    echo "Installing dependencies..."
    pip install -r requirements.txt --quiet
    touch venv/.installed
fi

# Create data directory if not exists
mkdir -p data

# Check for dashboard argument
if [ -n "$1" ]; then
    echo "🌙 Launching DIASPORA Dashboard: $1"
    python -m src.dashboard.launcher "$1"
else
    # Show interactive menu
    echo "🌙 Starting DIASPORA Dashboard Suite..."
    python -m src.dashboard.launcher
fi
