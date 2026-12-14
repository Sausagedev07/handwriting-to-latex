#!/usr/bin/env python3
"""Lokaler Server: Handschrift (Canvas/Upload) -> LaTeX.
Zwei wählbare Engines:
  - "ollama": lokales Vision-Modell über Ollama (keine Cloud, kein API-Key)
  - "claude": claude CLI (nutzt den bestehenden `claude`-Login, kein API-Key)
"""
import base64
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# Manche globalen ~/.claude/settings.json-Configs setzen diese env-Variablen, um
# Modell-Aliase (sonnet/opus/haiku) auf einen eigenen Proxy umzubiegen. Läuft der
# Proxy nicht (mehr), bricht jeder verschachtelte `claude`-Aufruf mit
# "unrecognized_model" ab. Für unseren eigenen Unterprozess entfernen wir das,
# damit die normalen Anthropic-Modelle verwendet werden.
_CLAUDE_SUBPROCESS_ENV_BLOCKLIST = (
    "ANTHROPIC_DEFAULT_SONNET_MODEL",
    "ANTHROPIC_DEFAULT_OPUS_MODEL",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL",
    "ANTHROPIC_DEFAULT_FABLE_MODEL",
)


def claude_subprocess_env():
    env = os.environ.copy()
    for key in _CLAUDE_SUBPROCESS_ENV_BLOCKLIST:
        env.pop(key, None)
    return env

HERE = Path(__file__).resolve().parent

# Das Dokument (alle Seiten) wird zusätzlich zum localStorage des Browsers hier
# auf der Festplatte gespeichert. So bleibt es erhalten, egal über welche
# Adresse/Port oder welches Gerät man die App öffnet, bis man es selbst löscht.
STATE_FILE = HERE / "dokument.json"
_state_lock = threading.Lock()


def read_state():
    with _state_lock:
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError):
            return None


# Nach jeder fertig umgewandelten Seite zusätzlich eine Sicherung in
# autosaves/ - es bleiben immer nur die letzten AUTOSAVE_KEEP, die älteste wird
# ersetzt. Wiederherstellen: gewünschte Datei als dokument.json kopieren.
AUTOSAVE_DIR = HERE / "autosaves"
AUTOSAVE_KEEP = 4


def write_autosave(state):
    import time
    with _state_lock:
        AUTOSAVE_DIR.mkdir(exist_ok=True)
        name = time.strftime("autosave-%Y-%m-%d_%H-%M-%S") + f"-{int(time.time() * 1000) % 1000:03d}.json"
        (AUTOSAVE_DIR / name).write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
        saves = sorted(AUTOSAVE_DIR.glob("autosave-*.json"))
        for old in saves[:-AUTOSAVE_KEEP]:
            old.unlink()


def write_state(state):
    tmp = STATE_FILE.with_suffix(".json.tmp")
    with _state_lock:
        tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, STATE_FILE)
PORT = 8765

OLLAMA_TAGS_URL = "http://127.0.0.1:11434/api/tags"
OLLAMA_GENERATE_URL = "http://127.0.0.1:11434/api/generate"
DEFAULT_OLLAMA_MODEL = "qwen2.5vl:7b"
CLAUDE_MODELS = ["sonnet", "opus", "haiku"]
DEFAULT_CLAUDE_MODEL = "sonnet"

PROMPT = (
    "You are an OCR system for handwritten mathematical formulas on a plain white background. "
    "The handwriting uses ordinary Latin letters (a, b, c, x, y, z, ...) and digits (0-9) in a "
    "typical algebra/calculus context - prefer common Latin letters like x, y, z over visually "
    "similar Greek letters unless a Greek letter is clearly and unambiguously intended. "
    "Transcribe the formula faithfully into LaTeX source. "
    "Output ONLY the raw LaTeX code: no markdown code fences, no \\[ \\] or \\( \\) wrappers, "
    "no surrounding $ or $$, no explanation, nothing else - just the bare LaTeX expression."
)


TEXT_PROMPT = (
    "You are an OCR system for handwritten text on a plain white background. "
    "The text is most likely German. Transcribe exactly what is written, as plain text. "
    "Do NOT convert anything to LaTeX or math notation - keep numbers and symbols as the "
    "plain characters that were written. "
    "Output ONLY the transcribed text: no markdown, no code fences, no quotes, no explanation."
)


# Standard für den Knopf "Umwandeln": gemischte Notizen. Text bleibt Text,
# Mathematik kommt als LaTeX in $...$ bzw. $$...$$ - die Seite rendert beides.
MIXED_PROMPT = (
    "You are an OCR system for handwritten notes on a plain white background. "
    "The notes may mix ordinary text (most likely German) and mathematics. "
    "Transcribe everything that is written, top to bottom, keeping each line as its own line. "
    "Write words and sentences as plain text, exactly as written (labels like 'Nr 1' or "
    "'Aufgabe 2' are text, not math). "
    "Write every mathematical expression (fractions, equations, terms, variables, exponents, "
    "roots, calculations) as LaTeX wrapped in dollar signs. A line that contains only a formula "
    "is wrapped in $$...$$, e.g. $$\\frac{4}{12}$$; a formula inside a sentence uses $...$. "
    "A horizontal bar with something above and below it is a fraction (\\frac). "
    "Prefer common Latin letters like x, y, z over visually similar Greek letters. "
    "Output ONLY the transcription: no markdown, no code fences, no quotes, no explanation."
)


def strip_mixed(text: str) -> str:
    text = strip_text_fences(text)
    # \[ \] und \( \) in die $-Schreibweise umwandeln, die die Seite rendert.
    text = re.sub(r"\\\[\s*(.*?)\s*\\\]", lambda m: "$$" + m.group(1) + "$$", text, flags=re.S)
    text = re.sub(r"\\\(\s*(.*?)\s*\\\)", lambda m: "$" + m.group(1) + "$", text, flags=re.S)
    return text.strip()


def prompt_for(mode):
    return {"text": TEXT_PROMPT, "auto": MIXED_PROMPT}.get(mode, PROMPT)


def clean_output(mode, raw):
    if mode == "text":
        return strip_text_fences(raw)
    if mode == "auto":
        return strip_mixed(raw)
    return strip_fences(raw)


def strip_text_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```[a-z]*\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def strip_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:latex|tex)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    text = text.strip()
    text = re.sub(r"^\\\[\s*", "", text)
    text = re.sub(r"\s*\\\]$", "", text)
    text = re.sub(r"^\\\(\s*", "", text)
    text = re.sub(r"\s*\\\)$", "", text)
    text = text.strip()
    if text.startswith("$$") and text.endswith("$$"):
        text = text[2:-2].strip()
    elif text.startswith("$") and text.endswith("$"):
        text = text[1:-1].strip()
    return text


# Die Claude-Engine wird nur angeboten, wenn die `claude` CLI installiert und
# eingeloggt ist (`claude auth status` -> "loggedIn": true). Das Ergebnis wird
# kurz zwischengespeichert, damit nicht jeder Seitenaufruf die CLI startet.
_claude_check = {"at": 0.0, "ok": False}
CLAUDE_CHECK_TTL = 60


def claude_cli_available():
    now = time.time()
    if now - _claude_check["at"] < CLAUDE_CHECK_TTL:
        return _claude_check["ok"]
    ok = False
    if shutil.which("claude"):
        try:
            result = subprocess.run(
                ["claude", "auth", "status"],
                capture_output=True, text=True, stdin=subprocess.DEVNULL,
                env=claude_subprocess_env(), timeout=15,
            )
            ok = bool(json.loads(result.stdout or "{}").get("loggedIn"))
        except Exception as exc:
            print(f"[models] claude auth status fehlgeschlagen: {exc!r}")
    _claude_check.update(at=now, ok=ok)
    return ok


def list_ollama_models():
    try:
        with urllib.request.urlopen(OLLAMA_TAGS_URL, timeout=3) as resp:
            data = json.loads(resp.read())
        names = [m["name"] for m in data.get("models", [])]
        return names or [DEFAULT_OLLAMA_MODEL]
    except Exception:
        return []


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/state":
            self._send_json(200, read_state() or {"blocks": None})
            return
        if self.path == "/":
            html = (HERE / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return
        if self.path == "/models":
            ollama_models = list_ollama_models()
            claude_ok = claude_cli_available()
            self._send_json(200, {
                "ollama": ollama_models,
                "claude": CLAUDE_MODELS if claude_ok else [],
                "claude_available": claude_ok,
                "defaults": {
                    "ollama": ollama_models[0] if ollama_models else DEFAULT_OLLAMA_MODEL,
                    "claude": DEFAULT_CLAUDE_MODEL,
                },
            })
            return
        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        if self.path == "/state":
            try:
                length = int(self.headers.get("Content-Length", 0))
                state = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(state, dict) or not isinstance(state.get("blocks"), list):
                    raise ValueError("blocks fehlt")
                autosave = bool(state.pop("autosave", False))
                write_state(state)
                if autosave:
                    write_autosave(state)
                self._send_json(200, {"ok": True})
            except Exception as exc:
                print(f"[state] Speichern fehlgeschlagen: {exc!r}")
                self._send_json(400, {"error": str(exc)})
            return
        if self.path != "/convert":
            self.send_response(404)
            self.end_headers()
            return
        try:
            self._handle_convert()
        except Exception as exc:  # last-resort safety net so the browser never hangs forever
            print(f"[convert] unerwarteter Fehler: {exc!r}")
            try:
                self._send_json(500, {"error": f"Server-Fehler: {exc}"})
            except Exception:
                pass

    def _handle_convert(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw)
            image_b64 = data["image"].split(",", 1)[1]
            image_bytes = base64.b64decode(image_b64)
        except Exception:
            print("[convert] ungültiges Bild im Request")
            self._send_json(400, {"error": "Ungültiges Bild."})
            return

        engine = data.get("engine", "ollama")
        # mode "auto" (Knopf "Umwandeln"): Text und Formeln gemischt;
        # "text": reine Texterkennung; "latex": nur eine Formel (ältere Aufträge)
        mode = data.get("mode") or "latex"
        model = data.get("model") or (DEFAULT_OLLAMA_MODEL if engine == "ollama" else DEFAULT_CLAUDE_MODEL)

        print(f"[convert] Bild empfangen, Engine={engine}, Modell={model}, Modus={mode} …")

        if engine == "claude":
            latex, error = self._convert_via_claude(image_bytes, model, mode)
        else:
            latex, error = self._convert_via_ollama(image_b64, model, mode)

        if error:
            self._send_json(error[0], {"error": error[1]})
            return
        if not latex:
            self._send_json(500, {"error": "Kein Text erkannt." if mode != "latex" else "Keine LaTeX-Ausgabe erhalten."})
            return
        self._send_json(200, {"latex": latex})

    def _convert_via_ollama(self, image_b64, model, mode="latex"):
        req_body = json.dumps({
            "model": model,
            "prompt": prompt_for(mode),
            "images": [image_b64],
            "stream": False,
            "options": {"temperature": 0},
        }).encode("utf-8")
        req = urllib.request.Request(
            OLLAMA_GENERATE_URL,
            data=req_body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                result = json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")
            print(f"[convert] Ollama-Fehler {exc.code}: {body}")
            try:
                detail = json.loads(body).get("error", body)
            except Exception:
                detail = body
            return None, (502, f"Ollama meldet einen Fehler: {detail}")
        except urllib.error.URLError as exc:
            print(f"[convert] Ollama nicht erreichbar: {exc}")
            return None, (502, "Ollama läuft nicht auf Port 11434. Starte es mit: brew services start ollama")
        except TimeoutError:
            print("[convert] Ollama: Timeout nach 120s")
            return None, (504, "Das lokale Modell hat nicht rechtzeitig geantwortet (Timeout).")

        raw_text = result.get("response", "")
        print(f"[convert] Ollama-Antwort: {raw_text.strip()!r}")
        return clean_output(mode, raw_text), None

    def _convert_via_claude(self, image_bytes, model, mode="latex"):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            (tmp_path / "input.png").write_bytes(image_bytes)
            prompt = "Read the image at ./input.png. " + (prompt_for(mode))
            try:
                result = subprocess.run(
                    [
                        "claude", "-p", prompt,
                        "--model", model,
                        "--allowedTools", "Read",
                        "--permission-mode", "bypassPermissions",
                        "--allow-dangerously-skip-permissions",
                        "--permission-prompts", "none",
                        "--safe-mode",
                        "--output-format", "text",
                    ],
                    cwd=str(tmp_path),
                    capture_output=True,
                    text=True,
                    stdin=subprocess.DEVNULL,
                    env=claude_subprocess_env(),
                    timeout=90,
                )
            except subprocess.TimeoutExpired:
                print("[convert] claude CLI: Timeout nach 90s")
                return None, (504, "Claude CLI hat nicht rechtzeitig geantwortet (Timeout).")
            except FileNotFoundError:
                print("[convert] claude CLI nicht gefunden")
                return None, (500, "`claude` CLI nicht gefunden. Ist Claude Code installiert und im PATH?")

        print(f"[convert] claude CLI beendet mit Code {result.returncode}")
        if result.stderr.strip():
            print(f"[convert] stderr: {result.stderr.strip()}")
        print(f"[convert] stdout: {result.stdout.strip()!r}")

        if result.returncode != 0:
            err = (result.stderr or result.stdout or "unbekannter Fehler").strip()
            return None, (500, f"claude CLI Fehler: {err}")

        return clean_output(mode, result.stdout), None


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"Handschrift -> LaTeX läuft auf http://127.0.0.1:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
