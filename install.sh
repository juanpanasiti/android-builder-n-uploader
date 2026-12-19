#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if ! command -v uv >/dev/null 2>&1; then
    echo "Error: 'uv' is not installed or not in PATH." >&2
    echo "Install it from https://docs.astral.sh/uv/ and try again." >&2
    exit 1
fi

INSTALL_ARGS=(--force)
if [[ "${1:-}" == "--editable" || "${1:-}" == "-e" ]]; then
    INSTALL_ARGS+=(--editable)
    echo "Installing android-builder in editable mode..."
elif [[ $# -gt 0 ]]; then
    echo "Usage: $0 [--editable|-e]" >&2
    exit 1
else
    echo "Installing android-builder..."
fi

uv tool install "${INSTALL_ARGS[@]}" "$SCRIPT_DIR"

if command -v ab >/dev/null 2>&1; then
    echo "Installed successfully: $(ab --version)"
else
    echo "Installed successfully, but 'ab' is not in PATH. Ensure ~/.local/bin is in your PATH."
fi
