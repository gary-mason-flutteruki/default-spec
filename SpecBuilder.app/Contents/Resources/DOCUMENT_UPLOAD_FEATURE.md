# SpecBuilder Document Upload Feature

## Overview

SpecBuilder now supports uploading policy documents, standards references, and other requirement documents to enhance spec generation. This allows you to:

1. **Create policy compliance specs** from your organization's policy documents
2. **Build specs informed by standards** by uploading reference documents
3. **Generate implementation specs** that directly reference your requirements

## What's New

### 1. Document Upload UI
A new **"📤 Upload Document"** button is now available in the template selection toolbar. Supported formats:
- **PDF** (.pdf) — automatically extracts text
- **Markdown** (.md, .markdown) — loads as-is
- **Plain Text** (.txt) — loads as-is

### 2. New Policy Spec Template
A dedicated **Policy Compliance Specification** template (`policy-spec-template.md`) is available for creating compliance implementation specs. This template includes:
- Policy reference sections
- Functional compliance requirements (with traceability to policy)
- Implementation phases and timeline
- Risk analysis and mitigation
- Compliance testing and validation
- Audit and monitoring strategies

### 3. Smart Assistant Behavior

The AI assistant now adapts its behavior based on:

#### Standard Mode (App/Skill without document)
- Original conversation-based spec generation
- Asks for project description, requirements, tech stack, etc.

#### Document Context Mode (App/Skill + uploaded document)
- Uses document content to inform questions
- Asks how the document relates to the project
- Infers requirements and patterns from the document
- Requires fewer back-and-forth questions (typically 3–5 exchanges vs. 4–7)

#### Policy Compliance Mode (Policy template + uploaded policy)
- Specifically designed for policy compliance planning
- Extracts key policy pillars and requirements
- Maps policy sections to testable system requirements
- Plans implementation phases with risk mitigation
- Includes audit and monitoring strategy

## How to Use

### Basic Workflow: Create a Policy Compliance Spec

1. **Click "📤 Upload Document"**
   - Select your policy document (PDF, Markdown, or plain text)
   - The app will extract and load the text
   - Status bar confirms: "📄 Document loaded: [filename] (X.X KB)"

2. **Select the Policy Template**
   - Click the **"📋 Policy"** template button
   - The editor resets to the policy compliance template

3. **Open the Assistant**
   - Click **"💬 Assist"** to open the conversation dialog
   - The assistant will reference your policy document
   - Have a focused conversation about:
     - Which systems/teams need compliance
     - Current compliance state
     - Implementation timeline and priorities
     - Available resources
     - Monitoring approach

4. **Review and Refine**
   - After 4–7 exchanges, the assistant proposes a completed spec
   - The spec is wrapped in `<SPEC>…</SPEC>` tags
   - Click "Load into Editor" to load it
   - Edit and refine as needed in the editor
   - Save to your desired location

### Advanced Workflow: Generate App/Skill Spec with Reference Document

1. **Upload a reference document** (architecture guide, coding standards, design patterns)
2. **Select App or Skill template**
3. **Click "Assist"** — the assistant will use the document to inform questions
4. **Describe your project** and reference how it aligns with the document
5. **Receive a spec** that incorporates the document's guidance

### Manual Workflow: Build from Template with Document Reference

1. **Upload a document** for context
2. **Load the template** (App, Skill, or Policy)
3. **Edit the spec manually** in the editor
4. **Reference the document** by pasting sections or copying key requirements
5. **Save when complete**

## Internals

### Document Manager (`DocumentManager` class)

Tracks uploaded documents in memory:
```python
doc_manager.add_document(Path("ssdc-policy.pdf"))  # Returns doc name
doc_manager.get_active_content()  # Get content of active document
doc_manager.list_documents()  # List all loaded doc names
```

**Note:** Documents are stored in memory for the session; they are not persisted to disk.

### Text Extraction

- **PDF**: Uses `pypdf` library to extract text from all pages
- **Markdown/Text**: Loaded directly as UTF-8 text

Large documents are truncated to ~8KB when passed to the AI to avoid token limits.

### AI System Prompts

Three system prompts are now used:

1. **`ASSISTANT_SYSTEM_PROMPT`** — Standard app/skill spec (no document)
2. **`ASSISTANT_WITH_DOCUMENT_PROMPT`** — App/skill spec with document context
3. **`POLICY_ASSISTANT_SYSTEM_PROMPT`** — Policy compliance spec from policy document

### Template Files

- `project-spec-template.md` — Application spec template (existing)
- `skill-spec-template.md` — Skill spec template (existing)
- `policy-spec-template.md` — Policy compliance spec template (new)

## Examples

### Example 1: Secure Software Development Lifecycle Policy

**Scenario:** Your organization has an SSDC policy (500+ pages). You want to create a compliance implementation spec.

**Steps:**
1. Export the SSDC policy as PDF: `SSDC-Policy-2024.pdf`
2. Click "📤 Upload Document" → select the PDF
3. Click "📋 Policy" template
4. Click "💬 Assist"
5. Describe your target systems and timeline
6. Assistant creates a compliance spec mapping every policy requirement to implementation tasks
7. Load into editor, review, and refine
8. Save as `SSDC-Implementation-Plan.spec.md`

**Output includes:**
- Functional requirements for each policy pillar
- Implementation phases with dependencies
- Testing and validation strategy
- Risk analysis and mitigation
- Audit and monitoring checklist

### Example 2: Flutter Architecture Guide

**Scenario:** Your team has a Flutter architecture guide. You want to create an app spec that follows it.

**Steps:**
1. Upload the guide: `flutter-architecture-guide.md`
2. Click "📄 Application" template (default)
3. Click "💬 Assist"
4. Describe your app; reference how it aligns with the guide
5. Assistant asks clarifying questions informed by the guide
6. Receive a spec that incorporates Flutter best practices
7. Load and save

## Configuration

### Model Selection
- The model dropdown applies to both spec improvement and AI assistant
- Default: `gemma4:e2b` (configured in `main.py`)

### Document Size Limits
- No hard size limit for upload
- Documents >8KB are truncated when sent to AI (to preserve tokens)
- Full document is still stored in memory

### File Formats
Update the file dialog in `_upload_document()` to support additional formats:
```python
"Documents (*.pdf *.md *.markdown *.txt);;All Files (*)"
```

## Troubleshooting

### "PDF support requires pypdf"
Run: `pip install pypdf`

### Document loads but assistant doesn't reference it
- Ensure you clicked "📤 Upload Document" and saw the confirmation
- Confirm the status bar shows the document is loaded
- Make sure to click "💬 Assist" (not just "✨ Improve") to use document context

### Document text looks garbled in PDF
- PDFs with complex layouts or scanned images may extract poorly
- Try converting to plain text first
- For scanned PDFs, consider OCR first

### "Cannot reach Ollama" error
- Ensure Ollama is running: `ollama serve`
- Check it's accessible: `curl http://localhost:11434/api/tags`

## Dependencies

The following packages were added:
- `pypdf>=4.0.0` — PDF text extraction

All other dependencies remain unchanged:
- `PyQt6>=6.4.0`
- `sounddevice>=0.4.6`
- `numpy>=1.24.0`
- `faster-whisper>=1.0.0`

Install all dependencies:
```bash
pip install -r specbuilder/requirements.txt
```

## Technical Details

### MessageFormat for AssistantDialog

The `AssistantDialog` constructor now accepts:
```python
AssistantDialog(
    template_text,           # Template markdown
    template_type,           # "Application" | "Skill" | "Policy"
    model,                   # Ollama model name
    document_content=None,   # Optional: extracted document text
    parent=None
)
```

When `document_content` is provided, the appropriate system prompt is selected automatically.

### Memory Usage

- Documents are stored in `DocumentManager.documents` (in-memory dictionary)
- Large PDFs are loaded entirely into memory
- Consider available RAM for very large documents (1000+ pages)

### Future Enhancements

Potential improvements:
1. **Persistent document storage** — Save uploaded docs between sessions
2. **Document chunks/vectorization** — Use embeddings for context retrieval
3. **Multi-document specs** — Reference multiple documents in one spec
4. **Policy diff highlighting** — Show which requirements are already met
5. **Compliance report generation** — Auto-generate audit reports

## Quick Reference

| Action | Button | Shortcut | Result |
|--------|--------|----------|--------|
| Upload document | "📤 Upload Document" | — | Loads PDF/MD/TXT into context |
| Select policy mode | "📋 Policy" | — | Switches to policy compliance template |
| Assist with document | "💬 Assist" | — | Opens assistant with document context |
| Save current doc | "💾 Save" | Ctrl+S | Saves spec to file |
| Clear highlights | "🧹 Clear highlights" | — | Removes diff marks (after Improve) |

---

**Version:** 1.0  
**Last Updated:** August 2026
