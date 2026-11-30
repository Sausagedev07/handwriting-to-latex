# Handschrift → LaTeX — nur lokal

Eingeschränkte Variante der Hauptversion: **kein Claude-CLI-Zugang**, und das
Modell lässt sich **nicht über die Oberfläche ändern** — es gibt gar keine
Engine- oder Modellauswahl mehr. Gedacht für Situationen, in denen jemand das
Tool nutzen soll, ohne Einstellungen ändern oder auf einen Claude-Login
zugreifen zu können.

Alles andere ist identisch zur Hauptversion: Zeichenfläche/Upload, Dokument
mit fortlaufenden Seiten, Speichern & neue Seite, Tippfehler-Korrektur,
Export als PDF/Word, Auto-Save.

## Benutzung

Voraussetzung: [Ollama](https://ollama.com) installiert und das Modell
`qwen2.5vl:7b` heruntergeladen (siehe Haupt-README für die Installation pro
Betriebssystem).

```bash
cd nur-lokal
python3 server.py   # unter Windows: python server.py
```

Danach `http://127.0.0.1:8765` im Browser öffnen.

## Modell ändern

Das Modell ist in `server.py` fest als `FIXED_MODEL` eingetragen. Zum Ändern
diese Datei bearbeiten und den Server neu starten — eine Änderung über die
Oberfläche ist absichtlich nicht vorgesehen.
