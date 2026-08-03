# SpecBuilder — AI-Powered Spec Generation with Document Upload

## 🚀 Overview

SpecBuilder is a desktop application for creating precise, machine-readable specification documents. Use it to:

- **Build application and skill specs** through guided AI conversations
- **Create policy compliance specs** from your organization's policy documents
- **Upload reference documents** (PDF, Markdown, plain text) to inform spec generation
- **Improve existing specs** with local AI (Ollama)
- **Record voice input** for hands-free spec building

**New in v1.0:** Document upload feature allows you to upload policy documents, architecture guides, or standards references to feed into spec generation.

## ✨ Key Features

| Feature | Description |
|---------|-------------|
| **Conversation-Based Spec Generation** | Q&A with local AI to build complete specs |
| **Document Context** | Upload PDF/Markdown/text docs to inform spec generation |
| **Policy Compliance Mode** | Generate compliance implementation specs from policy documents |
| **Three Spec Templates** | Application, Skill, and Policy (new) templates |
| **Spec Improvement** | Send specs to AI for automatic enhancement |
| **Voice Input** | Record voice notes and transcribe them (faster-whisper) |
| **Rich Markdown Editing** | WYSIWYG editor with formatting toolbar |
| **Local AI Only** | Everything runs on localhost:11434 (Ollama) — nothing leaves your machine |

## 📋 Getting Started

### Installation

1. **Install dependencies:**
   ```bash
   pip install -r specbuilder/requirements.txt
   ```

2. **Ensure Ollama is running:**
   ```bash
   ollama serve
   # In another terminal:
   ollama pull gemma4:e2b  # or your preferred model
   ```

3. **Run SpecBuilder:**
   ```bash
   python3 specbuilder/main.py
   ```

   Or use the convenience script:
   ```bash
   ./run.sh  # macOS/Linux
   run.bat   # Windows
   ```

### Quick Start

**Build a spec from scratch:**
1. Click **"💬 Assist"** to start a conversation with the AI
2. Describe your project or skill
3. Answer 4–7 focused questions
4. Load the generated spec into the editor
5. Save as `.spec.md`

**Build a compliance spec from a policy:**
1. Click **"📤 Upload Document"** and select your SSDC/policy PDF
2. Click **"📋 Policy"** template
3. Click **"💬 Assist"**
4. Describe which systems need compliance and your timeline
5. Get a complete compliance implementation spec

See [QUICK_START_DOCUMENT_UPLOAD.md](QUICK_START_DOCUMENT_UPLOAD.md) for step-by-step examples.

## 📁 Project Structure

```
.
├── specbuilder/
│   ├── main.py                 # Main application (all UI & logic in one file)
│   └── requirements.txt         # Python dependencies
├── project-spec-template.md     # Application spec template
├── skill-spec-template.md       # Skill spec template
├── policy-spec-template.md      # Policy compliance spec template (NEW)
├── spec-agent-context.md        # AI system context/persona
├── DOCUMENT_UPLOAD_FEATURE.md  # Full feature documentation (NEW)
├── QUICK_START_DOCUMENT_UPLOAD.md  # Quick start guide (NEW)
├── IMPLEMENTATION_SUMMARY.md   # Technical implementation details (NEW)
├── run.sh                       # Convenience script (macOS/Linux)
└── run.bat                      # Convenience script (Windows)
```

## 🎯 Usage Modes

### 1. Conversation Mode
- No documents
- Traditional Q&A with AI
- Build specs from scratch

**Use when:** Starting a new project without reference materials

### 2. Document Context Mode
- Upload architecture guide, coding standards, design patterns
- AI uses document to inform questions
- Generate spec aligned with your standards

**Use when:** Want new specs to follow your organization's standards

### 3. Policy Compliance Mode
- Upload a policy document (SSDC, PCI-DSS, SOC 2, GDPR, etc.)
- AI creates a compliance implementation plan
- Maps every policy requirement to system requirements
- Includes testing, audit, and monitoring strategies

**Use when:** Implementing regulatory or organizational compliance

## ⌨️ Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| **Ctrl+S** | Save the current spec |
| **Ctrl+N** | Load new template |
| **Ctrl+O** | Open existing spec file |
| **Ctrl+B** | Bold text |
| **Ctrl+I** | Italic text |
| **Ctrl+`** | Inline code |
| **Ctrl+1/2/3** | Heading 1/2/3 |

## 🔧 Requirements

- **Python:** 3.8+
- **Ollama:** Running locally on `localhost:11434`
- **Dependencies:** See `specbuilder/requirements.txt`
  - PyQt6 (UI framework)
  - faster-whisper (voice transcription)
  - sounddevice (audio recording)
  - numpy (audio processing)
  - pypdf (PDF text extraction) — NEW for document upload

## 📚 Documentation

- **[QUICK_START_DOCUMENT_UPLOAD.md](QUICK_START_DOCUMENT_UPLOAD.md)** — 60-second guides and step-by-step workflows
- **[DOCUMENT_UPLOAD_FEATURE.md](DOCUMENT_UPLOAD_FEATURE.md)** — Complete feature documentation with examples
- **[IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)** — Technical implementation details for developers
- **[specbuilder.spec.md](specbuilder.spec.md)** — SpecBuilder's own spec (dogfooding example)

## 🚀 Features in Detail

### Document Upload
Upload PDF, Markdown, or plain text documents to use as context for spec generation:
```
📤 Upload Document
  ↓ Select file (PDF/MD/TXT)
  ↓ Text automatically extracted
  ↓ Used by AI assistant to inform questions
```

### AI Improvement
Send a spec to the local AI for automatic improvement:
```
✨ Improve
  ↓ Highlight changes with diff coloring
  ↓ Review improvements
  ↓ Accept or reject changes
```

### Voice Input
Record voice notes and have them transcribed via faster-whisper:
```
🎤 Voice (in assistant dialog)
  ↓ Record spoken note
  ↓ Transcribed automatically
  ↓ Appended to text input
```

## ⚙️ Configuration

### Change the default model:
Edit `specbuilder/main.py`:
```python
DEFAULT_MODEL = "gemma4:e2b"  # Change to your preferred model
```

### Change Ollama endpoint:
```python
OLLAMA_URL = "http://localhost:11434/api/chat"  # Change host/port if needed
```

### Whisper voice model:
```python
WHISPER_MODEL_SIZE = "tiny"   # or "base", "small", "medium", "large"
```

## 🧪 Testing

```bash
# Check syntax
python3 -m py_compile specbuilder/main.py

# Run tests (if present)
python3 -m pytest tests/ -v
```

## 🐛 Troubleshooting

### "Cannot reach Ollama" error
- Ensure Ollama is running: `ollama serve`
- Check it's accessible: `curl http://localhost:11434/api/tags`
- Verify firewall/network doesn't block localhost:11434

### "PDF support requires pypdf"
- Install: `pip install pypdf`
- Re-run app

### Assistant not using uploaded document
- Confirm status bar shows "📄 Document loaded: ..."
- Click **"💬 Assist"** (not "✨ Improve")
- Only the Assist button uses document context

### Slow response time
- Check Ollama process is running: `ps aux | grep ollama`
- Consider a larger model if available
- Ensure no other heavy processes are running

## 📝 Example Specs

This repo includes `specbuilder.spec.md` — SpecBuilder's own specification document built using SpecBuilder. Use it as a reference for spec structure and quality.

## 🔐 Privacy & Security

- **Local Only:** All AI processing happens on your machine (localhost:11434)
- **No Cloud:** Specs and documents never leave your computer
- **No Telemetry:** No usage tracking or external calls

## 🤝 Contributing

Contributions welcome! To contribute:

1. Create a feature branch from `main`
2. Make your changes
3. Test thoroughly
4. Open a pull request with a clear description

## 📄 License

See the repository license file.

---

**Version:** 1.0  
**Last Updated:** August 2026  
**Maintainer:** Gary Mason