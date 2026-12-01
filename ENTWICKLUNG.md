# Entwicklungsdokumentation

Chronologischer Verlauf, wie dieses Projekt entstanden ist — Entscheidungen,
gefundene Bugs und warum der Code so aussieht, wie er aussieht. Für die
reine "wie benutze ich das"-Doku siehe [README.md](README.md), für
Architektur-Hinweise für Claude Code siehe [CLAUDE.md](CLAUDE.md).

## 1. Ausgangspunkt: Handschrift → LaTeX über die `claude`-CLI

Erste Version: `index.html` (Zeichenfläche + Upload) und `server.py` (ein
winziger `http.server`-basierter Server ohne Abhängigkeiten). Die Umwandlung
lief über einen `subprocess`-Aufruf der bereits installierten `claude`-CLI
(`claude -p "..." --allowedTools Read ...`), damit kein eigener API-Key
nötig ist — es nutzt den bestehenden Login des Nutzers.

In der Sandbox-Umgebung dieser Konversation war `claude` nicht eingeloggt,
weshalb erste Tests dort fehlschlugen; der Nutzer hat es stattdessen in
seinem eigenen Terminal getestet.

## 2. Debugging: Server reagierte nicht

Erster Praxistest beim Nutzer: der Server schien "nichts zu tun". Ursache
war fehlendes Logging — `server.py` wurde um ausführliche `print()`-Zeilen
pro Request/Fehler ergänzt, damit sichtbar wird, wo es hängt.

## 3. Variante ganz ohne KI: `ohne_ki.html`

Nutzerwunsch: eine Version komplett ohne KI-Modell. Umgesetzt als
eigenständige, serverlose Seite: jedes gezeichnete Zeichen wird auf ein
festes Raster normiert und per einfachem Pixel-Abgleich (kein ML, keine
künstliche Intelligenz) gegen zur Laufzeit aus Systemschriften erzeugte
Referenzmuster verglichen. Bewusst klar kommuniziert, dass die
Erkennungsgenauigkeit dadurch spürbar schlechter ist als mit einem Modell —
das ist der Preis für "keine Abhängigkeit".

## 4. Lokales KI-Modell statt Cloud: Ollama

Nutzerwunsch: KI ja, aber ganz lokal ohne Cloud-Anbindung. Ollama installiert
(`brew install ollama`), Vision-Modell `qwen2.5vl:7b` heruntergeladen,
`server.py` auf die Ollama-HTTP-API (`127.0.0.1:11434/api/generate`)
umgestellt.

## 5. Engine-Switch: lokal **und** Claude CLI, mit Modellwahl

Rückmeldung "Ollama ist Mist" (zu ungenau in dem Moment) führte dazu, dass
beide Engines parallel verfügbar gemacht wurden: ein Dropdown für
Engine (Lokal/Claude) und ein zweites für das jeweilige Modell, dynamisch
befüllt über einen neuen `GET /models`-Endpunkt.

**Bug:** Die LaTeX-Ausgabe hatte keine `$`-Begrenzer. Fix: `$...$` wird jetzt
explizit um den Text gelegt, bevor er angezeigt/kopiert wird.

**Bug (deutlich kniffliger):** Die Claude-Engine hing bei jedem Aufruf bis
zum Timeout. Ursache nach Eingrenzung über mehrere Ebenen (Sandbox-Test,
echtes Terminal, direkter `claude -p`-Testaufruf, `env`-Diff): die globale
`~/.claude/settings.json` des Nutzers enthielt einen `env`-Block, der
Modell-Aliase (`sonnet`/`opus`/...) auf Platzhalter-IDs eines nicht mehr
laufenden lokalen Proxys umbog — das betraf *jeden* `claude`-Aufruf auf dem
Rechner, nicht nur diesen Server. Mit Zustimmung des Nutzers wurde dieser
`env`-Block aus der globalen Datei entfernt (sonst nichts an der Datei
geändert). Zusätzlich bekam der `claude`-Subprocess-Aufruf
`--allow-dangerously-skip-permissions`, `--permission-prompts none` (sonst
hängt ein nicht-interaktiver Aufruf auf einen nie beantworteten
Permission-Prompt) und `--safe-mode` (überspringt Hooks/Plugins des Nutzers,
die sonst pro Aufruf mehrere Sekunden Overhead verursachten).

## 6. GitHub-Repository

Auf Wunsch ein öffentliches Repo erstellt
([github.com/Sausagedev07/handwriting-to-latex](https://github.com/Sausagedev07/handwriting-to-latex)),
MIT-lizenziert. Vor dem ersten Push wurden alle Dateien auf personenbezogene
Daten (Namen, Pfade, E-Mail) durchsucht — keine gefunden. Der Git-Autor ist
die GitHub-Noreply-Adresse des Accounts, keine echte Identität.

## 7. Portable Variante für Windows (USB-Stick, keine Installation)

Anforderung: alles soll auch von einem USB-Stick laufen, ohne irgendetwas
auf dem jeweiligen PC zu installieren. Ollama ist als reines ZIP (kein
Installer) ca. 1,6 GB groß — zu groß fürs Repo. Lösung:
`portable-windows/setup.ps1` lädt bei Bedarf ein eigenständiges Python
(python.org-Embeddable-Paket) und das Ollama-ZIP direkt vom PC des Nutzers
herunter (einmalig, mit Internet), beides landet nur im mitgebrachten Ordner
selbst. `start.bat` startet danach beides offline. Diese Variante konnte
hier nicht selbst getestet werden (kein Windows verfügbar) — nur die
Download-URLs wurden vorab per `curl -I` verifiziert.

## 8. Portable Variante für macOS — echt getestet, Bug gefunden

Analog für macOS gebaut (`portable-mac/setup.command` /
`start.command`), diesmal aber vollständig lokal durchgetestet (Python-Setup,
Ollama-Extraktion, Server-Start, Modell-Pfad-Isolierung). Dabei ein
tatsächlicher Bug gefunden und behoben: die Auflösung der neuesten
Python-Build-URL über die GitHub-API scheiterte, weil GitHub das `+` im
Dateinamen (`cpython-3.12.16+...`) als `%2B` kodiert — der Regex suchte nach
einem literalen `+`. Nach dem Fix lief der komplette Ablauf isoliert vom
Rest des Systems durch (verifiziert, dass Ollama-Modelle nur im
mitgebrachten Ordner landen, nicht in `~/.ollama`).

## 9. UI: Verlauf mit Speichern/Laden/Export

Umbau der Oberfläche auf drei Spalten: Eingabe (Zeichenfläche), Ausgabe
(editierbares LaTeX + Vorschau), Verlauf (Liste gespeicherter Seiten). Ein
"Speichern & neue Seite"-Knopf legte die aktuelle Seite im Verlauf ab und
öffnete eine leere; ein Klick auf einen Verlaufseintrag speicherte die
aktuelle Seite automatisch zuerst und lud den alten Eintrag (inkl. Bild und
LaTeX) zum Weiterbearbeiten. Export des gesamten Verlaufs als PDF
(Browser-Druckdialog) oder Word (`.doc`-Datei über HTML-Export-Trick, da
eine echte `.docx` ohne zusätzliche Bibliothek nicht praktikabel ist).

## 10. Auto-Save

Nutzerwunsch: das Geschriebene soll automatisch gespeichert werden, nicht
erst beim expliziten Klick. Eingebaut: ein debounced Auto-Save (500ms), der
bei jedem Strich, Upload und jeder Texteingabe greift und Zustand inkl.
`activeId` in `localStorage` ablegt; ein Reload stellt den zuletzt offenen
Entwurf automatisch wieder her, statt mit einer leeren Seite zu starten.

## 11. Umbau: Verlauf-Sidebar raus, stattdessen ein fortlaufendes Dokument

Der Verlauf als separate Spalte mit anklickbaren/bearbeitbaren alten
Zeichnungen sollte komplett verschwinden. Neues Modell: ein `blocks`-Array,
bei dem **nur der letzte Block** noch mit der Zeichenfläche verbunden ist;
"Speichern & neue Seite" hängt einen neuen leeren Block ans Ende des
sichtbaren Dokuments an. Der LaTeX-Text jedes Blocks bleibt dauerhaft
editierbar (Tippfehler korrigierbar), die Handschrift aber nur so lange die
Seite noch aktiv ist — einmal eine neue Seite begonnen, verliert der alte
Block sein Bild und ist nur noch als Text änderbar. Export läuft seitdem
über das gesamte `blocks`-Array statt über einen separaten Verlaufs-Klick.

## 12. Eingeschränkte Variante: `nur-lokal/`

Anforderung: eine zweite, abgespeckte Version ohne Claude-Zugang, bei der
sich das Modell nicht über die Oberfläche ändern lässt. Neuer Ordner
`nur-lokal/` mit eigener `index.html` (keine Engine-/Modell-Auswahl im
Markup) und eigener, vereinfachter `server.py` (kein Claude-Codepfad, kein
`/models`-Endpunkt, Modell als `FIXED_MODEL`-Konstante im Code). Bewusst als
Ordner im selben Repo statt als eigenes Repo, konsistent mit den anderen
Varianten.

## 13. Kurzer LAN-Test fürs iPad

Auf Wunsch wurde der Server testweise auf `0.0.0.0` statt `127.0.0.1`
gebunden, damit er vom iPad im selben WLAN erreichbar war (LAN-IP per
Python-Socket-Trick ermittelt und ausgegeben). Ausdrücklich nur als
Testaufbau gedacht — nach dem Test wieder auf `127.0.0.1` zurückgesetzt,
nie nach GitHub gepusht.

## 14. Korrektur direkt in der Formel-Vorschau

Letzte Anforderung: Erkennungsfehler direkt in der gerenderten
Formel-Vorschau beheben können (nicht nur im LaTeX-Quelltext-Feld darüber).
Umgesetzt als Klick-zum-Bearbeiten: ein Klick auf die gerenderte Formel
blendet an genau der Stelle ein vorausgefülltes, fokussiertes Textfeld ein;
Enter bzw. Fokusverlust übernimmt den Text zurück in den Block und das
Quelltext-Feld und rendert neu. In allen vier App-Kopien (Haupt, Windows- und
macOS-portable, `nur-lokal`) übernommen.

## 15. CLAUDE.md / Entwicklungsdoku; echter Ollama-Bug behoben

Projekt als Claude-Code-Projekt eingerichtet (`CLAUDE.md`) und diese Datei
angelegt. Kurz danach, beim Kopieren der lokal bereits installierten
Ollama-Instanz in `portable-mac/`, kam zusätzlich ein konkreter Fehler beim
echten Testen zutage: die Umwandlung schlug mit "Ollama läuft nicht auf Port
11434" fehl, obwohl Ollama lief. Eingrenzung ergab zwei Ursachen:

1. **Irreführende Fehlermeldung in `server.py`:** `urllib.error.HTTPError`
   ist eine Unterklasse von `URLError` und wurde deshalb fälschlich als
   "Ollama nicht erreichbar" behandelt, obwohl Ollama lief, aber selbst einen
   Fehler zurückgab. Fix: `HTTPError` wird jetzt zuerst abgefangen und die
   tatsächliche Ollama-Fehlermeldung durchgereicht (in allen vier
   `server.py`-Kopien).
2. **Echter Bug, nicht im eigenen Code:** Die per `brew install ollama`
   installierte Version konnte `qwen2.5vl` grundsätzlich nicht laden
   (`error loading model: unknown model architecture: 'qwen25vl'`,
   `Failed to load mmproj model`) — auch nach Neu-Pull des Modells (gleicher
   Blob-Hash wie vorher, also kein Download-/Korruptionsproblem) und mit
   `OLLAMA_NEW_ENGINE=1`. Der Homebrew-Bottle fehlt offenbar die
   mmproj/CLIP-Unterstützung für Vision-Modelle, die der Build von
   ollama.com mitbringt. Lösung: Homebrew-Ollama deinstalliert, stattdessen
   das offizielle `Ollama.app` von ollama.com installiert (Modelle unter
   `~/.ollama` blieben dabei erhalten) — danach lief die Umwandlung
   fehlerfrei. README auf diesen Hinweis aktualisiert
   (`brew install ollama` wird für macOS nicht mehr empfohlen). Die
   portable-mac-Variante war davon vermutlich nicht betroffen, da sie das
   offizielle Release-Archiv direkt von GitHub lädt statt über Homebrew.

## Offen gebliebene Abzweigung: Design-Canvas

Es gab einen kurzen Versuch, parallel ein visuelles Redesign der Oberfläche
als Claude-Design-Canvas-Artefakt zu entwerfen (eigenständiges
Farb-/Typografie-Konzept, Mockup). Dieser Strang wurde vom Nutzer per
Themenwechsel (USB-Stick-Frage) unterbrochen, bevor ein Artboard geschrieben
wurde, und seitdem nicht wieder aufgenommen — es existiert kein fertiges
Design-Artefakt dazu, nur die tatsächlich gebaute und oben dokumentierte
Oberfläche.
