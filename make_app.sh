#!/usr/bin/env bash
# make_app.sh — Builds SpecBuilder.app and places it in ~/Applications (and Desktop)
#
# Requirements:
#   macOS 13+, Xcode Command Line Tools, Ollama running
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_NAME="SpecBuilder"
APP_BUNDLE="$SCRIPT_DIR/$APP_NAME.app"

echo "🔨  Building SpecBuilderApp (release)…"
cd "$SCRIPT_DIR/SpecBuilderApp"
swift build -c release 2>&1

BINARY=".build/release/SpecBuilderApp"
[[ -f "$BINARY" ]] || { echo "❌  Binary not found"; exit 1; }

echo "📦  Creating $APP_NAME.app bundle…"
rm -rf "$APP_BUNDLE"
mkdir -p "$APP_BUNDLE/Contents/MacOS"
mkdir -p "$APP_BUNDLE/Contents/Resources"

# Binary
cp "$BINARY" "$APP_BUNDLE/Contents/MacOS/$APP_NAME"
# Wait - the binary name in Info.plist CFBundleExecutable is "SpecBuilderApp"
cp "$BINARY" "$APP_BUNDLE/Contents/MacOS/SpecBuilderApp"

# Info.plist
cp "$SCRIPT_DIR/SpecBuilderApp/Info.plist" "$APP_BUNDLE/Contents/Info.plist"

# Templates and agent context — bundled so the app is self-contained
cp "$SCRIPT_DIR/project-spec-template.md"  "$APP_BUNDLE/Contents/Resources/"
cp "$SCRIPT_DIR/skill-spec-template.md"    "$APP_BUNDLE/Contents/Resources/"
cp "$SCRIPT_DIR/policy-spec-template.md"   "$APP_BUNDLE/Contents/Resources/"
cp "$SCRIPT_DIR/spec-agent-context.md"     "$APP_BUNDLE/Contents/Resources/"

# Documentation
cp "$SCRIPT_DIR/QUICK_START_DOCUMENT_UPLOAD.md"  "$APP_BUNDLE/Contents/Resources/"
cp "$SCRIPT_DIR/DOCUMENT_UPLOAD_FEATURE.md"      "$APP_BUNDLE/Contents/Resources/"
cp "$SCRIPT_DIR/IMPLEMENTATION_SUMMARY.md"       "$APP_BUNDLE/Contents/Resources/"
cp "$SCRIPT_DIR/CHANGELOG_DOCUMENT_UPLOAD.md"    "$APP_BUNDLE/Contents/Resources/"

echo "✅  Bundle created: $APP_BUNDLE"

# Install to ~/Applications
mkdir -p "$HOME/Applications"
rm -rf "$HOME/Applications/$APP_NAME.app"
cp -R "$APP_BUNDLE" "$HOME/Applications/$APP_NAME.app"
echo "✅  Installed → ~/Applications/$APP_NAME.app"

# Symlink on Desktop for easy access
DESKTOP_LINK="$HOME/Desktop/$APP_NAME.app"
rm -f "$DESKTOP_LINK"
ln -s "$HOME/Applications/$APP_NAME.app" "$DESKTOP_LINK"
echo "✅  Desktop shortcut → $DESKTOP_LINK"

echo ""
echo "🚀  Launch with:"
echo "    open ~/Applications/$APP_NAME.app"
echo "    or double-click the icon on your Desktop"
