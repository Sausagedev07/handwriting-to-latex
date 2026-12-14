#!/usr/bin/env python3
"""Lokaler Server: Handschrift (Canvas/Upload) -> LaTeX.
Eingeschränkte Variante: nur die lokale Ollama-Engine, Modell fest verdrahtet
(siehe FIXED_MODEL unten) - kein Claude-CLI-Zugang, kein Umschalten des
Modells über die Oberfläche. Zum Ändern muss diese Datei bearbeitet werden.
"""
import base64
import json
import os
import re
import threading
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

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

OLLAMA_GENERATE_URL = "http://127.0.0.1:11434/api/generate"

# Festes Modell - nicht über die Oberfläche änderbar. Zum Wechseln hier
# anpassen und den Server neu starten.
FIXED_MODEL = "qwen2.5vl:7b"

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
        except Exception:
            print("[convert] ungültiges Bild im Request")
            self._send_json(400, {"error": "Ungültiges Bild."})
            return

        # mode "auto" (Knopf "Umwandeln"): Text und Formeln gemischt;
        # "text": reine Texterkennung; "latex": nur eine Formel (ältere Aufträge)
        mode = data.get("mode") or "latex"
        print(f"[convert] Bild empfangen, Modell={FIXED_MODEL}, Modus={mode} …")

        req_body = json.dumps({
            "model": FIXED_MODEL,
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
            self._send_json(502, {"error": f"Ollama meldet einen Fehler: {detail}"})
            return
        except urllib.error.URLError as exc:
            print(f"[convert] Ollama nicht erreichbar: {exc}")
            self._send_json(502, {"error": "Ollama läuft nicht auf Port 11434. Starte es mit: brew services start ollama"})
            return
        except TimeoutError:
            print("[convert] Ollama: Timeout nach 120s")
            self._send_json(504, {"error": "Das lokale Modell hat nicht rechtzeitig geantwortet (Timeout)."})
            return

        raw_text = result.get("response", "")
        print(f"[convert] Ollama-Antwort: {raw_text.strip()!r}")

        latex = clean_output(mode, raw_text)
        if not latex:
            self._send_json(500, {"error": "Kein Text erkannt." if mode != "latex" else "Das Modell hat keine LaTeX-Ausgabe geliefert."})
            return
        self._send_json(200, {"latex": latex})


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"Handschrift -> LaTeX (nur lokal, Modell: {FIXED_MODEL}) läuft auf http://127.0.0.1:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
