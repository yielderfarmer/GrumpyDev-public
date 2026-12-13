#!/usr/bin/env bash
set -eu
root="$(cd "$(dirname "$0")/.." && pwd)"
if command -v cygpath >/dev/null 2>&1; then
  HOME="$(cygpath -aw "$HOME")"
  export HOME
  if [ -n "${CODEX_HOME:-}" ]; then
    CODEX_HOME="$(cygpath -aw "$CODEX_HOME")"
    export CODEX_HOME
  fi
  if [ -n "${PACO_MOOD_FILE:-}" ]; then
    # Keep an already-native path, even if it is unwritable.
    case "$PACO_MOOD_FILE" in
      //*) ;;
      /*) PACO_MOOD_FILE="$(cygpath -aw "$PACO_MOOD_FILE" 2>/dev/null)" || exit 0 ;;
    esac
    export PACO_MOOD_FILE
  fi
fi
for py in python3 python; do
  while IFS= read -r candidate; do
    case "$candidate" in */[Ww]indows[Aa]pps/*) continue ;; esac
    if "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 11))' </dev/null >/dev/null 2>&1; then
      exec "$candidate" -X utf8 "$root/paco_cli.py" "$@"
    fi
  done < <(type -aP "$py")
done
printf 'Paco requires Python 3.11 or later.\n' >&2
exit 1
