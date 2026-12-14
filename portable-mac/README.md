# Handschrift → LaTeX — portable für macOS

Läuft komplett von diesem Ordner aus (z. B. von einem USB-Stick) — es wird
**nichts auf dem Mac selbst installiert**: nichts in `/Applications`, kein
LaunchAgent, kein Systemdienst. Python und Ollama laufen hier als
eigenständige Programme ohne Installer/.pkg/.app.

Nur die Ollama-Engine funktioniert portabel (siehe Haupt-README — die
Claude-CLI-Engine braucht einen Login, der im macOS-Schlüsselbund des
jeweiligen Rechners liegt und sich daher nicht mit auf den Stick nehmen
lässt).

## Einrichtung (einmalig, braucht Internet)

1. Diesen ganzen `portable-mac`-Ordner auf den USB-Stick kopieren.
2. Darin `setup.command` per Doppelklick im Finder starten (oder im
   Terminal: `./setup.command`).

   Beim ersten Doppelklick blockiert macOS Gatekeeper das Skript eventuell
   kurz ("kann nicht geöffnet werden, da der Entwickler nicht verifiziert
   werden kann"). Dann im Finder rechtsklicken → **Öffnen** → nochmal
   bestätigen — das genügt einmalig.

   Das Setup lädt herunter:
   - ein eigenständiges Python (~25 MB, passend zu Intel/Apple Silicon)
   - Ollama als reines Programm, kein Installer (~190 MB)
   - das Vision-Modell `qwen2.5vl:7b` (~6 GB)

   Insgesamt werden knapp 7 GB freier Platz auf dem Stick gebraucht. Je nach
   Internetverbindung dauert das einige Minuten.

## Benutzung (danach, auch ohne Internet)

Auf jedem Mac, an dem der Stick steckt, `start.command` per Doppelklick
starten. Öffnet automatisch `http://127.0.0.1:8765` im Standardbrowser.
Terminal-Fenster schließen beendet Server und Ollama sauber.

## Update auf eine neue Version

`update.command` per Doppelklick starten (braucht Internet, dauert Sekunden).
Es lädt nur `app/index.html` und `app/server.py` neu von GitHub. Python,
Ollama, das Modell und dein Dokument (`app/dokument.json`, `app/autosaves/`)
bleiben, wie sie sind, es wird also nichts Großes neu heruntergeladen. Läuft
`start.command` gerade, danach das Fenster schließen und neu starten.

Ohne Internet geht es auch von Hand: die beiden Dateien
`portable-mac/app/index.html` und `portable-mac/app/server.py` aus dem Repo
holen und im Ordner `app/` auf dem Stick ersetzen.

## Hinweise

- Ein günstiger/langsamer USB-Stick bremst das Laden des Modells spürbar
  (USB 3.0 empfohlen).
- Funktioniert sowohl auf Apple Silicon (M-Chips) als auch auf Intel-Macs —
  das Setup erkennt die Architektur automatisch.
- Diese Ordner werden bei der Einrichtung angelegt und absichtlich **nicht**
  im Git-Repo mitgeführt (siehe `.gitignore`): `python-embed/`, `ollama/`,
  `models/`.
