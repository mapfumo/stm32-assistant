#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$SCRIPT_DIR/.venv"

if [ ! -d "$VENV" ]; then
    echo "Error: venv not found at $VENV"
    echo "Run: python3 -m venv .venv && source .venv/bin/activate && pip install -e '.[dev]'"
    exit 1
fi

source "$VENV/bin/activate"

API_PID=""

if ! stm32-assistant-bootstrap --check; then
    echo "Local database is missing or incomplete. Building page and register indexes..."
    stm32-assistant-bootstrap
fi

cleanup() {
    [ -n "$API_PID" ] && kill "$API_PID" 2>/dev/null
    wait 2>/dev/null
    exit 0
}
trap cleanup INT TERM EXIT

echo "Starting API server..."
stm32-assistant-api &
API_PID=$!

sleep 2

if curl -s http://127.0.0.1:8000/api/health > /dev/null 2>&1; then
    echo "API is healthy (PID $API_PID)"
else
    echo "Warning: API health check failed, starting GUI anyway"
fi

echo "Starting GUI... (close the window or Ctrl+C to quit)"
stm32-assistant-gui
