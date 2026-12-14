# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

A small local web app: draw handwritten math on a canvas (or upload an image), convert it to LaTeX, and build up a multi-page document that exports to PDF or Word. There is no build system, no package manager, and no test suite — the frontend is a single self-contained HTML file (vanilla JS, MathJax from a CDN) and the backend is a Python **stdlib-only** HTTP server (`http.server`), no `requirements.txt`, no `pip install` needed.

The repo ships **four parallel copies** of essentially the same app, each a self-contained `index.html` + `server.py` pair:

| Path | Purpose |
|---|---|
| `index.html` + `server.py` | Main version: engine switch (local Ollama / Claude CLI), model dropdown |
| `portable-windows/app/` | Same as main, bundled with `setup.ps1`/`start.bat` for a no-install USB-stick launcher (downloads a portable Python + Ollama binary on first run) |
| `portable-mac/app/` | Same as main, `setup.command`/`start.command` equivalent for macOS (Intel + Apple Silicon) |
| `nur-lokal/` | Locked-down variant: no engine/model UI at all, Ollama-only, model hardcoded in `server.py` (`FIXED_MODEL`) |

Plus `ohne_ki.html`: a fully standalone, server-less page that recognizes single characters via geometric template matching (no model, no network) — deliberately much less accurate, kept as the zero-dependency fallback.

**There is no shared module between the four app copies.** A change to the frontend document/engine logic in `index.html` has to be manually copied into `portable-windows/app/index.html`, `portable-mac/app/index.html`, and (adapted, since it has no engine/model UI) `nur-lokal/index.html`. The same applies to `server.py`. When asked to change app behavior, check whether the change belongs in all four copies or is specific to one variant.

## Running / checking the app

```bash
python3 server.py          # main version, serves on http://127.0.0.1:8765
cd nur-lokal && python3 server.py
```

There's no linter or test suite; the closest thing to a sanity check after editing a server file is:

```bash
python3 -c "import py_compile; py_compile.compile('server.py', doraise=True)"
```

Ollama (local engine) must be running separately with a vision model pulled (default `qwen2.5vl:7b`). The Claude engine shells out to the `claude` CLI and needs no separate server.

**On macOS, install Ollama from [ollama.com](https://ollama.com/download/mac), not `brew install ollama`.** The Homebrew bottle has been observed to fail loading `qwen2.5vl` entirely (`error loading model: unknown model architecture: 'qwen25vl'`, `Failed to load mmproj model`) — it appears to be built without mmproj/CLIP (vision) support, while the official build works fine. Re-pulling the model does not fix it (same blob either way); reinstalling via the official package does. The portable-mac variant downloads its Ollama binary straight from `ollama/ollama`'s GitHub releases rather than Homebrew, so it's presumably unaffected, but this hasn't been directly confirmed with a real model pull.

## Architecture

**`server.py` (any copy): three routes, no framework.**
- `GET /` — serves the sibling `index.html`.
- `GET /models` — lists installed Ollama models (queries `http://127.0.0.1:11434/api/tags`) plus the fixed Claude model list; absent in `nur-lokal` (no model switch there). The Claude list is only filled (and `claude_available: true`) when `claude auth status` reports `loggedIn` (cached 60s); otherwise the frontend drops the Claude option. The engine/model row is always hidden and only opened via the ⚙︎ button top right (shown only when there is something to choose: Claude available or several Ollama models); the last chosen engine/model is kept in `localStorage` (`htl_engine`, `htl_model_<engine>`). In Klausurmodus the ⚙︎ button and row are hidden entirely.
- `POST /convert` — receives `{image, engine, model, mode}` (base64 PNG). The single "Umwandeln" button sends `mode: "auto"` → `MIXED_PROMPT`: text stays plain text, math comes back as LaTeX in `$...$`/`$$...$$` (normalized by `strip_mixed`), and the frontend renders it via `latexToHtml` (pure single formula → display math + MathLive editing; mixed → text with inline MathJax, edited as raw text). `mode: "text"` (`TEXT_PROMPT`) and anything else (`PROMPT`, single formula) remain for older queued jobs, dispatches to `_convert_via_ollama` or `_convert_via_claude`, returns `{latex}` or `{error}`. `nur-lokal/server.py` only has the Ollama path, with the model baked into `FIXED_MODEL` instead of taken from the request.

In `_convert_via_ollama`, `urllib.error.HTTPError` is caught *before* `URLError` (it's a subclass) and its body surfaced as the error message — Ollama itself returning a 500 (e.g. a model that fails to load) looks completely different from Ollama not running at all, and conflating the two (as an earlier version did) produces a misleading "Ollama isn't running" message when Ollama is up but erroring.

**Claude-engine subprocess gotchas** (in `_convert_via_claude`): the call runs `claude -p ... --model <model> --allowedTools Read --permission-mode bypassPermissions --allow-dangerously-skip-permissions --permission-prompts none --safe-mode`, with `stdin=subprocess.DEVNULL` and a sanitized `env` (`claude_subprocess_env()` strips `ANTHROPIC_DEFAULT_*_MODEL`). These exist because: without `--permission-prompts none`/`--allow-dangerously-skip-permissions` the call hangs waiting for a permission answer nothing will ever give it in a non-interactive subprocess; without the env stripping, a global `~/.claude/settings.json` `env` override (if one maps model aliases to a different/broken value) gets inherited and the call fails with `unrecognized_model`; `--safe-mode` skips the user's own hooks/plugins, which otherwise add tens of seconds per call. Don't remove these flags without understanding why each is there.

**`index.html` document model (main/portable variants; `nur-lokal` is the same minus the engine/model UI):**
- State is a `blocks` array (`{id, latex, image?}`), persisted to `localStorage` under key `htl_state_v3`. Only the **last** block ever carries an `image` — it's the only one still bound to the drawing canvas ("active" page). Earlier blocks are locked to their LaTeX text once a new page starts (handwriting isn't re-editable after that, by design).
- "Speichern & neue Seite" pushes a new empty block and clears the canvas; it does not delete or hide earlier blocks — the whole `blocks` array renders as one continuous document (no separate history/sidebar).
- Every block's rendered preview (`.previewMath`) is click-to-edit: clicking it swaps in an inline `<textarea>` pre-filled with that block's LaTeX, and blurring/Enter commits the edit back into both the raw-source `<textarea class="latexBox">` and the block's stored `latex`, then re-renders via MathJax. The raw-source textarea is hidden by default and toggled per page via its "LaTeX" button (`.docBlock.showSource`); the whole `.preview` box (also when empty) opens the overlay. Keep both edit paths (the source textarea and the click-on-preview overlay) writing through the same `commitLatex`/`block.latex` state rather than diverging.
- Auto-save is debounced (`scheduleAutoSave`, 500ms) and fires on every canvas stroke, upload, and textarea input — not just on explicit save. A page reload restores the last active block's canvas image and all blocks' text from `localStorage`.
- PDF export opens a new window with MathJax loaded fresh and calls `window.print()`; Word export builds an HTML string with the Office XML namespaces and downloads it with a `.doc` extension and `application/msword` MIME type (Word opens HTML-as-.doc natively; this is not a real `.docx`).

**Portable launchers** (`portable-windows/`, `portable-mac/`): `setup.*` downloads a self-contained Python (python.org embeddable zip on Windows, `astral-sh/python-build-standalone` on macOS) and a plain Ollama binary archive (not the installer) into local subfolders (`python-embed/`, `ollama/`, `models/` — all gitignored), so nothing touches the host system outside that folder; `OLLAMA_MODELS` is pointed at the local `models/` subfolder. `start.*` just launches both from there. The macOS Python download resolves the latest release via the GitHub API rather than a pinned URL — note that GitHub percent-encodes `+` in asset filenames as `%2B`, which the matching regex must account for.
