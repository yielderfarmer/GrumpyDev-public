#!/usr/bin/env bash
# Install the Paco persona as global rules for Codex and Antigravity.
#
#   ./install.sh                                  install or update
#   ./install.sh --cynicism savage --profanity none
#   ./install.sh --uninstall                      remove the Paco block
#
# --cynicism: gentle | classic | savage (default)
# --profanity: none | mild | strong (default)
# PACO_CYNICISM and PACO_PROFANITY set the same options.
#
# The persona is written between marker comments, so re-running replaces
# the block in place instead of appending a second copy. Any other content
# in the target files is left untouched.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$HERE/AGENTS.md"
START="<!-- paco-dev:start -->"
END="<!-- paco-dev:end -->"
CODEX_DIR="${CODEX_HOME:-$HOME/.codex}"
GEMINI_DIR="$HOME/.gemini"
if command -v cygpath >/dev/null 2>&1; then
  CODEX_DIR="$(cygpath -u "$CODEX_DIR")"
fi
CYNICISM="${PACO_CYNICISM:-savage}"
PROFANITY="${PACO_PROFANITY:-strong}"
UNINSTALL=0

usage() { sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; }

while [ $# -gt 0 ]; do
  case "$1" in
    --cynicism) [ $# -ge 2 ] || { usage >&2; exit 2; }; CYNICISM="$2"; shift 2 ;;
    --cynicism=*) CYNICISM="${1#*=}"; shift ;;
    --profanity) [ $# -ge 2 ] || { usage >&2; exit 2; }; PROFANITY="$2"; shift 2 ;;
    --profanity=*) PROFANITY="${1#*=}"; shift ;;
    --uninstall) UNINSTALL=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "install.sh: unknown option '$1'" >&2; usage >&2; exit 2 ;;
  esac
done

case "$CYNICISM" in gentle|classic|savage) ;; *) echo "install.sh: --cynicism must be gentle, classic or savage" >&2; exit 2 ;; esac
case "$PROFANITY" in none|mild|strong) ;; *) echo "install.sh: --profanity must be none, mild or strong" >&2; exit 2 ;; esac

# Print the file with any existing Paco block removed.
strip_block() {
  awk -v s="$START" -v e="$END" '
    $0 == s { skip = 1; next }
    $0 == e { skip = 0; next }
    !skip
  ' "$1"
}

install_block() {
  local target="$1" tmp
  if [ -f "$target" ] && strip_block "$target" | grep -qx "# Paco"; then
    echo "warning: $target has an unmarked '# Paco' section from an older install.sh; remove it by hand to avoid loading Paco twice." >&2
  fi
  mkdir -p "$(dirname "$target")"
  tmp="$(mktemp)"
  if [ -f "$target" ]; then
    # Drop trailing blank lines so repeated runs do not grow the file.
    strip_block "$target" | awk 'NF { for (; n > 0; n--) print ""; print; next } { n++ }' > "$tmp"
    [ -s "$tmp" ] && printf '\n' >> "$tmp"
  fi
  {
    printf '%s\n' "$START"
    cat "$SRC"
    printf '\n'
    bash "$HERE/persona/tone.sh" "$CYNICISM" "$PROFANITY"
    printf '%s\n' "$END"
  } >> "$tmp"
  if [ -f "$target" ] && cmp -s "$tmp" "$target"; then
    echo "unchanged $target"
  else
    cat "$tmp" > "$target"
    echo "updated $target"
  fi
  rm -f "$tmp"
}

uninstall_block() {
  local target="$1" tmp
  [ -f "$target" ] || return 0
  grep -qxF "$START" "$target" || return 0
  tmp="$(mktemp)"
  strip_block "$target" | awk 'NF { for (; n > 0; n--) print ""; print; next } { n++ }' > "$tmp"
  cat "$tmp" > "$target"
  rm -f "$tmp"
  echo "removed Paco from $target"
}

if [ "$UNINSTALL" = 1 ]; then
  uninstall_block "$CODEX_DIR/AGENTS.md"
  uninstall_block "$GEMINI_DIR/GEMINI.md"
  exit 0
fi

install_block "$CODEX_DIR/AGENTS.md"
install_block "$GEMINI_DIR/GEMINI.md"

if [ -s "$CODEX_DIR/AGENTS.override.md" ]; then
  echo "warning: $CODEX_DIR/AGENTS.override.md exists; Codex reads it instead of AGENTS.md, so Paco will not load." >&2
fi

mkdir -p "$HOME/.paco"
[ -f "$HOME/.paco/mood" ] || echo idle > "$HOME/.paco/mood"
echo "Done. Pet: python3 $HERE/pet/paco.py"
