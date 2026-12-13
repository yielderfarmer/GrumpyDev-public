#!/usr/bin/env bash
# Claude Code status line command. Claude Code sends session JSON on stdin
# and sets COLUMNS; this script ignores the JSON and prints the pet.
cat >/dev/null
DIR="$(cd "$(dirname "$0")" && pwd)"
for py in python3 python; do
  candidate="$(command -v "$py")" || continue
  # WindowsApps can advertise a Store alias even when Python is missing.
  case "$candidate" in */[Ww]indows[Aa]pps/*) continue ;; esac
  if "$candidate" -c "" </dev/null >/dev/null 2>&1; then
    exec "$candidate" "$DIR/paco.py" --statusline
  fi
done
exit 0
