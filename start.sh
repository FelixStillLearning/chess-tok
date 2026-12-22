#!/usr/bin/env bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"

echo "♟️ Starting ChessTok Services..."

# Determine python venv
VENV_PYTHON="$DIR/be-chesstok/.venv-linux/bin/python"
if [ ! -f "$VENV_PYTHON" ]; then
    VENV_PYTHON="$DIR/be-chesstok/.venv/bin/python"
fi
if [ ! -f "$VENV_PYTHON" ]; then
    VENV_PYTHON="python3"
fi

# Trap to kill background processes on exit
cleanup() {
    echo ""
    echo "🛑 Shutting down ChessTok..."
    kill $(jobs -p) 2>/dev/null || true
}
trap cleanup SIGINT SIGTERM EXIT

# 1. Start Backend
echo "🚀 [1/2] Launching Backend on http://localhost:8000..."
cd "$DIR/be-chesstok"
PYTHONPATH=. "$VENV_PYTHON" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 &
BE_PID=$!

# Wait for backend health
sleep 1

# 2. Start Frontend
echo "✨ [2/2] Launching Frontend on http://localhost:5173..."
cd "$DIR/fe-chesstok"
if [ -f "./node_modules/.bin/vite" ]; then
    ./node_modules/.bin/vite --host 127.0.0.1
else
    npm run dev -- --host 127.0.0.1
fi
