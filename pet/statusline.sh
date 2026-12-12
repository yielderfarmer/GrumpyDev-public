#!/usr/bin/env bash
# Claude Code status line command. Claude Code sends session JSON on stdin
# and sets COLUMNS; this script ignores the JSON and prints the pet.
cat >/dev/null
DIR="$(cd "$(dirname "$0")" && pwd)"
# Windows installs usually have python but no python3.
PY="$(command -v python3 || command -v python)" || exit 0
exec "$PY" "$DIR/paco.py" --statusline
