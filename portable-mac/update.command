#!/bin/bash
# Handschrift -> LaTeX: App auf den neuesten Stand bringen (portable macOS)
#
# Laedt nur die zwei App-Dateien (app/index.html, app/server.py) neu von
# GitHub (Branch main). Python, Ollama, das Modell und dein Dokument
# (app/dokument.json, app/autosaves/) bleiben unangetastet.
# Braucht Internet, dauert nur ein paar Sekunden.

set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP="$ROOT/app"
BASE="https://raw.githubusercontent.com/Sausagedev07/handwriting-to-latex/main/portable-mac/app"
FILES="index.html server.py"

echo "== Handschrift -> LaTeX: Update =="

fail() {
  echo ""
  echo "Update fehlgeschlagen - die alte Version ist unveraendert geblieben."
  for f in $FILES; do rm -f "$APP/$f.neu"; done
  read -r -p "Enter zum Schliessen ... " _ || true
  exit 1
}

for f in $FILES; do
  echo "Lade $f ..."
  curl -fsSL "$BASE/$f" -o "$APP/$f.neu" || fail
  size=$(wc -c < "$APP/$f.neu" | tr -d ' ')
  [ "$size" -ge 1000 ] || fail
done

for f in $FILES; do
  mv -f "$APP/$f.neu" "$APP/$f" || fail
done

echo ""
echo "Fertig. Falls start.command gerade laeuft: Fenster schliessen und neu"
echo "starten, danach die Seite im Browser neu laden."
echo Built by Paul (sausagedev07)
read -r -p "Enter zum Schliessen ... " _ || true
