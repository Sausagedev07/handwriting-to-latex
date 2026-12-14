# Handschrift → LaTeX — portable für Windows

Läuft komplett von diesem Ordner aus (z. B. von einem USB-Stick) — es wird
**nichts auf dem PC selbst installiert**: kein Eintrag im Startmenü, keine
Registry-Änderung, kein Programme-Ordner, kein Systemdienst. Python und
Ollama laufen hier als reine, eigenständige Programme ohne Installer.

Nur die Ollama-Engine funktioniert portabel (siehe Haupt-README — die
Claude-CLI-Engine braucht einen Login, der im Windows-Zugangsdatenspeicher des
jeweiligen PCs liegt und sich daher nicht mit auf den Stick nehmen lässt).

## Einrichtung (einmalig, braucht Internet)

1. Diesen ganzen `portable-windows`-Ordner auf den USB-Stick kopieren.
2. Darin `setup.ps1` ausführen:
   ```powershell
   powershell -ExecutionPolicy Bypass -File setup.ps1
   ```
   Das lädt herunter:
   - ein eigenständiges Python (~11 MB)
   - Ollama als reines Programm, kein Installer (~1,6 GB)
   - das Vision-Modell `qwen2.5vl:7b` (~6 GB)

   Insgesamt werden knapp 8 GB freier Platz auf dem Stick gebraucht. Je nach
   Internetverbindung dauert das Setup einige Minuten.

## Benutzung (danach, auch ohne Internet)

Auf jedem Windows-PC, an dem der Stick steckt, einfach `start.bat` per
Doppelklick starten. Öffnet automatisch `http://127.0.0.1:8765` im
Standardbrowser.

## Update auf eine neue Version

`update.bat` per Doppelklick starten (braucht Internet, dauert Sekunden). Es
lädt nur `app\index.html` und `app\server.py` neu von GitHub. Python,
Ollama, das Modell und dein Dokument (`app\dokument.json`, `app\autosaves\`)
bleiben, wie sie sind, es wird also nichts Großes neu heruntergeladen. Läuft
`start.bat` gerade, danach das Fenster schließen und neu starten.

Ohne Internet am Stick-PC geht es auch von Hand: die beiden Dateien
`portable-windows/app/index.html` und `portable-windows/app/server.py` aus dem
Repo holen und im Ordner `app\` auf dem Stick ersetzen.

## Hinweise

- Ein günstiger/langsamer USB-Stick bremst das Laden des Modells spürbar
  (USB 3.0 empfohlen).
- Ollama läuft, solange `start.bat` offen ist. Fenster schließen beendet alles
  wieder sauber.
- Diese Ordner werden bei der Einrichtung angelegt und absichtlich **nicht**
  im Git-Repo mitgeführt (siehe `.gitignore`): `python-embed/`, `ollama/`,
  `models/`.
