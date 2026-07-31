#!/usr/bin/env bash
# build.sh — Build and run SpecBuilder (Swift native macOS app)
#
# Requirements:
#   - macOS 13+
#   - Xcode Command Line Tools (xcode-select --install)
#   - Ollama running: ollama serve && ollama pull gemma4:e2b
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$SCRIPT_DIR/SpecBuilderApp"

cd "$APP_DIR"

echo "🔨  Building SpecBuilderApp…"
swift build -c release 2>&1

BINARY="$APP_DIR/.build/release/SpecBuilderApp"

if [[ ! -f "$BINARY" ]]; then
    echo "❌  Build failed — binary not found at $BINARY"
    exit 1
fi

echo "✅  Build succeeded."
echo "🚀  Launching SpecBuilderApp…"

# Run from the repo root so relative template paths resolve correctly
cd "$SCRIPT_DIR"
exec "$BINARY"
