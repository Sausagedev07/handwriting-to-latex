# Handschrift → LaTeX

Kleine lokale Web-App: Handschrift auf einer Zeichenfläche zeichnen (oder ein Bild
hochladen) und automatisch in LaTeX-Quellcode umwandeln lassen.

Es gibt zwei unabhängige Varianten in diesem Repo:

1. **Mit KI** (`index.html` + `server.py`) — deutlich genauer, braucht eine der
   beiden Engines:
   - **Lokales Modell über [Ollama](https://ollama.com)** — läuft komplett
     offline auf deinem Rechner, kein API-Key, keine Cloud.
   - **[Claude Code](https://claude.com/claude-code) CLI** — nutzt deinen
     bestehenden `claude`-Login, kein API-Key.

   Die Engine lässt sich in der Oberfläche jederzeit umschalten.

   Die Oberfläche hat zwei Spalten: links die Zeichenfläche/Upload, rechts ein
   fortlaufendes **Dokument**. "Speichern & neue Seite" übernimmt die aktuelle
   Seite ins Dokument und öffnet darunter eine neue, leere Seite — alles bleibt
   sichtbar als ein zusammenhängendes Dokument. Der LaTeX-Text jeder Seite
   bleibt jederzeit editierbar (z. B. um Tippfehler zu korrigieren), die
   Handschrift selbst aber nur, solange die Seite noch die aktuelle ist — einmal
   gespeichert, lässt sich nur noch der Text anpassen. Das ganze Dokument lässt
   sich als PDF (Browser-Druckdialog, mit gerenderter Formel) oder Word (.doc)
   exportieren. Alles wird nur lokal im Browser gespeichert (`localStorage`,
   inkl. laufendem Auto-Save), nicht auf dem Server.

2. **Ohne KI** (`ohne_ki.html`) — läuft komplett offline im Browser, keine
   Installation, kein Server nötig. Erkennung per klassischem Bild-Abgleich
   (Zeichen auf ein Raster normiert, mit generierten Schriftmustern verglichen)
   statt eines KI-Modells. Dadurch deutlich ungenauer, aber garantiert ohne
   jede externe Abhängigkeit.

3. **Nur lokal** ([`nur-lokal/`](nur-lokal/)) — eingeschränkte Variante ohne
   Claude-Zugang und ohne Engine-/Modellauswahl in der Oberfläche (Modell ist
   in `server.py` fest eingetragen). Gedacht, um das Tool weiterzugeben, ohne
   dass Einstellungen geändert oder ein Claude-Login genutzt werden können.
   Details in [nur-lokal/README.md](nur-lokal/README.md).

## Voraussetzungen

- Python 3.8 oder neuer (nur für die KI-Variante; `ohne_ki.html` braucht nur
  einen Browser)
- Für die lokale KI-Engine: [Ollama](https://ollama.com/download)
- Für die Claude-Engine: [Claude Code](https://claude.com/claude-code)
  installiert und eingeloggt

## Installation — macOS

> **Wichtig:** Ollama von [ollama.com](https://ollama.com/download/mac) installieren,
> **nicht** über `brew install ollama`. Der Homebrew-Build hat in der Praxis bei
> Vision-Modellen wie `qwen2.5vl` gefehlt (`error loading model: unknown model
> architecture` — der mitgelieferte `llama-server` wird dort offenbar ohne
> mmproj/CLIP-Unterstützung gebaut). Das offizielle Paket von ollama.com
> funktioniert zuverlässig.

```bash
# Ollama von https://ollama.com/download/mac installieren (Ollama.app nach
# /Applications ziehen, einmal starten), dann:
ollama pull qwen2.5vl:7b

# Repo klonen
git clone https://github.com/Sausagedev07/handwriting-to-latex.git
cd handwriting-to-latex

# Server starten
python3 server.py
```

Danach `http://127.0.0.1:8765` im Browser öffnen.

Für die Claude-Engine zusätzlich [Claude Code](https://claude.com/claude-code)
installieren und einmal `claude` ausführen, um dich einzuloggen — kein API-Key
nötig.

## Installation — Windows

```powershell
# Ollama für Windows installieren: https://ollama.com/download/windows
ollama pull qwen2.5vl:7b

# Repo klonen
git clone https://github.com/Sausagedev07/handwriting-to-latex.git
cd handwriting-to-latex

# Server starten
python server.py
```

Danach `http://127.0.0.1:8765` im Browser öffnen.

Für die Claude-Engine zusätzlich Claude Code für Windows installieren und
einmal `claude` ausführen, um dich einzuloggen.

> Hinweis: Falls `python` bei dir auf Python 2 zeigt, stattdessen `python3`
> bzw. `py -3` verwenden.

## Portabel von USB-Stick (Windows, ohne Installation auf dem PC)

Im Ordner [`portable-windows/`](portable-windows/) liegt eine Variante, die
komplett von einem USB-Stick läuft, ohne irgendetwas auf dem jeweiligen
Windows-PC zu installieren (kein Eintrag im Startmenü, keine
Registry-Änderung, kein Systemdienst). Einmalig mit Internet `setup.ps1`
ausführen, danach reicht `start.bat` — auch offline, auf jedem Windows-PC.
Details in der [portable-windows/README.md](portable-windows/README.md).

Nur die Ollama-Engine funktioniert dabei; die Claude-CLI-Engine braucht einen
Login, der im Zugangsdatenspeicher des jeweiligen PCs liegt und sich nicht
mit auf den Stick nehmen lässt.

## Portabel von USB-Stick (macOS, ohne Installation auf dem Mac)

Analog dazu liegt im Ordner [`portable-mac/`](portable-mac/) die gleiche
portable Variante für macOS: `setup.command` einmalig mit Internet
ausführen (lädt ein eigenständiges Python + Ollama als reines Programm,
kein Installer/.pkg/.app, + das Modell), danach reicht `start.command` —
auch offline, auf jedem Mac (Intel oder Apple Silicon). Details in der
[portable-mac/README.md](portable-mac/README.md).

## Ohne KI (komplett offline, ohne Installation)

`ohne_ki.html` einfach per Doppelklick im Browser öffnen. Kein Server, kein
Python, keine Installation — läuft sofort, auf macOS und Windows gleichermaßen.
Die Erkennungsqualität ist allerdings spürbar schlechter als bei den
KI-Varianten.

## Wie es funktioniert

- `index.html` — Zeichenfläche/Upload, Engine- und Modellauswahl, LaTeX-Ausgabe
  mit MathJax-Vorschau.
- `server.py` — winziger lokaler HTTP-Server (nur Python-Standardbibliothek,
  keine Abhängigkeiten). Leitet das gezeichnete Bild je nach gewählter Engine
  entweder an die lokale Ollama-API (`127.0.0.1:11434`) oder an die `claude`
  CLI weiter und schickt das LaTeX-Ergebnis zurück an die Seite.
- `ohne_ki.html` — eigenständige Seite ohne Server: normiert das gezeichnete
  Zeichen auf ein Raster und vergleicht es mit zur Laufzeit erzeugten
  Schriftmustern.

## Lizenz- und Datenschutz-Hinweise

- Dieses Repo enthält **keine** KI-Modelle, Modellgewichte oder sonstigen
  Binärdateien — nur den Code für Server und Oberfläche.
- Ollama lädt das Modell (standardmäßig `qwen2.5vl:7b`) bei Bedarf selbst
  herunter. Prüfe vor einer kommerziellen Nutzung die jeweils aktuellen
  Lizenzbedingungen auf der [Ollama-Modellseite](https://ollama.com/library/qwen2.5vl) —
  je nach Modellgröße/Version können unterschiedliche Lizenzen gelten.
- Die Claude-Engine nutzt deinen eigenen, bestehenden Claude-Code-Login; es
  werden keine Zugangsdaten in diesem Repo gespeichert oder übertragen.
- Gezeichnete/hochgeladene Bilder verlassen deinen Rechner nur, wenn du die
  Claude-Engine wählst (Anfrage an Anthropic über deinen eigenen Login); bei
  der Ollama-Engine und bei `ohne_ki.html` bleibt alles lokal.

## Lizenz

MIT — siehe [LICENSE](LICENSE).

## Entwicklung

Für Claude Code als Projekt eingerichtet: [CLAUDE.md](CLAUDE.md) beschreibt
Architektur und Besonderheiten für zukünftige Änderungen, die ausführliche
Entstehungsgeschichte (Entscheidungen, gefundene Bugs) steht in
[ENTWICKLUNG.md](ENTWICKLUNG.md).
