# Project Specification: SpecBuilder

> **Template version:** 1.0  
> **Author:** Gary Mason  
> **Created:** 2026-06-09  
> **Status:** `Complete`

---

## 1. Overview

**Purpose:**  
SpecBuilder is a desktop GUI application for macOS that provides a WYSIWYG Markdown editor pre-loaded with spec templates, paired with an AI assistant powered by a local Ollama LLM. It allows developers to interactively build precise, machine-readable project specification documents through conversation — with no data leaving the machine. The completed spec can be saved as a `.md` file and used directly by AI coding agents (e.g. GitHub Copilot) to implement a project.

**Scope:**  
Includes: a PyQt6 WYSIWYG editor, two spec templates (Application and Skill), a multi-turn conversational AI assistant (Ollama), voice input via local Whisper transcription, an AI "Improve" feature that rewrites and tightens a draft spec, diff-based change highlighting, and file load/save operations.  
Excludes: cloud LLM APIs, multi-user or server-side features, non-macOS platform support, version history, and any form of telemetry.

---

## 2. Goals & Success Criteria

| # | Goal | Success Criteria |
|---|------|-----------------|
| 1 | Enable fast creation of complete spec documents | User can go from blank template to saved `.spec.md` in one session |
| 2 | AI assistant guides spec creation through conversation | Assistant asks targeted questions and emits a filled-in spec wrapped in `<SPEC>…</SPEC>` tags after 4–7 turns |
| 3 | Voice input allows hands-free dictation | Clicking 🎤 Voice records mic audio; on stop, text is transcribed locally and inserted into the input box |
| 4 | AI Improve rewrites a draft spec to meet quality standards | Clicking ✨ Improve streams an improved markdown doc; user can diff-review and apply or discard |
| 5 | All AI processing is fully local | No network calls except to `localhost:11434` (Ollama); no data sent to external services |

---

## 3. Environment & Platform

| Attribute | Value |
|-----------|-------|
| **Platform** | macOS 13+ |
| **Language** | Python 3.11+ |
| **Package manager** | `pip` |
| **Virtual environment** | `venv` (optional but recommended) |
| **Python path / interpreter** | `python3` (system or venv) |
| **Version control** | git |
| **Local LLM runtime** | [Ollama](https://ollama.com) — must be running (`ollama serve`) |
| **Default LLM model** | `gemma4:e2b` (any Ollama-compatible chat model works) |

### Key Dependencies

```
PyQt6>=6.4.0
sounddevice>=0.4.6
numpy>=1.24.0
faster-whisper>=1.0.0
```

> `faster-whisper` uses CTranslate2 (no PyTorch required). On first voice use it downloads the Whisper `base` model (~150 MB) to `~/.cache/huggingface/`.

---

## 4. Functional Requirements

- **FR-1:** The system shall display a WYSIWYG rich-text editor pre-loaded with the active spec template on launch.
- **FR-2:** The system shall support two template types — Application and Skill — switchable via toggle buttons; switching prompts the user to discard unsaved changes.
- **FR-3:** The system shall provide a formatting toolbar with actions: H1, H2, H3, Bold, Italic, Inline Code, Bullet List, Numbered List, Horizontal Rule, and Checkbox item.
- **FR-4:** The system shall support keyboard shortcuts: `Ctrl+S` (save), `Ctrl+B` (bold), `Ctrl+I` (italic), `Ctrl+1/2/3` (headings).
- **FR-5:** The system shall allow the user to set an output file path via a text field or Browse dialog and save the document as clean Markdown.
- **FR-6:** The system shall detect unsaved changes and prompt the user before closing, loading a new file, or switching template.
- **FR-7:** The system shall open the AI Assistant dialog when the user clicks **💬 Assist**, passing the active template and selected Ollama model.
- **FR-8:** The AI Assistant shall initiate a multi-turn conversation with the LLM, streaming responses token-by-token into a chat display.
- **FR-9:** The AI Assistant shall detect a completed spec wrapped in `<SPEC>…</SPEC>` tags in the LLM response, extract it, and show a banner with a **Load into Editor** button.
- **FR-10:** The AI Assistant shall provide a **Transfer to Editor** button that loads the best available spec content (tagged spec or last assistant response) into the main editor without closing the dialog.
- **FR-11:** The system shall populate a model selector combo box with all models available from the local Ollama instance (`GET /api/tags`); if Ollama is unreachable the combo defaults to `gemma4:e2b`.
- **FR-12:** The system shall send the current editor content to the LLM for improvement when the user clicks **✨ Improve**, streaming the result in a terminal-style modal dialog.
- **FR-13:** On completion of an Improve run, the system shall highlight added text in green and removed text in red using a diff of the original and improved documents, and display a **🧹 Clear highlights** button.
- **FR-14:** The system shall disable all AI feature buttons and show a warning dialog if Ollama is not reachable at startup.
- **FR-15:** The AI Assistant shall provide a **🎤 Voice** button that, when clicked, starts recording audio from the default microphone.
- **FR-16:** While recording, the button label shall change to **🔴 Stop**; clicking it shall stop recording and begin local Whisper transcription.
- **FR-17:** On successful transcription, the system shall insert the transcribed text into the Assistant's message input box and display a confirmation line in the chat log.
- **FR-18:** The Whisper model shall be loaded once and cached in-process for the duration of the application session.

---

## 5. Acceptance Criteria

### FR-1 — Editor loads template on launch
- [ ] Given the app is launched, when the main window appears, then the editor contains the Application spec template text.
- [ ] Given the editor has content, when the user clicks **📄 New from Template**, then the editor is reset to the current template text and the title bar shows no unsaved-changes indicator.

### FR-2 — Template switching
- [ ] Given the editor has unsaved changes, when the user clicks the **Skill** toggle, then a confirmation dialog appears before the template is switched.
- [ ] Given no unsaved changes, when the user clicks the **Skill** toggle, then the editor immediately loads the Skill template.

### FR-3 & FR-4 — Formatting toolbar and shortcuts
- [ ] Given text is selected in the editor, when the user clicks **𝐁**, then the selected text becomes bold (font weight 700).
- [ ] Given the cursor is on any line, when the user clicks **H1**, then the heading level is set to 1 and the font size is 22pt.
- [ ] Given the editor is focused, when the user presses `Ctrl+S`, then the file is saved to the output path.

### FR-5 — Save
- [ ] Given the output path field is empty, when the user clicks **💾 Save**, then a warning dialog appears asking for a path.
- [ ] Given a valid output path is set, when the user clicks **💾 Save**, then a `.md` file is written at that path containing clean Markdown (no PyQt6 HTML artefacts).

### FR-6 — Unsaved-changes guard
- [ ] Given the editor has been modified, when the user clicks the window close button, then a dialog asks "Discard unsaved changes?"; choosing Cancel leaves the window open.

### FR-7 & FR-8 — AI Assistant conversation
- [ ] Given Ollama is running, when the user clicks **💬 Assist**, then the AssistantDialog opens and the LLM streams a greeting within 10 seconds.
- [ ] Given the dialog is open, when the user types a message and presses Enter, then the message appears as a "You ▸" bubble and the LLM streams a response.

### FR-9 — Spec detection
- [ ] Given the LLM response contains `<SPEC>…</SPEC>` tags, when streaming completes, then the green spec-ready banner appears and the **Load into Editor** button is enabled.

### FR-10 — Transfer to Editor
- [ ] Given a spec has been proposed, when the user clicks **📋 Transfer to Editor**, then the main editor is populated with the spec markdown and the dialog remains open.

### FR-12 & FR-13 — AI Improve with diff highlighting
- [ ] Given the editor has content, when the user clicks **✨ Improve**, then a modal streams the improved spec; clicking **✅ Apply to Editor** replaces the editor content.
- [ ] Given the improved content has been applied, then added lines are highlighted green and removed lines are highlighted red; clicking **🧹 Clear highlights** removes all highlights.

### FR-14 — Ollama offline graceful degradation
- [ ] Given Ollama is not running at launch, when the app starts, then the **Assist**, **Improve** buttons and model selector are hidden, and an informational dialog is shown.

### FR-15 – FR-18 — Voice input
- [ ] Given the AI Assistant dialog is open, when the user clicks **🎤 Voice**, then the button changes to **🔴 Stop** and the status label shows "🎙 Recording…".
- [ ] Given recording is active, when the user clicks **🔴 Stop**, then the button shows "⏳ Transcribing…" and is disabled while the Whisper worker runs.
- [ ] Given transcription completes, when the result is non-empty, then the text is appended to the message input box and a confirmation meta-line appears in the chat log.
- [ ] Given the Whisper model has been loaded once in the session, when a second voice input is triggered, then transcription begins without reloading the model from disk.
- [ ] Given `sounddevice` or `faster-whisper` is not installed, when the user clicks 🎤 Voice, then an error dialog displays the missing package and install command.

---

## 6. Non-Functional Requirements

| Attribute | Requirement |
|-----------|-------------|
| **Performance** | First LLM token must appear within 10 s on a machine where Ollama is already running with the model loaded. Voice transcription of ≤60 s audio must complete within 15 s on Apple Silicon using `base` model. |
| **Reliability** | Network errors to Ollama surface as readable error messages in the dialog; the app must not crash or freeze. All worker threads are cancelled cleanly on dialog close. |
| **Portability** | Runs on macOS 13+ with Python 3.11+. No Windows or Linux support required. |
| **Usability** | All AI features degrade gracefully when dependencies are absent. Every button has a tooltip. Status bar and dialog header always reflect current state. |
| **Privacy** | No audio data or document content is sent to any remote service. All LLM calls target `localhost:11434` only. |
| **Maintainability** | Single-file application (`main.py`); all AI prompts defined as module-level string constants; `WHISPER_MODEL_SIZE` and `DEFAULT_MODEL` are easily changeable constants. |

---

## 7. Project Structure

```
default-spec/
├── specbuilder/
│   ├── main.py                  ← entire application (single file)
│   ├── requirements.txt
│   └── README.md
├── project-spec-template.md     ← Application spec template
├── skill-spec-template.md       ← Skill spec template
└── specbuilder.spec.md          ← this file
```

---

## 8. Testing

| Attribute | Value |
|-----------|-------|
| **Framework** | `pytest` |
| **Test location** | `tests/` |
| **Run command** | `python3 -m pytest tests/ -v` |
| **Coverage target** | Not enforced — GUI logic; manual acceptance testing preferred |

### Test cases to cover

- [ ] Happy path: app launches, loads template, user types content, saves to file — file contains valid Markdown.
- [ ] Happy path: Assistant dialog opens, user sends a message, assistant responds with `<SPEC>` block — banner appears and Transfer works.
- [ ] Happy path: Improve dialog streams a result — Apply replaces editor content and diff highlights are visible.
- [ ] Happy path: Voice button records, stops, transcribes — text appears in input box.
- [ ] Edge case: Ollama unreachable at launch — AI buttons hidden, warning shown, editor still functional.
- [ ] Edge case: `faster-whisper` not installed — clicking Voice shows install instructions, does not crash.
- [ ] Edge case: saving with no output path set — warning dialog shown, file not written.
- [ ] Edge case: switching template with unsaved changes — confirmation dialog shown.

---

## 9. Risks & Constraints

| Risk / Constraint | Impact | Mitigation |
|-------------------|--------|------------|
| Ollama must be running and model must be pulled before use | High | App checks at launch and disables AI features if unreachable; README documents `ollama pull gemma4:e2b` |
| First voice use requires internet to download Whisper model (~150 MB) | Medium | Document in README; subsequent runs are fully offline |
| PyQt6 WYSIWYG ↔ Markdown round-trip is lossy for complex formatting | Medium | `toMarkdown()` is used for save; users should verify output; improvement prompt strips code fences |
| Large Ollama models (>7B) may be slow on CPU-only machines | Medium | Default model is `gemma4:e2b` (small/fast); model selector lets users choose |
| macOS microphone permission required for voice input | Low | macOS will prompt on first use; failure surfaces as a `sounddevice` error in the dialog |

---

## 10. Open Questions

> All questions resolved.

---

## 11. Out of Scope

- Windows or Linux support
- Cloud LLM APIs (OpenAI, Anthropic, etc.)
- Real-time collaborative editing
- Version history or document diffing beyond single Improve runs
- Export to formats other than Markdown (PDF, HTML, DOCX)
- Plugin or extension system
- Built-in Ollama model management (pull, delete)
- Automated test suite for the GUI layer

---

*Spec template by Gary Mason — SpecBuilder v1.0*
