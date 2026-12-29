#!/bin/bash
# One-time setup for macOS: Python packages, frontend packages, Ollama and the model.
# Safe to run again. Finished steps are quick the second time.
set -euo pipefail
cd "$(dirname "$0")"

MODELS="qwen2.5:1.5b llama3.2:3b"
# The last Ollama release line that supports macOS 12 and 13.
OLD_MACOS_OLLAMA="v0.11.11"

command -v npm >/dev/null || { echo "Install Node.js 22 or newer first: https://nodejs.org"; exit 1; }
command -v python3 >/dev/null || { echo "Install Python 3 first: https://www.python.org"; exit 1; }

echo "1/4 Python packages (several minutes the first time)"
# PyTorch for Intel Macs needs Python 3.12, so uv fetches that version
# without changing the Python already installed on this Mac.
UV=.runtime/uv/bin/uv
mkdir -p .runtime
[ -x "$UV" ] || { python3 -m venv .runtime/uv && .runtime/uv/bin/pip install -q --disable-pip-version-check uv; }
[ -x backend/.venv/bin/python ] || "$UV" venv --seed --python 3.12 backend/.venv
# Only ready-made packages: building from source would need extra compilers.
"$UV" pip install --python backend/.venv/bin/python --only-binary :all: -r backend/requirements.txt

echo "2/4 Frontend packages"
(cd frontend && npm install --silent)

echo "3/4 Ollama"
if ! command -v ollama >/dev/null && [ ! -x .runtime/ollama/ollama ]; then
  if [ "$(sw_vers -productVersion | cut -d. -f1)" -ge 14 ]; then
    echo "Install Ollama from https://ollama.com/download, open it once, then run ./setup.sh again."
    exit 1
  fi
  url="https://github.com/ollama/ollama/releases/download/$OLD_MACOS_OLLAMA"
  mkdir -p .runtime/ollama
  curl -fL --progress-bar -o .runtime/ollama-darwin.tgz "$url/ollama-darwin.tgz"
  expected="$(curl -fsSL "$url/sha256sum.txt" | awk '/ollama-darwin.tgz/ {print $1}')"
  actual="$(shasum -a 256 .runtime/ollama-darwin.tgz | awk '{print $1}')"
  [ -n "$expected" ] && [ "$expected" = "$actual" ] || { echo "Checksum mismatch. Stopping."; exit 1; }
  tar xzf .runtime/ollama-darwin.tgz -C .runtime/ollama
  rm .runtime/ollama-darwin.tgz
fi

echo "4/4 AI models (about 3 GB the first time)"
source ./scripts/ollama.sh
start_ollama
for model in $MODELS; do "$OLLAMA" pull "$model"; done
stop_ollama

echo
echo "Setup finished. Start the app with: ./start.sh"
