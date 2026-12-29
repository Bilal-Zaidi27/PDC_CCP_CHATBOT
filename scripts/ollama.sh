# Shared by setup.sh and start.sh. Finds Ollama and starts it if needed.
OLLAMA="$(command -v ollama || true)"
[ -n "$OLLAMA" ] || OLLAMA="$PWD/.runtime/ollama/ollama"
OLLAMA_PID=""

ollama_up() { curl -sf -m 2 http://localhost:11434/api/version >/dev/null; }

start_ollama() {
  ollama_up && return 0
  [ -x "$OLLAMA" ] || { echo "Ollama is not installed. Run ./setup.sh first."; return 1; }
  mkdir -p .runtime
  "$OLLAMA" serve >.runtime/ollama.log 2>&1 &
  OLLAMA_PID=$!
  for _ in $(seq 30); do ollama_up && return 0; sleep 1; done
  echo "Ollama did not start. See .runtime/ollama.log"
  return 1
}

# Stops Ollama only if this script started it.
stop_ollama() {
  [ -z "$OLLAMA_PID" ] || kill "$OLLAMA_PID" 2>/dev/null || true
  OLLAMA_PID=""
}
