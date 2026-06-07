#!/bin/bash
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"

# ── Backend ──────────────────────────────────────────────────────────────────
echo "[1/2] Starting backend (port 8000)..."
cd "$ROOT/backend"
python3 main.py &
BACKEND_PID=$!

# Wait until health endpoint responds
for i in $(seq 1 20); do
  if curl -s http://localhost:8000/agent/health > /dev/null 2>&1; then
    echo "      Backend ready."
    break
  fi
  sleep 1
done

# ── Frontend ─────────────────────────────────────────────────────────────────
echo "[2/2] Starting frontend (port 3000)..."
cd "$ROOT/frontend"
BROWSER=none npm start &
FRONTEND_PID=$!

echo ""
echo "  Backend:  http://localhost:8000/agent/health"
echo "  Frontend: http://localhost:3000"
echo ""
echo "Press Ctrl+C to stop both servers."

# On Ctrl+C, kill both processes
trap "echo ''; echo 'Shutting down...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" INT
wait
