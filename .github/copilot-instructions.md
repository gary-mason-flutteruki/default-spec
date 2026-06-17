# SpecBuilder — Copilot Instructions

## What This Is

A single-file PyQt6 desktop application (`specbuilder/main.py`) that provides a WYSIWYG Markdown editor pre-loaded with spec templates, paired with a local Ollama AI assistant and voice input via faster-whisper. All AI processing targets `localhost:11434` only — nothing leaves the machine.

## Running & Installing

The easiest way to run the app is via the provided scripts — they create a `.venv` in the project root, install dependencies, and launch the app:

```bash
# macOS / Linux
./run.sh

# Windows
run.bat
```

Or manually:

```bash
# Install dependencies
pip3 install -r specbuilder/requirements.txt

# Run the app
python3 specbuilder/main.py
```

**Ollama must be running** before launching for AI features to work:
```bash
ollama serve
ollama pull gemma4:e2b   # default model
```

## Tests

```bash
# Run all tests
python3 -m pytest tests/ -v

# Run a single test
python3 -m pytest tests/test_foo.py::test_bar -v
```

Tests live in `tests/`. GUI logic is primarily covered by manual acceptance testing (see `specbuilder.spec.md` §5); automated tests focus on non-GUI logic.

## Architecture

The entire application is **one file**: `specbuilder/main.py`. All classes, prompts, and constants live there.

**Key classes:**
- `OllamaStreamWorker(QThread)` — streams tokens from Ollama `/api/chat` via `urllib`; emits `token`, `finished`, `errored` signals
- `VoiceRecorderWorker(QThread)` — captures mic audio in chunks until `stop()` is called; emits a numpy float32 array at 16 kHz
- `WhisperWorker(QThread)` — transcribes audio using a cached `faster-whisper` model; model is loaded once per session into `_whisper_model_cache`

**Template files** are resolved relative to `main.py`'s parent directory:
- `../project-spec-template.md` — Application spec template
- `../skill-spec-template.md` — Skill spec template

**AI prompts** are module-level string constants (`IMPROVE_SYSTEM_PROMPT`, `ASSISTANT_SYSTEM_PROMPT`). Edit them there — don't inline prompts in widget code.

**Spec extraction:** The assistant wraps completed specs in `<SPEC>…</SPEC>` tags. The dialog detects these on `finished` signal and shows a "Load into Editor" banner.

## Key Constants (top of `main.py`)

| Constant | Default | Purpose |
|---|---|---|
| `DEFAULT_MODEL` | `"gemma4:e2b"` | Ollama model used when none is selected |
| `WHISPER_MODEL_SIZE` | `"tiny"` | faster-whisper model (`tiny`/`base`/`small`/`medium`/`large`) |
| `WHISPER_LANGUAGE` | `"en"` | Set to `None` for auto-detect (slower) |
| `OLLAMA_URL` | `http://localhost:11434/api/chat` | Ollama endpoint |

## Conventions

- **All workers are `QThread` subclasses** — never run blocking I/O on the main thread. Connect to signals (`token`, `finished`, `errored`) and always call `worker.cancel()` or `worker.stop()` in dialog close handlers to avoid dangling threads.
- **`sounddevice` and `faster-whisper` are imported inside `run()`** — missing packages surface as user-facing error dialogs, not import errors at startup.
- **Markdown save uses `toMarkdown()`** on the `QTextEdit` — the round-trip is lossy for complex formatting; don't introduce PyQt6 HTML into saved files.
- **Unsaved-changes tracking** is done via `document().isModified()` — always call `document().setModified(False)` after a successful save.
- **Spec output files** use the `.spec.md` suffix by convention (e.g. `myproject.spec.md`).
