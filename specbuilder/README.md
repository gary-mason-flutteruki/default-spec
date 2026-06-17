# SpecBuilder

A lightweight WYSIWYG Markdown spec-template editor for macOS.

## Requirements

- Python 3.11+
- PyQt6
- sounddevice + numpy (voice input)
- faster-whisper (local speech-to-text — no internet required)

```bash
pip3 install -r requirements.txt
```

## Usage

```bash
python3 specbuilder/main.py
```

## Features

| Feature | Detail |
|---|---|
| **New from Template** | Loads `project-spec-template.md` into the editor |
| **Load** | Opens any `.md` file via file picker |
| **Save / Save As** | Writes the WYSIWYG content back to clean Markdown |
| **Output path field** | Type or browse to set destination file |
| **Formatting toolbar** | H1/H2/H3, Bold, Italic, Code, Bullet list, Numbered list, HR, Checkbox |
| **Keyboard shortcuts** | Ctrl+S save, Ctrl+B bold, Ctrl+I italic, Ctrl+1/2/3 headings |
| **Unsaved-changes guard** | Prompts before discarding or closing with unsaved edits |
| **AI Assist** | Conversational spec builder powered by local Ollama model |
| **🎤 Voice input** | Click **Voice** in the Assistant dialog to dictate — uses local Whisper (faster-whisper `base` model, fully offline). Click **Stop** to transcribe; text is inserted into the message box for review before sending. |
| **AI Improve** | Sends the current spec to Ollama for automated improvement |

## Voice input notes

- First use downloads the Whisper `base` model (~150 MB) to `~/.cache/huggingface/`.
- The model is cached in-process after the first load — subsequent recordings are faster.
- To use a higher-quality model, change `WHISPER_MODEL_SIZE` in `main.py` (e.g. `"small"`, `"medium"`).
- No audio data leaves your machine.
