# SpecBuilder

A lightweight WYSIWYG Markdown spec-template editor for macOS.

## Requirements

- Python 3.11+
- PyQt6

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
