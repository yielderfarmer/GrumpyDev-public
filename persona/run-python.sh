
#!/usr/bin/env bash
set -eu
root="$(cd "$(dirname "$0")/.." && pwd)"
if command -v cygpath >/dev/null 2>&1; then
  export HOME="$(cygpath -aw "$HOME")"
  if [ -n "${CODEX_HOME:-}" ]; then export CODEX_HOME="$(cygpath -aw "$CODEX_HOME")"; fi
  if [ -n "${PACO_MOOD_FILE:-}" ]; then export PACO_MOOD_FILE="$(cygpath -aw "$PACO_MOOD_FILE")"; fi
fi
for py in python3 python; do
  candidate="$(command -v "$py")" || continue
  case "$candidate" in */[Ww]indows[Aa]pps/*) continue ;; esac
  if "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 11))' </dev/null >/dev/null 2>&1; then
    exec "$candidate" -X utf8 "$root/paco_cli.py" "$@"
  fi
done
printf 'Paco requires Python 3.11 or later.\n' >&2
exit 1
