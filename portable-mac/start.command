#!/bin/bash
# Handschrift -> LaTeX: portabler Start (macOS) - keine Installation, laeuft
# komplett aus diesem Ordner, auch offline (nach einmaligem setup.command).

set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

OLLAMA_BIN="$(find "$ROOT/ollama" -type f -name "ollama" 2>/dev/null | head -1 || true)"
PY_BIN="$ROOT/python-embed/bin/python3"

if [ -z "${OLLAMA_BIN:-}" ] || [ ! -x "$PY_BIN" ]; then
  echo "Noch nicht eingerichtet. Bitte zuerst einmalig mit Internet ausfuehren:"
  echo "  ./setup.command"
  read -r -p "Enter zum Schliessen ... " _ || true
  exit 1
fi

export OLLAMA_MODELS="$ROOT/models"

echo "Starte Ollama ..."
"$OLLAMA_BIN" serve >/dev/null 2>&1 &
OLLAMA_PID=$!

cleanup() {
  kill "$OLLAMA_PID" 2>/dev/null || true
}
trap cleanup EXIT

sleep 2

echo "Oeffne Handschrift -> LaTeX im Browser ..."
open "http://127.0.0.1:8765"

"$PY_BIN" "$ROOT/app/server.py"
