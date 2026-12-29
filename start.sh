#!/bin/bash
# Starts Ollama, the backend and the frontend. Press Control + C to stop them all.
set -euo pipefail
cd "$(dirname "$0")"

[ -x backend/.venv/bin/uvicorn ] && [ -d frontend/node_modules ] || { echo "Run ./setup.sh first."; exit 1; }
for port in 8000 5173; do
  if lsof -nP -iTCP:$port -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Port $port is already in use. Close the program using it, then try again."
    exit 1
  fi
done

source ./scripts/ollama.sh
BACKEND_PID=""; FRONTEND_PID=""
cleanup() {
  trap - EXIT INT TERM
  kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true
  stop_ollama
  wait 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 0' INT TERM

start_ollama || echo "Continuing without Ollama. Uploads work, but answers need the model."

(cd backend && exec .venv/bin/uvicorn app.main:app --port 8000) &
BACKEND_PID=$!
(cd frontend && exec node_modules/.bin/vite) &
FRONTEND_PID=$!

for _ in $(seq 60); do
  curl -sf -m 2 http://localhost:8000/api/health >/dev/null && break
  kill -0 $BACKEND_PID 2>/dev/null || { echo "The backend stopped. See the messages above."; exit 1; }
  sleep 1
done
echo
echo "SecureMind AI is running at http://localhost:5173"
echo "API documentation:         http://localhost:8000/docs"
echo "Press Control + C to stop."
[ -n "${NO_BROWSER:-}" ] || open http://localhost:5173

# Stop everything if either server exits.
while kill -0 $BACKEND_PID 2>/dev/null && kill -0 $FRONTEND_PID 2>/dev/null; do sleep 1; done
