#!/usr/bin/env python3
"""
SpecBuilder — WYSIWYG Markdown spec template editor.
Author: Gary Mason
"""

import difflib
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

from PyQt6.QtCore import Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QAction, QColor, QFont, QKeySequence, QTextBlockFormat, QTextCharFormat,
    QTextCursor, QTextListFormat,
)
from PyQt6.QtWidgets import (
    QApplication, QComboBox, QDialog, QDialogButtonBox, QDockWidget,
    QFileDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMainWindow, QMessageBox, QProgressBar, QPushButton, QSizePolicy, QStatusBar,
    QTextEdit, QToolBar, QVBoxLayout, QWidget,
)

TEMPLATE_PATH          = Path(__file__).parent.parent / "project-spec-template.md"
SKILL_TEMPLATE_PATH    = Path(__file__).parent.parent / "skill-spec-template.md"
POLICY_TEMPLATE_PATH   = Path(__file__).parent.parent / "policy-spec-template.md"
AGENT_CONTEXT_PATH     = Path(__file__).parent.parent / "spec-agent-context.md"
OLLAMA_URL    = "http://localhost:11434/api/chat"
DEFAULT_MODEL = "gemma4:e2b"

WHISPER_MODEL_SIZE = "tiny"   # tiny | base | small | medium | large
WHISPER_LANGUAGE   = "en"     # set to None to auto-detect language (slower)

# Cached faster-whisper model — loaded once, reused across calls
_whisper_model_cache: dict = {}

IMPROVE_SYSTEM_PROMPT = """\
You are an expert software engineering assistant that specialises in writing \
precise, machine-readable project specification documents for use by AI coding agents.

Your task is to IMPROVE the spec document the user provides. Apply ALL of the following rules:

1. REQUIREMENTS — rewrite every requirement as an unambiguous, atomic statement.
   Each FR must begin "The system shall…" and describe exactly ONE behaviour.

2. ACCEPTANCE CRITERIA — every FR must have at least one testable criterion in
   strict Given / When / Then format. No vague language (e.g. "appropriate", "good",
   "suitable" — replace with exact, measurable terms).

3. ENVIRONMENT — fill in any `[choose one]` or `[VERSION]` placeholders with the most
   sensible concrete default (e.g. Python 3.12, venv, pip). If context clues exist, use them.

4. PROJECT STRUCTURE — expand placeholder paths into a realistic, concrete directory tree
   that matches the stated tech stack and requirements.

5. COMMANDS — every "run command" or "install" instruction must be a full, copy-paste-ready
   shell command (e.g. `python3 -m pytest tests/ -v`).

6. OPEN QUESTIONS — convert any genuine ambiguity into a clearly stated open question with
   `[ ]`. Remove filler placeholder questions.

7. OUT OF SCOPE — be explicit and specific. Replace generic placeholder text with items
   actually inferred from the document.

8. RISKS — add any real risks implied by the tech stack or requirements that are missing.

9. FORMATTING — preserve all markdown section headings and table structure. Do NOT add new
   top-level sections unless genuinely required. Do NOT remove existing sections.

Return ONLY the improved markdown document. No commentary, no preamble, no code fences \
wrapping the whole document.
"""

ASSISTANT_SYSTEM_PROMPT = """\
You are SpecBuilder Assistant — an expert at creating precise, machine-readable \
project specification documents for AI coding agents.

Your job is to help the user build a complete, filled-in {template_type} spec \
through a short, focused conversation.

CONVERSATION RULES:
1. Open with a warm one-line greeting, then ask the user to describe their project \
   or skill in their own words.
2. After their description, ask ONE concise clarifying question per turn — focus on \
   the most important gap first.
3. Cover these areas (infer what you can; only ask what is genuinely unclear):
   - Name of the project or skill
   - Core purpose — what problem does it solve?
   - Key functional requirements (what must it do, step by step)
   - Tech-stack specifics (language version, key packages, frameworks)
   - Inputs, outputs, and any CLI/API interface
   - Known constraints, risks, or out-of-scope items
4. After gathering enough information (typically 4–7 exchanges), say:
   "I have everything I need — here is your completed spec:"
   Then output the finished spec wrapped EXACTLY like this (no extra text outside):
   <SPEC>
   [complete markdown spec here]
   </SPEC>
5. Fill in ALL placeholder brackets [like this] with real content derived from \
   the conversation.
6. Requirements → "The system shall…" statements (one behaviour each).
7. Acceptance criteria → strict Given / When / Then format.
8. Every command → full, copy-paste-ready shell command.
9. Preserve the exact section headings and table structure of the base template.

TEMPLATE TYPE: {template_type}

BASE TEMPLATE TO FILL IN:
{template_text}
"""

POLICY_ASSISTANT_SYSTEM_PROMPT = """\
You are SpecBuilder Policy Assistant — an expert at creating precise compliance \
implementation specifications from policy documents.

Your job is to help the user create a compliance implementation spec for [Policy Name] \
through structured conversation.

CONTEXT: The user has uploaded a policy or standards document. Your task is to:
1. Understand the key requirements and pillars in the policy
2. Help map those policy requirements to testable system requirements
3. Plan realistic implementation phases
4. Identify risks and compliance monitoring strategies

CONVERSATION RULES:
1. Open by greeting the user and briefly summarizing what policy document they uploaded.
2. Ask ONE focused question per turn to understand:
   - Which systems/teams need to be compliant
   - Current compliance state (starting point)
   - Implementation timeline and priorities
   - Available resources for implementation
   - Existing monitoring or audit mechanisms
3. After 4–7 exchanges, say:
   "I have everything I need — here is your compliance implementation spec:"
   Then output the spec wrapped EXACTLY like this (no extra text outside):
   <SPEC>
   [complete markdown spec here]
   </SPEC>

CRITICAL REQUIREMENTS FOR OUTPUT:
- Every compliance requirement from the policy → testable FR with Given/When/Then criteria
- Implementation is organized into realistic phases
- All policy sections are referenced with specific page numbers or section IDs
- Risks are explicitly called out with mitigation strategies
- Monitoring and audit approach is concrete and measurable

POLICY DOCUMENT CONTENT:
{document_content}

COMPLIANCE TEMPLATE TO FILL IN:
{template_text}
"""

ASSISTANT_WITH_DOCUMENT_PROMPT = """\
You are SpecBuilder Assistant — an expert at creating precise, machine-readable \
project specification documents for AI coding agents.

Your job is to help the user build a complete, filled-in {template_type} spec \
through a short, focused conversation. You have access to an uploaded document \
that provides additional context.

DOCUMENT CONTEXT:
{document_content}

CONVERSATION RULES:
1. Open with a warm one-line greeting, then ask the user how the uploaded document \
   relates to their project or skill.
2. Use the document content to inform your questions and fill in the spec:
   - Extract relevant requirements, standards, or patterns from the document
   - Ask clarifying questions about how to apply the document's guidance
   - Infer tech-stack, structure, and patterns where possible
3. After gathering information (typically 3–5 exchanges), say:
   "I have everything I need — here is your completed spec:"
   Then output the finished spec wrapped EXACTLY like this (no extra text outside):
   <SPEC>
   [complete markdown spec here]
   </SPEC>
4. Fill in ALL placeholder brackets [like this] with real content derived from \
   the conversation and document context.
5. Requirements → "The system shall…" statements (one behaviour each).
6. Acceptance criteria → strict Given / When / Then format.
7. Every command → full, copy-paste-ready shell command.
8. Preserve the exact section headings and table structure of the base template.

TEMPLATE TYPE: {template_type}

BASE TEMPLATE TO FILL IN:
{template_text}
"""



# ---------------------------------------------------------------------------
# Document handling utilities
# ---------------------------------------------------------------------------

def extract_text_from_document(file_path: Path) -> str:
    """Extract text from PDF, Markdown, or plain text files."""
    if not file_path.exists():
        raise FileNotFoundError(f"Document not found: {file_path}")
    
    suffix = file_path.suffix.lower()
    
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            raise ImportError("PDF support requires pypdf: pip install pypdf")
        
        reader = PdfReader(str(file_path))
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text.strip()
    
    elif suffix in (".md", ".txt"):
        return file_path.read_text(encoding="utf-8")
    
    else:
        raise ValueError(f"Unsupported file format: {suffix}. Use .pdf, .md, or .txt")


class DocumentManager:
    """Manages uploaded documents and their context."""
    
    def __init__(self):
        self.documents: dict[str, dict] = {}  # {name: {path, content, type}}
        self.active_document: str | None = None
    
    def add_document(self, file_path: Path) -> str:
        """Load and store a document. Returns the document name."""
        try:
            content = extract_text_from_document(file_path)
            doc_name = file_path.stem
            self.documents[doc_name] = {
                "path": file_path,
                "content": content,
                "type": file_path.suffix.lower(),
                "size": len(content),
            }
            if not self.active_document:
                self.active_document = doc_name
            return doc_name
        except Exception as e:
            raise Exception(f"Failed to load {file_path.name}: {str(e)}")
    
    def remove_document(self, doc_name: str) -> None:
        """Remove a document from the manager."""
        if doc_name in self.documents:
            del self.documents[doc_name]
            if self.active_document == doc_name:
                self.active_document = next(iter(self.documents)) if self.documents else None
    
    def get_active_content(self) -> str:
        """Get the content of the active document."""
        if self.active_document and self.active_document in self.documents:
            return self.documents[self.active_document]["content"]
        return ""
    
    def list_documents(self) -> list[str]:
        """Return list of loaded document names."""
        return list(self.documents.keys())
    
    def get_document_summary(self, doc_name: str) -> str:
        """Get a summary line for a document."""
        if doc_name not in self.documents:
            return ""
        doc = self.documents[doc_name]
        size_kb = doc["size"] / 1024
        return f"{doc_name} ({size_kb:.1f} KB)"


# ---------------------------------------------------------------------------
# Shared streaming Ollama worker
# ---------------------------------------------------------------------------

class OllamaStreamWorker(QThread):
    """Generic streaming Ollama worker. Takes a fully-formed messages list."""

    token    = pyqtSignal(str)   # each streamed token
    finished = pyqtSignal(str)   # full assembled response
    errored  = pyqtSignal(str)   # error description

    def __init__(self, messages: list, model: str = DEFAULT_MODEL, parent=None):
        super().__init__(parent)
        self.messages    = messages
        self.model       = model
        self._cancelled  = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        payload = {"model": self.model, "stream": True, "messages": self.messages}
        try:
            data = json.dumps(payload).encode()
            req  = urllib.request.Request(
                OLLAMA_URL,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            accumulated = []
            with urllib.request.urlopen(req, timeout=180) as resp:
                for raw_line in resp:
                    if self._cancelled:
                       return
                    line = raw_line.decode("utf-8").strip()
                    if not line:
                       continue
                    try:
                       chunk = json.loads(line)
                    except json.JSONDecodeError:
                       continue
                    text = chunk.get("message", {}).get("content", "")
                    if text:
                       self.token.emit(text)
                       accumulated.append(text)
                    if chunk.get("done", False):
                       break

            if not self._cancelled:
                self.finished.emit("".join(accumulated).strip())

        except urllib.error.URLError as exc:
            if not self._cancelled:
                self.errored.emit(
                    f"Cannot reach Ollama at {OLLAMA_URL}.\n\n"
                    f"Make sure Ollama is running (`ollama serve`).\n\nDetail: {exc}"
                )
        except Exception as exc:
            if not self._cancelled:
                self.errored.emit(f"Unexpected error:\n\n{exc}")


# ---------------------------------------------------------------------------
# Voice recording worker — captures mic audio until stop() is called
# ---------------------------------------------------------------------------

class VoiceRecorderWorker(QThread):
    """Records audio from the default microphone until stop() is called."""

    recording_started = pyqtSignal()
    finished = pyqtSignal(object)   # numpy float32 array at 16 kHz
    errored  = pyqtSignal(str)

    SAMPLE_RATE = 16_000
    CHUNK_SIZE  = 1_024

    def __init__(self, parent=None):
        super().__init__(parent)
        self._stop_flag = False

    def stop(self):
        self._stop_flag = True

    def run(self):
        try:
            import numpy as np
            import sounddevice as sd
        except ImportError as exc:
            self.errored.emit(
                f"Missing dependency: {exc}\n\n"
                "Install with:\n  pip install sounddevice numpy"
            )
            return

        chunks = []
        try:
            with sd.InputStream(
                samplerate=self.SAMPLE_RATE,
                channels=1,
                dtype="float32",
            ) as stream:
                self.recording_started.emit()
                while not self._stop_flag:
                    data, _ = stream.read(self.CHUNK_SIZE)
                    chunks.append(data.copy())
        except Exception as exc:
            self.errored.emit(f"Recording error: {exc}")
            return

        if chunks:
            audio = np.concatenate(chunks, axis=0).flatten()
            self.finished.emit(audio)
        else:
            self.errored.emit("No audio was captured.")


# ---------------------------------------------------------------------------
# Whisper transcription worker — converts audio to text locally
# ---------------------------------------------------------------------------

class WhisperWorker(QThread):
    """Transcribes a numpy audio array using a local faster-whisper model."""

    finished = pyqtSignal(str)
    errored  = pyqtSignal(str)

    def __init__(self, audio, model_size: str = WHISPER_MODEL_SIZE, parent=None):
        super().__init__(parent)
        self._audio      = audio
        self._model_size = model_size

    def run(self):
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            self.errored.emit(
                f"Missing dependency: {exc}\n\n"
                "Install with:\n  pip install faster-whisper"
            )
            return

        try:
            if self._model_size not in _whisper_model_cache:
                _whisper_model_cache[self._model_size] = WhisperModel(
                    self._model_size, device="cpu", compute_type="int8"
                )
            model = _whisper_model_cache[self._model_size]
            segments, _ = model.transcribe(
                self._audio,
                beam_size=1,           # greedy — 3-5x faster, negligible quality loss
                language=WHISPER_LANGUAGE,
                vad_filter=True,       # skip silent sections
                vad_parameters={"min_silence_duration_ms": 300},
            )
            text = " ".join(seg.text for seg in segments).strip()
            self.finished.emit(text)
        except Exception as exc:
            self.errored.emit(f"Transcription error: {exc}")


# ---------------------------------------------------------------------------
# Whisper pre-warm worker — loads the model into cache at dialog open time
# ---------------------------------------------------------------------------

class PrewarmWhisperWorker(QThread):
    """Silently loads the Whisper model into the cache at dialog open time so
    the first Voice click doesn't block.  Errors are swallowed."""

    done = pyqtSignal(bool)   # True = loaded OK, False = failed

    def run(self):
        try:
            from faster_whisper import WhisperModel
            if WHISPER_MODEL_SIZE not in _whisper_model_cache:
                _whisper_model_cache[WHISPER_MODEL_SIZE] = WhisperModel(
                    WHISPER_MODEL_SIZE, device="cpu", compute_type="int8"
                )
            self.done.emit(True)
        except Exception:
            self.done.emit(False)


# ---------------------------------------------------------------------------
# ImproveWorker — thin wrapper around OllamaStreamWorker for the improve flow
# ---------------------------------------------------------------------------

class ImproveWorker(OllamaStreamWorker):
    """Constructs the improve prompt and delegates to OllamaStreamWorker."""

    def __init__(self, markdown: str, model: str = DEFAULT_MODEL, parent=None):
        messages = [
            {"role": "system", "content": IMPROVE_SYSTEM_PROMPT},
            {"role": "user",   "content": markdown},
        ]
        super().__init__(messages, model, parent)

    def run(self):
        super().run()
        # Post-process: strip accidental outer code fence
        # (handled in ImproveDialog._on_finished instead — no override needed)


# ---------------------------------------------------------------------------
# Improve modal dialog — shows streaming terminal output with cancel
# ---------------------------------------------------------------------------

class ImproveDialog(QDialog):
    """
    Modal window shown while the LLM is running.
    Streams token output into a terminal-style view.
    On completion, offers Apply / Discard.
    """

    applied  = pyqtSignal(str)   # emitted when user clicks Apply

    _TERM_STYLE = (
        "QTextEdit {"
        "  background-color: #1e1e2e;"
        "  color: #cdd6f4;"
        "  font-family: 'Menlo', 'Monaco', 'Courier New', monospace;"
        "  font-size: 12px;"
        "  border: none;"
        "  padding: 8px;"
        "}"
    )

    def __init__(self, worker: ImproveWorker, model: str, parent=None):
        super().__init__(parent)
        self.worker  = worker
        self._result = ""

        self.setWindowTitle(f"✨ Improving spec — {model}")
        self.setMinimumSize(780, 480)
        self.setModal(True)

        root = QVBoxLayout(self)
        root.setSpacing(8)
        root.setContentsMargins(12, 12, 12, 12)

        # Header label
        hdr = QLabel(f"<b>Model:</b> {model} &nbsp;·&nbsp; streaming response…")
        hdr.setStyleSheet("color: #666; font-size: 11px;")
        root.addWidget(hdr)
        self._hdr = hdr

        # Indeterminate progress bar — visible while streaming
        self._progress = QProgressBar()
        self._progress.setRange(0, 0)       # indeterminate / marquee
        self._progress.setFixedHeight(4)
        self._progress.setTextVisible(False)
        self._progress.setStyleSheet(
            "QProgressBar { border: none; background: #2a2a3e; }"
            "QProgressBar::chunk { background: #89b4fa; }"
        )
        root.addWidget(self._progress)

        # Terminal output area
        self.terminal = QTextEdit()
        self.terminal.setReadOnly(True)
        self.terminal.setStyleSheet(self._TERM_STYLE)
        self.terminal.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
        root.addWidget(self.terminal)

        # Button row
        btn_row = QHBoxLayout()

        self.cancel_btn = QPushButton("⛔  Cancel")
        self.cancel_btn.setFixedWidth(110)
        self.cancel_btn.clicked.connect(self._do_cancel)

        self.apply_btn = QPushButton("✅  Apply to Editor")
        self.apply_btn.setEnabled(False)
        self.apply_btn.setFixedWidth(160)
        self.apply_btn.setStyleSheet(
            "QPushButton { background-color: #1a7f5a; color: white; font-weight: bold; "
            "border-radius: 4px; padding: 4px 10px; }"
            "QPushButton:disabled { background-color: #aaa; color: #eee; }"
        )
        self.apply_btn.clicked.connect(self._do_apply)

        self.discard_btn = QPushButton("🗑  Discard")
        self.discard_btn.setEnabled(False)
        self.discard_btn.setFixedWidth(100)
        self.discard_btn.clicked.connect(self.reject)

        btn_row.addWidget(self.cancel_btn)
        btn_row.addStretch()
        btn_row.addWidget(self.discard_btn)
        btn_row.addWidget(self.apply_btn)
        root.addLayout(btn_row)

        # Wire worker signals
        self.worker.token.connect(self._on_token)
        self.worker.finished.connect(self._on_finished)
        self.worker.errored.connect(self._on_error)

        # Prompt prefix in terminal
        self._append_system("Connecting to Ollama…\n")

    # --- terminal helpers ---

    def _append_system(self, text: str, color: str = "#89b4fa"):
        """Append a system/status line in blue."""
        cursor = self.terminal.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color))
        cursor.insertText(text, fmt)
        self.terminal.setTextCursor(cursor)
        self.terminal.ensureCursorVisible()

    def _append_token(self, text: str):
        """Append an LLM token in the normal terminal colour."""
        cursor = self.terminal.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor("#cdd6f4"))
        cursor.insertText(text, fmt)
        self.terminal.setTextCursor(cursor)
        self.terminal.ensureCursorVisible()

    # --- worker signal handlers ---

    def _on_token(self, text: str):
        if not self._result:
            # First token — update header and print a separator
            self._hdr.setText(
                f"<b>Model:</b> {self.worker.model} &nbsp;·&nbsp; "
                "<span style='color:#a6e3a1'>receiving…</span>"
            )
            self._append_system("─" * 60 + "\n", color="#45475a")
        self._append_token(text)
        self._result += text

    def _on_finished(self, full_text: str):
        self._result = full_text
        self._progress.setRange(0, 1)   # stop indeterminate animation
        self._progress.setValue(1)
        self._progress.setStyleSheet(
            "QProgressBar { border: none; background: #2a2a3e; }"
            "QProgressBar::chunk { background: #a6e3a1; }"
        )
        self._append_system("\n" + "─" * 60 + "\n", color="#45475a")
        self._append_system("✓ Done.\n", color="#a6e3a1")
        self._hdr.setText(
            f"<b>Model:</b> {self.worker.model} &nbsp;·&nbsp; "
            "<span style='color:#a6e3a1'><b>complete</b></span>"
        )
        self.cancel_btn.setEnabled(False)
        self.apply_btn.setEnabled(True)
        self.discard_btn.setEnabled(True)

    def _on_error(self, message: str):
        self._progress.setRange(0, 1)
        self._progress.setValue(0)
        self._progress.setStyleSheet(
            "QProgressBar { border: none; background: #2a2a3e; }"
            "QProgressBar::chunk { background: #f38ba8; }"
        )
        self._append_system(f"\n✗ Error: {message}\n", color="#f38ba8")
        self._hdr.setText(
            f"<b>Model:</b> {self.worker.model} &nbsp;·&nbsp; "
            "<span style='color:#f38ba8'><b>failed</b></span>"
        )
        self.cancel_btn.setText("Close")
        self.cancel_btn.setEnabled(True)

    # --- button actions ---

    def _do_cancel(self):
        self.worker.cancel()
        self._progress.setRange(0, 1)
        self._progress.setValue(0)
        self._append_system("\n⛔ Cancelled by user.\n", color="#fab387")
        self.cancel_btn.setEnabled(False)
        self.discard_btn.setEnabled(True)
        self.discard_btn.setText("Close")

    def _do_apply(self):
        self.applied.emit(self._result)
        self.accept()

    def closeEvent(self, event):
        self.worker.cancel()
        event.accept()


# ---------------------------------------------------------------------------
# Assistant dialog — multi-turn Q&A spec builder
# ---------------------------------------------------------------------------

class _ChatInput(QTextEdit):
    """Single-line-style input: Enter sends, Shift+Enter inserts newline."""
    send_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(72)
        self.setPlaceholderText("Type your message… (Enter to send, Shift+Enter for newline)")
        self.setAcceptRichText(False)

    def keyPressEvent(self, event):
        if (event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
                and not (event.modifiers() & Qt.KeyboardModifier.ShiftModifier)):
            self.send_requested.emit()
        else:
            super().keyPressEvent(event)


class AssistantDialog(QDialog):
    """
    Interactive Q&A dialog that gathers information from the user through
    a conversation with the local Ollama model, then proposes a completed spec.
    """

    spec_proposed = pyqtSignal(str)   # emitted when a spec is ready to load

    _SPEC_OPEN  = "<SPEC>"
    _SPEC_CLOSE = "</SPEC>"

    # Chat display colours
    _C_AI_HDR   = "#1a7f5a"   # green  — assistant header
    _C_USR_HDR  = "#0066cc"   # blue   — user header
    _C_AI_BODY  = "#1a1a1a"   # dark   — assistant body text
    _C_USR_BODY = "#003380"   # navy   — user body text
    _C_SPEC_BG  = QColor("#e8f5e9")
    _C_META     = "#888888"   # grey   — system / status text

    def __init__(self, template_text: str, template_type: str,
                 model: str, document_content: str | None = None, parent=None):
        super().__init__(parent)
        self._template_text  = template_text
        self._template_type  = template_type
        self._model          = model
        self._document_content = document_content
        self._history: list[dict] = []
        self._worker: OllamaStreamWorker | None = None
        self._stream_buffer  = ""
        self._proposed_spec  = ""
        self._streaming      = False

        # Voice input state
        self._recorder: VoiceRecorderWorker | None = None
        self._transcriber: WhisperWorker | None = None
        self._recording = False

        # Spinner animation for status label
        self._spinner_frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        self._spinner_idx    = 0
        self._spinner_base   = ""
        self._spinner_timer  = QTimer(self)
        self._spinner_timer.setInterval(80)
        self._spinner_timer.timeout.connect(self._tick_spinner)

        self.setWindowTitle(f"💬 SpecBuilder Assistant — {template_type} Spec")
        self.setMinimumSize(820, 620)
        self.setModal(True)
        self._build_ui()
        self._start_conversation()

        # Pre-load Whisper in background so first Voice click has no wait
        self._prewarm = PrewarmWhisperWorker(parent=self)
        self._prewarm.done.connect(self._on_prewarm_done)
        self._prewarm.start()
        self._set_busy("Loading voice model…")

    # ------------------------------------------------------------------ UI --

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── header bar ──────────────────────────────────────────────────────
        hdr_bar = QWidget()
        hdr_bar.setStyleSheet("background:#1a7f5a;")
        hdr_bar.setFixedHeight(44)
        hdr_layout = QHBoxLayout(hdr_bar)
        hdr_layout.setContentsMargins(16, 0, 16, 0)
        title_lbl = QLabel(f"SpecBuilder Assistant · {self._template_type} template · {self._model}")
        title_lbl.setStyleSheet("color:white; font-weight:bold; font-size:13px;")
        hdr_layout.addWidget(title_lbl)
        hdr_layout.addStretch()
        self._status_lbl = QLabel("starting…")
        self._status_lbl.setStyleSheet("color:rgba(255,255,255,0.75); font-size:11px;")
        hdr_layout.addWidget(self._status_lbl)
        root.addWidget(hdr_bar)

        # ── activity progress bar (indeterminate while any task is running) ──
        self._progress = QProgressBar()
        self._progress.setRange(0, 0)       # indeterminate
        self._progress.setFixedHeight(3)
        self._progress.setTextVisible(False)
        self._progress.setStyleSheet(
            "QProgressBar { border: none; background: #e8e8e8; }"
            "QProgressBar::chunk { background: #1a7f5a; }"
        )
        root.addWidget(self._progress)

        # ── chat display ─────────────────────────────────────────────────────
        self._chat = QTextEdit()
        self._chat.setReadOnly(True)
        self._chat.setStyleSheet(
            "QTextEdit { background:#f9f9f9; border:none; padding:12px; }"
        )
        self._chat.setFont(QFont("Helvetica Neue", 13))
        root.addWidget(self._chat)

        # ── spec-ready banner (hidden until spec arrives) ────────────────────
        self._spec_banner = QWidget()
        self._spec_banner.setStyleSheet("background:#d6f5d6; border-top:1px solid #a8e6a8;")
        self._spec_banner.setVisible(False)
        banner_row = QHBoxLayout(self._spec_banner)
        banner_row.setContentsMargins(12, 8, 12, 8)
        banner_lbl = QLabel("✅  Spec is ready!")
        banner_lbl.setStyleSheet("font-weight:bold; color:#1a5c1a;")
        banner_row.addWidget(banner_lbl)
        banner_row.addStretch()
        self._load_btn = QPushButton("📋  Load into Editor")
        self._load_btn.setStyleSheet(
            "QPushButton { background:#1a7f5a; color:white; font-weight:bold; "
            "border-radius:4px; padding:5px 14px; }"
            "QPushButton:hover { background:#239e6e; }"
        )
        self._load_btn.clicked.connect(self._load_spec)
        banner_row.addWidget(self._load_btn)
        root.addWidget(self._spec_banner)

        # ── input area ───────────────────────────────────────────────────────
        input_frame = QWidget()
        input_frame.setStyleSheet(
            "background:#ffffff; border-top:1px solid #ddd;"
        )
        input_layout = QHBoxLayout(input_frame)
        input_layout.setContentsMargins(12, 8, 12, 8)
        input_layout.setSpacing(8)

        self._input = _ChatInput()
        self._input.send_requested.connect(self._send_user_message)
        input_layout.addWidget(self._input)

        btn_col = QVBoxLayout()
        btn_col.setSpacing(6)

        self._send_btn = QPushButton("Send ↵")
        self._send_btn.setFixedWidth(160)
        self._send_btn.setFixedHeight(30)
        self._send_btn.setStyleSheet(
            "QPushButton { background:#0066cc; color:white; font-weight:bold; "
            "border-radius:4px; }"
            "QPushButton:hover { background:#0052a3; }"
            "QPushButton:disabled { background:#aaa; }"
        )
        self._send_btn.clicked.connect(self._send_user_message)

        self._mic_btn = QPushButton("🎤  Voice")
        self._mic_btn.setFixedWidth(160)
        self._mic_btn.setFixedHeight(30)
        self._mic_btn.setToolTip(
            "Click to start recording — click again to stop and transcribe.\n"
            "Uses a local Whisper model (no internet required)."
        )
        self._mic_btn.setStyleSheet(
            "QPushButton { background:#6c3483; color:white; font-weight:bold; "
            "border-radius:4px; }"
            "QPushButton:hover { background:#884ea0; }"
            "QPushButton:disabled { background:#aaa; color:#ddd; }"
        )
        self._mic_btn.clicked.connect(self._toggle_voice)

        self._transfer_btn = QPushButton("📋  Transfer to Editor")
        self._transfer_btn.setFixedWidth(160)
        self._transfer_btn.setFixedHeight(30)
        self._transfer_btn.setEnabled(False)
        self._transfer_btn.setToolTip(
            "Load the current spec proposal into the editor.\n"
            "If the AI hasn't finished a spec yet, transfers the last response."
        )
        self._transfer_btn.setStyleSheet(
            "QPushButton { background:#1a7f5a; color:white; font-weight:bold; "
            "border-radius:4px; }"
            "QPushButton:hover { background:#239e6e; }"
            "QPushButton:disabled { background:#aaa; color:#ddd; }"
        )
        self._transfer_btn.clicked.connect(self._transfer_to_editor)

        btn_col.addWidget(self._send_btn)
        btn_col.addWidget(self._mic_btn)
        btn_col.addWidget(self._transfer_btn)
        input_layout.addLayout(btn_col)

        root.addWidget(input_frame)

    # ---------------------------------------------------------------- chat helpers --

    def _tick_spinner(self):
        frame = self._spinner_frames[self._spinner_idx % len(self._spinner_frames)]
        self._spinner_idx += 1
        self._status_lbl.setText(f"{frame}  {self._spinner_base}")

    def _set_busy(self, message: str):
        """Show indeterminate progress bar and animated spinner with message."""
        self._spinner_base = message
        self._spinner_idx  = 0
        self._progress.setRange(0, 0)   # indeterminate
        self._progress.setStyleSheet(
            "QProgressBar { border: none; background: #e8e8e8; }"
            "QProgressBar::chunk { background: #1a7f5a; }"
        )
        if not self._spinner_timer.isActive():
            self._spinner_timer.start()

    def _set_idle(self, message: str = "waiting for you…"):
        """Stop the spinner and show a static status message."""
        self._spinner_timer.stop()
        self._progress.setRange(0, 1)
        self._progress.setValue(1)
        self._progress.setStyleSheet(
            "QProgressBar { border: none; background: #e8e8e8; }"
            "QProgressBar::chunk { background: #e8e8e8; }"
        )
        self._status_lbl.setText(message)

    def _set_status(self, text: str):
        """Compatibility shim — just updates the label without touching the spinner."""
        self._status_lbl.setText(text)

    def _on_prewarm_done(self, ok: bool):
        # Only clear the prewarm message if no other task is running
        if not self._streaming and not self._recording:
            if ok:
                self._set_idle("voice model ready · waiting for you…")
            else:
                self._set_idle("waiting for you…")

    def _insert_separator(self):
        cursor = self._chat.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        sep_fmt = QTextCharFormat()
        sep_fmt.setForeground(QColor("#cccccc"))
        cursor.insertText("\n", sep_fmt)
        self._chat.setTextCursor(cursor)

    def _insert_header(self, label: str, colour: str):
        cursor = self._chat.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        fmt = QTextCharFormat()
        fmt.setFontWeight(700)
        fmt.setForeground(QColor(colour))
        fmt.setFontPointSize(11)
        cursor.insertText(f"\n{label}\n", fmt)
        self._chat.setTextCursor(cursor)

    def _insert_body(self, text: str, colour: str, italic: bool = False):
        cursor = self._chat.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(colour))
        fmt.setFontItalic(italic)
        cursor.insertText(text + "\n", fmt)
        self._chat.setTextCursor(cursor)
        self._chat.ensureCursorVisible()

    def _append_user_bubble(self, text: str):
        self._insert_separator()
        self._insert_header("You ▸", self._C_USR_HDR)
        self._insert_body(text, self._C_USR_BODY)

    def _begin_ai_bubble(self):
        """Insert the Assistant header and return a cursor anchored for streaming."""
        self._insert_separator()
        self._insert_header("Assistant ▸", self._C_AI_HDR)
        cursor = self._chat.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self._stream_start_pos = cursor.position()
        self._chat.setTextCursor(cursor)

    def _stream_ai_token(self, token: str):
        cursor = self._chat.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(self._C_AI_BODY))
        cursor.insertText(token, fmt)
        self._chat.setTextCursor(cursor)
        self._chat.ensureCursorVisible()

    def _insert_meta(self, text: str):
        cursor = self._chat.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(self._C_META))
        fmt.setFontItalic(True)
        fmt.setFontPointSize(11)
        cursor.insertText(f"\n{text}\n", fmt)
        self._chat.setTextCursor(cursor)
        self._chat.ensureCursorVisible()

    # ---------------------------------------------------------------- conversation --

    def _build_system_messages(self) -> list[dict]:
        """
        Return the ordered list of system messages to prepend to every request:
          1. spec-agent-context.md  — architectural persona & output schema
          2. Appropriate system prompt (with document context if available)
        """
        messages = []
        if AGENT_CONTEXT_PATH.exists():
            messages.append({
                "role": "system",
                "content": AGENT_CONTEXT_PATH.read_text(encoding="utf-8"),
            })
        
        # Choose appropriate prompt based on template type and document presence
        if self._template_type == "Policy" and self._document_content:
            # Policy-based spec with uploaded policy document
            system_prompt = POLICY_ASSISTANT_SYSTEM_PROMPT.format(
                document_content=self._document_content[:8000],  # Limit to ~8k chars
                template_text=self._template_text,
            )
        elif self._document_content:
            # Regular (app/skill) spec with document context
            system_prompt = ASSISTANT_WITH_DOCUMENT_PROMPT.format(
                document_content=self._document_content[:8000],  # Limit to ~8k chars
                template_type=self._template_type,
                template_text=self._template_text,
            )
        else:
            # Standard conversation without document
            system_prompt = ASSISTANT_SYSTEM_PROMPT.format(
                template_type=self._template_type,
                template_text=self._template_text,
            )
        
        messages.append({
            "role": "system",
            "content": system_prompt,
        })
        return messages

    def _start_conversation(self):
        """Trigger the first AI greeting without any user input."""
        self._set_busy("connecting to Ollama…")
        self._set_input_enabled(False)
        self._begin_ai_bubble()
        self._fire_worker(self._build_system_messages())

    def _send_user_message(self):
        text = self._input.toPlainText().strip()
        if not text or self._streaming:
            return
        self._input.clear()
        self._append_user_bubble(text)
        self._history.append({"role": "user", "content": text})
        self._set_input_enabled(False)
        self._begin_ai_bubble()
        messages = self._build_system_messages() + self._history
        self._fire_worker(messages)

    def _fire_worker(self, messages: list):
        self._streaming = True
        self._stream_buffer = ""
        self._worker = OllamaStreamWorker(messages, self._model, parent=self)
        self._worker.token.connect(self._on_token)
        self._worker.finished.connect(self._on_response_done)
        self._worker.errored.connect(self._on_error)
        self._worker.start()
        self._set_busy("assistant is thinking…")

    # ---------------------------------------------------------------- worker slots --

    def _on_token(self, token: str):
        self._stream_buffer += token
        # Switch spinner message from "thinking" to "receiving" on first token
        if len(self._stream_buffer) == len(token):
            self._set_busy("receiving response…")
        # Hide <SPEC> tags from the visible chat — stream everything else
        visible = token
        if "<SPEC>" in visible:
            visible = visible.replace("<SPEC>", "")
        if "</SPEC>" in visible:
            visible = visible.replace("</SPEC>", "")
        if visible:
            self._stream_ai_token(visible)

    def _on_response_done(self, full_text: str):
        self._streaming = False
        self._history.append({"role": "assistant", "content": full_text})
        self._stream_buffer = ""

        # Always enable Transfer after the first AI response
        self._transfer_btn.setEnabled(True)

        # Check for explicit spec proposal via <SPEC> tags
        if self._SPEC_OPEN in full_text and self._SPEC_CLOSE in full_text:
            start = full_text.index(self._SPEC_OPEN) + len(self._SPEC_OPEN)
            end   = full_text.index(self._SPEC_CLOSE)
            spec  = full_text[start:end].strip()
            # Strip outer code fence if model wrapped it
            if spec.startswith("```"):
                lines = spec.splitlines()
                spec  = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
            self._proposed_spec = spec
            self._spec_banner.setVisible(True)
            self._insert_meta('── Spec ready · use "Transfer to Editor" or the banner button above ──')
            self._set_idle("spec ready ✓")
        else:
            self._set_idle("waiting for you…")
            self._set_input_enabled(True)
            self._input.setFocus()

    def _on_error(self, message: str):
        self._streaming = False
        self._insert_meta(f"⚠ Error: {message}")
        self._set_idle("error — check Ollama is running")
        self._set_input_enabled(True)

    # ---------------------------------------------------------------- actions --

    def _best_spec_content(self) -> str:
        """
        Return the best available content to transfer:
        1. Extracted <SPEC> block (if model used tags)
        2. Last assistant message (fallback — user can tidy in editor)
        """
        if self._proposed_spec:
            return self._proposed_spec
        # Walk history in reverse for the last assistant turn
        for msg in reversed(self._history):
            if msg["role"] == "assistant":
                content = msg["content"]
                # Strip any <SPEC> wrapper just in case
                content = content.replace(self._SPEC_OPEN, "").replace(self._SPEC_CLOSE, "").strip()
                return content
        return ""

    def _transfer_to_editor(self):
        content = self._best_spec_content()
        if not content:
            return
        self.spec_proposed.emit(content)
        # Confirm in-chat and keep dialog open for further refinement
        self._insert_meta("✅  Transferred to editor — you can keep refining here.")
        self._set_status("transferred ✓")

    def _load_spec(self):
        """Banner button — transfer and close."""
        content = self._best_spec_content()
        if content:
            self.spec_proposed.emit(content)
        self.accept()

    def _set_input_enabled(self, enabled: bool):
        self._input.setEnabled(enabled)
        self._send_btn.setEnabled(enabled)
        # Mic button disabled while AI is streaming; voice state managed separately
        if not self._recording:
            self._mic_btn.setEnabled(enabled)
        # Transfer stays enabled once unlocked regardless of typing state

    # ---------------------------------------------------------------- voice --

    def _toggle_voice(self):
        if not self._recording:
            self._start_recording()
        else:
            self._stop_recording()

    def _start_recording(self):
        self._recorder = VoiceRecorderWorker(parent=self)
        self._recorder.recording_started.connect(self._on_recording_started)
        self._recorder.finished.connect(self._on_recording_done)
        self._recorder.errored.connect(self._on_voice_error)
        self._recorder.start()
        self._recording = True
        self._mic_btn.setText("🔴  Stop")
        self._mic_btn.setStyleSheet(
            "QPushButton { background:#c0392b; color:white; font-weight:bold; "
            "border-radius:4px; }"
            "QPushButton:hover { background:#e74c3c; }"
        )
        self._set_busy("starting microphone…")

    def _on_recording_started(self):
        self._set_busy("🎙  Recording — click Stop when done")

    def _stop_recording(self):
        if self._recorder:
            self._recorder.stop()
        self._recording = False
        self._mic_btn.setText("⏳  Transcribing…")
        self._mic_btn.setEnabled(False)
        self._set_busy("transcribing speech…")

    def _on_recording_done(self, audio):
        self._transcriber = WhisperWorker(audio, parent=self)
        self._transcriber.finished.connect(self._on_transcription_done)
        self._transcriber.errored.connect(self._on_voice_error)
        self._transcriber.start()

    def _on_transcription_done(self, text: str):
        if text:
            current = self._input.toPlainText()
            separator = " " if current and not current.endswith(" ") else ""
            self._input.setPlainText(current + separator + text)
            cursor = self._input.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End)
            self._input.setTextCursor(cursor)
            self._insert_meta(f'🎤  Voice input transcribed: "{text}"')
        self._reset_mic_btn()
        self._set_idle("✓ transcribed — edit or send")

    def _on_voice_error(self, message: str):
        from PyQt6.QtWidgets import QMessageBox as _MB
        _MB.warning(self, "Voice input error", message)
        self._reset_mic_btn()
        self._set_idle("voice error")

    def _reset_mic_btn(self):
        self._recording = False
        self._mic_btn.setText("🎤  Voice")
        self._mic_btn.setStyleSheet(
            "QPushButton { background:#6c3483; color:white; font-weight:bold; "
            "border-radius:4px; }"
            "QPushButton:hover { background:#884ea0; }"
            "QPushButton:disabled { background:#aaa; color:#ddd; }"
        )
        self._mic_btn.setEnabled(not self._streaming)

    def closeEvent(self, event):
        self._spinner_timer.stop()
        if self._worker:
            self._worker.cancel()
        if self._recorder:
            self._recorder.stop()
        if self._transcriber:
            self._transcriber.wait(500)
        event.accept()




class FormatToolBar(QToolBar):
    def __init__(self, editor: QTextEdit, parent=None):
        super().__init__("Formatting", parent)
        self.editor = editor
        self.setMovable(False)
        self.setIconSize(self.iconSize())
        self._build()

    def _build(self):
        self._add_action("H1", "Heading 1  (Ctrl+1)", self._h1, "Ctrl+1")
        self._add_action("H2", "Heading 2  (Ctrl+2)", self._h2, "Ctrl+2")
        self._add_action("H3", "Heading 3  (Ctrl+3)", self._h3, "Ctrl+3")
        self.addSeparator()
        self._add_action("𝐁",  "Bold  (Ctrl+B)",        self._bold,   "Ctrl+B")
        self._add_action("𝐼",  "Italic  (Ctrl+I)",      self._italic, "Ctrl+I")
        self._add_action("𝙼",  "Inline code  (Ctrl+`)", self._code,   "Ctrl+`")
        self.addSeparator()
        self._add_action("≡",  "Bullet list", self._bullet_list)
        self._add_action("1.", "Numbered list", self._numbered_list)
        self.addSeparator()
        self._add_action("—",  "Horizontal rule", self._hrule)
        self._add_action("☐",  "Checkbox item", self._checkbox)

    def _add_action(self, label: str, tooltip: str, slot, shortcut: str = None):
        btn = QPushButton(label)
        btn.setToolTip(tooltip)
        btn.setFixedWidth(36)
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn.clicked.connect(slot)
        if shortcut:
            act = QAction(label, self)
            act.setShortcut(QKeySequence(shortcut))
            act.triggered.connect(slot)
            self.editor.addAction(act)
        self.addWidget(btn)

    # --- heading helpers ---
    def _apply_heading(self, level: int):
        cursor = self.editor.textCursor()
        cursor.beginEditBlock()
        fmt = cursor.blockCharFormat()
        bfmt = cursor.blockFormat()

        heading_map = {
            1: QTextCharFormat(),
            2: QTextCharFormat(),
            3: QTextCharFormat(),
        }
        size_map = {1: 22, 2: 18, 3: 15}
        fmt.setFontPointSize(size_map[level])
        fmt.setFontWeight(700)
        cursor.setBlockCharFormat(fmt)
        # Store heading level as user state for toMarkdown conversion
        bfmt.setHeadingLevel(level)
        cursor.setBlockFormat(bfmt)
        cursor.endEditBlock()

    def _h1(self): self._apply_heading(1)
    def _h2(self): self._apply_heading(2)
    def _h3(self): self._apply_heading(3)

    def _bold(self):
        fmt = QTextCharFormat()
        fmt.setFontWeight(
            400 if self.editor.currentCharFormat().fontWeight() >= 700 else 700
        )
        self.editor.mergeCurrentCharFormat(fmt)

    def _italic(self):
        fmt = QTextCharFormat()
        fmt.setFontItalic(not self.editor.currentCharFormat().fontItalic())
        self.editor.mergeCurrentCharFormat(fmt)

    def _code(self):
        fmt = QTextCharFormat()
        cur = self.editor.currentCharFormat()
        if cur.fontFamily() == "monospace":
            fmt.setFontFamilies(["Helvetica Neue", "Arial"])
            fmt.setBackground(QColor("transparent"))
        else:
            fmt.setFontFamilies(["Menlo", "Monaco", "Courier New"])
            fmt.setBackground(QColor("#f0f0f0"))
        self.editor.mergeCurrentCharFormat(fmt)

    def _bullet_list(self):
        cursor = self.editor.textCursor()
        lst_fmt = QTextListFormat()
        lst_fmt.setStyle(QTextListFormat.Style.ListDisc)
        cursor.createList(lst_fmt)

    def _numbered_list(self):
        cursor = self.editor.textCursor()
        lst_fmt = QTextListFormat()
        lst_fmt.setStyle(QTextListFormat.Style.ListDecimal)
        cursor.createList(lst_fmt)

    def _hrule(self):
        cursor = self.editor.textCursor()
        cursor.beginEditBlock()
        cursor.insertBlock()
        cursor.insertHtml("<hr/>")
        cursor.insertBlock()
        cursor.endEditBlock()

    def _checkbox(self):
        cursor = self.editor.textCursor()
        cursor.insertText("- [ ] ")


# ---------------------------------------------------------------------------
# Ollama availability check
# ---------------------------------------------------------------------------

def _check_ollama() -> bool:
    """Return True if a local Ollama instance is reachable."""
    try:
        urllib.request.urlopen("http://localhost:11434/api/tags", timeout=2)
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------

class SpecBuilder(QMainWindow):
    def __init__(self):
        super().__init__()
        self.current_file: str | None = None
        self.modified = False
        self._ollama_available = _check_ollama()
        self.doc_manager = DocumentManager()  # Document upload manager
        self._setup_ui()
        self._setup_menu()
        self._load_template()
        if not self._ollama_available:
            self._disable_ai_features()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _setup_ui(self):
        self.setWindowTitle("SpecBuilder")
        self.setMinimumSize(960, 720)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(12, 10, 12, 8)
        root.setSpacing(6)

        # --- template toggle ---
        toggle_row = QHBoxLayout()
        toggle_row.addWidget(QLabel("Template:"))

        self.toggle_app = QPushButton("📄  Application")
        self.toggle_skill = QPushButton("🔧  Skill")
        self.toggle_policy = QPushButton("📋  Policy")
        for btn in (self.toggle_app, self.toggle_skill, self.toggle_policy):
            btn.setCheckable(True)
            btn.setFixedWidth(140)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.toggle_app.setChecked(True)
        self._style_toggle()

        self.toggle_app.clicked.connect(lambda: self._switch_template("app"))
        self.toggle_skill.clicked.connect(lambda: self._switch_template("skill"))
        self.toggle_policy.clicked.connect(lambda: self._switch_template("policy"))

        toggle_row.addWidget(self.toggle_app)
        toggle_row.addWidget(self.toggle_skill)
        toggle_row.addWidget(self.toggle_policy)
        
        # Document upload button
        self.upload_doc_btn = QPushButton("📤  Upload Document")
        self.upload_doc_btn.setFixedWidth(160)
        self.upload_doc_btn.clicked.connect(self._upload_document)
        toggle_row.addWidget(self.upload_doc_btn)
        
        toggle_row.addStretch()
        root.addLayout(toggle_row)

        # --- file path bar ---
        path_row = QHBoxLayout()
        path_row.addWidget(QLabel("Output file:"))
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText(
            "e.g. ~/projects/my-project/my-project.spec.md"
        )
        self.path_input.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        path_row.addWidget(self.path_input)
        browse_btn = QPushButton("Browse…")
        browse_btn.setFixedWidth(80)
        browse_btn.clicked.connect(self._browse_output)
        path_row.addWidget(browse_btn)
        root.addLayout(path_row)

        # --- action buttons ---
        btn_row = QHBoxLayout()
        new_btn  = self._btn("📄  New from Template", self._load_template,
                             "Reset editor to the blank spec template")
        load_btn = self._btn("📂  Load",              self._load_file,
                             "Open an existing .md spec file to edit")
        save_btn = self._btn("💾  Save",              self._save_file,
                             "Save to the output path above  (Ctrl+S)")
        save_btn.setDefault(True)

        self.assist_btn = self._btn("💬  Assist",  self._open_assistant,
                             "Open the AI assistant to build a spec through conversation")
        self.assist_btn.setStyleSheet(
            "QPushButton { background-color: #0066cc; color: white; font-weight: bold; "
            "border-radius: 4px; padding: 4px 10px; }"
            "QPushButton:hover { background-color: #0052a3; }"
        )

        self.improve_btn = self._btn("✨  Improve",   self._improve_spec,
                             "Send the spec to the local Ollama model for AI improvement")
        self.improve_btn.setStyleSheet(
            "QPushButton { background-color: #5b4fcf; color: white; font-weight: bold; "
            "border-radius: 4px; padding: 4px 10px; }"
            "QPushButton:hover { background-color: #6e62e0; }"
            "QPushButton:disabled { background-color: #aaa; color: #eee; }"
        )

        self.clear_hl_btn = self._btn("🧹  Clear highlights", self.clear_diff_highlights,
                             "Remove all diff highlights from the editor")
        self.clear_hl_btn.setVisible(False)   # shown only after an improve run

        # Model selector
        self.model_combo = QComboBox()
        self.model_combo.setToolTip("Ollama model to use for improvement")
        self.model_combo.setFixedWidth(130)
        self._populate_models()

        btn_row.addWidget(new_btn)
        btn_row.addWidget(load_btn)
        btn_row.addWidget(self.clear_hl_btn)
        btn_row.addStretch()
        self._model_label = QLabel("Model:")
        btn_row.addWidget(self._model_label)
        btn_row.addWidget(self.model_combo)
        btn_row.addWidget(self.assist_btn)
        btn_row.addWidget(self.improve_btn)
        btn_row.addWidget(save_btn)
        root.addLayout(btn_row)

        # --- formatting toolbar ---
        self.editor = QTextEdit()
        self.editor.setAcceptRichText(True)
        base_font = QFont("Helvetica Neue", 13)
        self.editor.setFont(base_font)
        self.editor.document().contentsChanged.connect(self._mark_modified)

        self.fmt_toolbar = FormatToolBar(self.editor, self)
        root.addWidget(self.fmt_toolbar)

        # --- editor ---
        root.addWidget(self.editor)

        # --- status bar ---
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Ready")

        # Ctrl+S shortcut
        save_action = QAction("Save", self)
        save_action.setShortcut(QKeySequence.StandardKey.Save)
        save_action.triggered.connect(self._save_file)
        self.addAction(save_action)

    def _btn(self, label: str, slot, tooltip: str = "") -> QPushButton:
        b = QPushButton(label)
        b.setToolTip(tooltip)
        b.clicked.connect(slot)
        return b

    def _populate_models(self):
        """Query Ollama for available models and populate the combo box."""
        try:
            with urllib.request.urlopen(
                "http://localhost:11434/api/tags", timeout=3
            ) as resp:
                data   = json.loads(resp.read())
                models = [m["name"] for m in data.get("models", [])]
        except Exception:
            models = [DEFAULT_MODEL]

        self.model_combo.clear()
        for m in models:
            self.model_combo.addItem(m)

        # Select DEFAULT_MODEL if present
        idx = self.model_combo.findText(DEFAULT_MODEL)
        if idx >= 0:
            self.model_combo.setCurrentIndex(idx)

    # ------------------------------------------------------------------
    # Ollama feature gating
    # ------------------------------------------------------------------

    def _disable_ai_features(self):
        """Hide AI buttons and inform the user that Ollama is not running."""
        for widget in (self.assist_btn, self.improve_btn,
                       self.model_combo, self._model_label):
            widget.setVisible(False)

        msg = QMessageBox(self)
        msg.setWindowTitle("AI features unavailable")
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setText("<b>Ollama is not running.</b>")
        msg.setInformativeText(
            "The <b>Assist</b> and <b>Improve</b> features require a local "
            "Ollama installation.<br><br>"
            "Install Ollama from <a href='https://ollama.com'>ollama.com</a>, "
            "start it with <code>ollama serve</code>, then relaunch SpecBuilder."
        )
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg.exec()

    # ------------------------------------------------------------------
    # Template toggle
    # ------------------------------------------------------------------

    _TOGGLE_ACTIVE   = ("QPushButton { background-color: #1a7f5a; color: white; "
                        "font-weight: bold; border-radius: 4px; padding: 4px 10px; }")
    _TOGGLE_INACTIVE = ("QPushButton { background-color: #e0e0e0; color: #333; "
                        "border-radius: 4px; padding: 4px 10px; }")

    def _style_toggle(self):
        self.toggle_app.setStyleSheet(
            self._TOGGLE_ACTIVE if self.toggle_app.isChecked() else self._TOGGLE_INACTIVE
        )
        self.toggle_skill.setStyleSheet(
            self._TOGGLE_ACTIVE if self.toggle_skill.isChecked() else self._TOGGLE_INACTIVE
        )
        self.toggle_policy.setStyleSheet(
            self._TOGGLE_ACTIVE if self.toggle_policy.isChecked() else self._TOGGLE_INACTIVE
        )

    def _switch_template(self, mode: str):
        """Switch between application, skill, and policy templates."""
        if self.modified and not self._confirm_discard():
            # Revert toggle state
            self.toggle_app.setChecked(mode == "app")
            self.toggle_skill.setChecked(mode == "skill")
            self.toggle_policy.setChecked(mode == "policy")
            self._style_toggle()
            return

        self.toggle_app.setChecked(mode == "app")
        self.toggle_skill.setChecked(mode == "skill")
        self.toggle_policy.setChecked(mode == "policy")
        self._style_toggle()
        self._load_template(confirm=False)

    def _active_template_path(self) -> Path:
        if self.toggle_skill.isChecked():
            return SKILL_TEMPLATE_PATH
        elif self.toggle_policy.isChecked():
            return POLICY_TEMPLATE_PATH
        else:
            return TEMPLATE_PATH

    def _setup_menu(self):
        mb = self.menuBar()

        file_m = mb.addMenu("File")
        file_m.addAction(QAction(
            "New from Template", self,
            triggered=self._load_template,
            shortcut=QKeySequence.StandardKey.New,
        ))
        file_m.addAction(QAction(
            "Open…", self,
            triggered=self._load_file,
            shortcut=QKeySequence.StandardKey.Open,
        ))
        file_m.addSeparator()
        file_m.addAction(QAction(
            "Save", self,
            triggered=self._save_file,
            shortcut=QKeySequence.StandardKey.Save,
        ))
        file_m.addAction(QAction(
            "Save As…", self,
            triggered=self._save_as,
            shortcut=QKeySequence("Ctrl+Shift+S"),
        ))
        file_m.addSeparator()
        file_m.addAction(QAction(
            "Quit", self,
            triggered=self.close,
            shortcut=QKeySequence.StandardKey.Quit,
        ))

        edit_m = mb.addMenu("Edit")
        edit_m.addAction(QAction(
            "Undo", self,
            triggered=self.editor.undo,
            shortcut=QKeySequence.StandardKey.Undo,
        ))
        edit_m.addAction(QAction(
            "Redo", self,
            triggered=self.editor.redo,
            shortcut=QKeySequence.StandardKey.Redo,
        ))

    # ------------------------------------------------------------------
    # File operations & Document Management
    # ------------------------------------------------------------------

    def _upload_document(self):
        """Upload a PDF, Markdown, or plain text document for context."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Upload Policy or Reference Document",
            str(Path.home()),
            "Documents (*.pdf *.md *.markdown *.txt);;All Files (*)",
        )
        if not file_path:
            return
        
        try:
            doc_name = self.doc_manager.add_document(Path(file_path))
            doc_summary = self.doc_manager.get_document_summary(doc_name)
            QMessageBox.information(
                self, "Document loaded",
                f"✅  Document loaded: {doc_summary}\n\n"
                f"Use this document as context for spec generation by clicking 'Assist'."
            )
            self.status.showMessage(f"📄  Document loaded: {doc_summary}")
        except Exception as e:
            QMessageBox.critical(self, "Failed to load document", str(e))

    def _get_active_template_type(self) -> str:
        """Return the current template type for assistant."""
        if self.toggle_skill.isChecked():
            return "Skill"
        elif self.toggle_policy.isChecked():
            return "Policy"
        else:
            return "Application"

    def _open_assistant(self):
        """Open the AI assistant dialog to build a spec through conversation."""
        tpl_path = self._active_template_path()
        if not tpl_path.exists():
            QMessageBox.warning(self, "Template missing",
                                f"Cannot find template:\n{tpl_path}")
            return
        template_text = tpl_path.read_text()
        template_type = self._get_active_template_type()
        model = self.model_combo.currentText() or DEFAULT_MODEL
        doc_content = self.doc_manager.get_active_content() if self.doc_manager.documents else None

        dlg = AssistantDialog(
            template_text, template_type, model,
            document_content=doc_content,
            parent=self
        )
        dlg.spec_proposed.connect(self._on_spec_proposed)
        dlg.exec()

    def _on_spec_proposed(self, spec_md: str):
        if self.modified and not self._confirm_discard():
            return
        self._set_content(spec_md)
        self.current_file = None
        self.path_input.clear()
        self.modified = True
        self._update_title()
        self.status.showMessage(
            "✅  Spec loaded from Assistant — review, edit, then save."
        )

    def _load_template(self, confirm: bool = True):
        if confirm and self.modified and not self._confirm_discard():
            return
        tpl = self._active_template_path()
        if tpl.exists():
            self._set_content(tpl.read_text())
            self.current_file = None
            self.path_input.clear()
            self.modified = False
            self._update_title()
            label = "Skill" if self.toggle_skill.isChecked() else "Application"
            self.status.showMessage(f"Loaded {label} template: {tpl.name}")
        else:
            QMessageBox.warning(
                self, "Template not found",
                f"Could not locate template at:\n{tpl}\n\n"
                "Starting with a blank document.",
            )
            self.editor.clear()
            self.status.showMessage("⚠️  Template not found — blank document")

    def _load_file(self):
        if self.modified and not self._confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Spec File",
            str(Path.home()),
            "Markdown Files (*.md *.markdown);;All Files (*)",
        )
        if not path:
            return
        try:
            self._set_content(Path(path).read_text())
            self.current_file = path
            self.path_input.setText(path)
            self.modified = False
            self._update_title()
            self.status.showMessage(f"Opened: {path}")
        except Exception as exc:
            QMessageBox.critical(self, "Open failed", f"Could not read file:\n{exc}")

    def _browse_output(self):
        start = self.path_input.text().strip() or str(Path.home())
        path, _ = QFileDialog.getSaveFileName(
            self, "Choose output location",
            start,
            "Markdown Files (*.md *.markdown);;All Files (*)",
        )
        if path:
            self.path_input.setText(path)

    def _save_file(self):
        path = self.path_input.text().strip()
        if not path:
            QMessageBox.warning(
                self, "No output path",
                "Please enter or browse to an output file path before saving.",
            )
            return
        self._write(str(Path(path).expanduser()))

    def _save_as(self):
        start = self.path_input.text().strip() or str(Path.home())
        path, _ = QFileDialog.getSaveFileName(
            self, "Save As",
            start,
            "Markdown Files (*.md *.markdown);;All Files (*)",
        )
        if path:
            self.path_input.setText(path)
            self._write(path)

    def _write(self, path: str):
        try:
            md = self.editor.toMarkdown()
            dest = Path(path)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(md, encoding="utf-8")
            self.current_file = path
            self.modified = False
            self._update_title()
            self.status.showMessage(f"Saved → {path}")
        except Exception as exc:
            QMessageBox.critical(self, "Save failed", f"Could not save file:\n{exc}")

    # ------------------------------------------------------------------
    # AI Improvement
    # ------------------------------------------------------------------

    def _improve_spec(self):
        """Open the streaming improve modal."""
        markdown = self.editor.toMarkdown().strip()
        if not markdown:
            QMessageBox.warning(self, "Nothing to improve", "The editor is empty.")
            return

        model = self.model_combo.currentText() or DEFAULT_MODEL

        # Snapshot original before any changes
        self._original_md = markdown

        self._worker = ImproveWorker(markdown, model, parent=self)
        self._dialog = ImproveDialog(self._worker, model, parent=self)
        self._dialog.applied.connect(self._on_improve_applied)
        self._dialog.finished.connect(self._on_dialog_closed)

        self.improve_btn.setEnabled(False)
        self.improve_btn.setText("⏳  Improving…")
        self.status.showMessage(f"✨  Sending spec to {model} for improvement…")

        self._worker.start()
        self._dialog.exec()   # blocks until dialog is closed

    def _on_improve_applied(self, improved_md: str):
        # Capture rendered block texts BEFORE switching content
        # (editor still holds original while modal was open)
        old_blocks = self._extract_block_texts()
        self._set_content(improved_md)
        self.modified = True
        self._update_title()
        if old_blocks:
            self._apply_diff_highlights_rendered(old_blocks)
            self.clear_hl_btn.setVisible(True)
        self.status.showMessage(
            "✅  Spec improved — changed lines highlighted in red. Save when ready."
        )

    def _on_dialog_closed(self):
        self._worker.cancel()
        self.improve_btn.setEnabled(True)
        self.improve_btn.setText("✨  Improve")
        if not self._worker.isFinished():
            self._worker.wait(2000)

    # ------------------------------------------------------------------
    # Diff highlighting
    # ------------------------------------------------------------------

    _CHANGED_BG = QColor("#ffd6d6")   # soft red   — changed / replaced lines
    _ADDED_BG   = QColor("#d6f5d6")   # soft green — inserted lines

    def _extract_block_texts(self) -> list[str]:
        """Return the plain text of every block in the current document."""
        texts = []
        block = self.editor.document().begin()
        while block.isValid():
            texts.append(block.text())
            block = block.next()
        return texts

    def _apply_diff_highlights_rendered(self, old_blocks: list[str]):
        """
        Diff old rendered block texts against the current (new) document blocks,
        then highlight changed / added blocks in place.
        Both sides are already plain text so comparison is exact.
        """
        new_blocks = self._extract_block_texts()

        # Build set of new-side indices that are changed or inserted
        matcher = difflib.SequenceMatcher(None, old_blocks, new_blocks, autojunk=False)
        changed_indices: set[int] = set()
        added_indices:   set[int] = set()
        for tag, _i1, _i2, j1, j2 in matcher.get_opcodes():
            if tag == "replace":
                changed_indices.update(range(j1, j2))
            elif tag == "insert":
                added_indices.update(range(j1, j2))

        if not changed_indices and not added_indices:
            return

        doc    = self.editor.document()
        cursor = QTextCursor(doc)
        cursor.beginEditBlock()

        block = doc.begin()
        idx   = 0
        while block.isValid():
            if idx in changed_indices:
                colour = self._CHANGED_BG
            elif idx in added_indices:
                colour = self._ADDED_BG
            else:
                block = block.next()
                idx  += 1
                continue

            fmt = QTextBlockFormat(block.blockFormat())
            fmt.setBackground(colour)
            blk_cursor = QTextCursor(block)
            blk_cursor.setBlockFormat(fmt)

            block = block.next()
            idx  += 1

        cursor.endEditBlock()

    def clear_diff_highlights(self):
        """Remove all diff background highlights from the document."""
        doc    = self.editor.document()
        cursor = QTextCursor(doc)
        cursor.beginEditBlock()
        transparent = QColor(Qt.GlobalColor.transparent)
        block = doc.begin()
        while block.isValid():
            fmt = QTextBlockFormat(block.blockFormat())
            fmt.setBackground(transparent)
            blk_cursor = QTextCursor(block)
            blk_cursor.setBlockFormat(fmt)
            block = block.next()
        cursor.endEditBlock()
        self.clear_hl_btn.setVisible(False)
        self.status.showMessage("Highlights cleared.")

    def _set_content(self, text: str):
        """Load markdown text into the WYSIWYG editor."""
        self.editor.setMarkdown(text)

    def _mark_modified(self):
        if not self.modified:
            self.modified = True
            self._update_title()

    def _update_title(self):
        name = Path(self.current_file).name if self.current_file else "New Spec"
        dot = " •" if self.modified else ""
        self.setWindowTitle(f"SpecBuilder — {name}{dot}")

    def _confirm_discard(self) -> bool:
        """Ask user whether to discard unsaved changes. Returns True if safe to proceed."""
        reply = QMessageBox.question(
            self, "Unsaved changes",
            "You have unsaved changes. Discard them?",
            QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
        )
        return reply == QMessageBox.StandardButton.Discard

    def closeEvent(self, event):
        if self.modified:
            reply = QMessageBox.question(
                self, "Unsaved changes",
                "You have unsaved changes. Save before closing?",
                QMessageBox.StandardButton.Save |
                QMessageBox.StandardButton.Discard |
                QMessageBox.StandardButton.Cancel,
            )
            if reply == QMessageBox.StandardButton.Save:
                self._save_file()
                event.accept()
            elif reply == QMessageBox.StandardButton.Discard:
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("SpecBuilder")
    app.setOrganizationName("Gary Mason")

    # macOS: use the native font
    if sys.platform == "darwin":
        app.setStyle("macOS")

    window = SpecBuilder()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
