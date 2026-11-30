#!/bin/bash
# Handschrift -> LaTeX: einmaliges portables Setup (macOS)
#
# Laedt ein eigenstaendiges Python und Ollama (jeweils als reines Archiv,
# kein Installer/.pkg/.app) sowie das Vision-Modell in diesen Ordner herunter.
# Danach laeuft alles komplett von hier aus (z. B. von einem USB-Stick) -
# ohne dass irgendetwas auf dem Mac selbst installiert wird (keine Programme
# in /Applications, kein LaunchAgent, kein Systemdienst).
#
# Einmalig mit Internetverbindung ausfuehren (Doppelklick im Finder, oder im
# Terminal: ./setup.command).
#
# Danach reicht start.command, auch ohne Internet.

set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY_DIR="$ROOT/python-embed"
OLLAMA_DIR="$ROOT/ollama"
MODELS_DIR="$ROOT/models"

echo "== Handschrift -> LaTeX: portables Setup (macOS) =="

ARCH="$(uname -m)"
PY_ARCH="x86_64"
if [ "$ARCH" = "arm64" ]; then
  PY_ARCH="aarch64"
fi

if [ ! -d "$PY_DIR" ]; then
  echo "[1/3] Suche aktuelles portables Python fuer $ARCH ..."
  PY_URL="$(curl -s https://api.github.com/repos/astral-sh/python-build-standalone/releases/latest \
    | grep -o "\"browser_download_url\": *\"[^\"]*cpython-3\.12\.[0-9]*%2B[0-9]*-${PY_ARCH}-apple-darwin-install_only\.tar\.gz\"" \
    | head -1 | sed -E 's/.*"(https:[^"]+)".*/\1/')"
  if [ -z "$PY_URL" ]; then
    echo "Konnte die Python-Download-URL nicht ermitteln. Abbruch." >&2
    exit 1
  fi
  echo "      lade herunter (~25 MB) ..."
  curl -L "$PY_URL" -o "$ROOT/_python.tar.gz"
  mkdir -p "$PY_DIR"
  tar -xzf "$ROOT/_python.tar.gz" -C "$PY_DIR" --strip-components=1
  rm "$ROOT/_python.tar.gz"
  echo "      fertig."
else
  echo "[1/3] Python bereits vorhanden, ueberspringe."
fi

if [ ! -d "$OLLAMA_DIR" ]; then
  echo "[2/3] Lade Ollama herunter (~190 MB) ..."
  mkdir -p "$OLLAMA_DIR"
  curl -L "https://github.com/ollama/ollama/releases/latest/download/ollama-darwin.tgz" -o "$ROOT/_ollama.tgz"
  tar -xzf "$ROOT/_ollama.tgz" -C "$OLLAMA_DIR"
  rm "$ROOT/_ollama.tgz"
  xattr -dr com.apple.quarantine "$OLLAMA_DIR" 2>/dev/null || true
  echo "      fertig."
else
  echo "[2/3] Ollama bereits vorhanden, ueberspringe."
fi

mkdir -p "$MODELS_DIR"

OLLAMA_BIN="$(find "$OLLAMA_DIR" -type f -name "ollama" | head -1)"
if [ -z "$OLLAMA_BIN" ]; then
  echo "Konnte die ollama-Programmdatei im heruntergeladenen Archiv nicht finden. Abbruch." >&2
  exit 1
fi
chmod +x "$OLLAMA_BIN"

echo "[3/3] Lade das Vision-Modell herunter (qwen2.5vl:7b, ~6 GB) ..."
export OLLAMA_MODELS="$MODELS_DIR"
"$OLLAMA_BIN" serve >/dev/null 2>&1 &
SERVE_PID=$!
sleep 3
"$OLLAMA_BIN" pull qwen2.5vl:7b
kill "$SERVE_PID" 2>/dev/null || true

echo ""
echo "Fertig! Ab jetzt reicht start.command - auch ohne Internetverbindung."
read -r -p "Enter zum Schliessen ... " _ || true
