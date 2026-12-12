#!/usr/bin/env bash
# Install the Paco persona as global rules for Codex and Antigravity.
#
#   ./install.sh                                  install or update
#   ./install.sh --cynicism savage --profanity none
#   ./install.sh --uninstall                      remove the Paco block
#
# --cynicism: gentle | classic | savage
# --profanity: none | mild | strong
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
# shellcheck source=persona/tone-defaults.sh
source "$HERE/persona/tone-defaults.sh"
CYNICISM="${PACO_CYNICISM:-$PACO_DEFAULT_CYNICISM}"
PROFANITY="${PACO_PROFANITY:-$PACO_DEFAULT_PROFANITY}"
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
    {
      marker = $0
      sub(/\r$/, "", marker)
      if (marker == s) {
        if (skip || found) { bad = 1; exit }
        skip = found = 1
      } else if (marker == e) {
        if (!skip) { bad = 1; exit }
        skip = 0
      } else if (!skip) {
        print
      }
    }
    END {
      if (skip || bad) {
        print "install.sh: invalid Paco markers in " FILENAME > "/dev/stderr"
        exit 1
      }
    }
  ' "$1"
}

resolve_target() {
  local target="$1" next count=0
  while [ -L "$target" ]; do
    count=$((count + 1))
    [ "$count" -le 40 ] || { echo "install.sh: too many symlinks for $1" >&2; return 1; }
    next="$(readlink "$target")" || return 1
    case "$next" in /*) target="$next" ;; *) target="$(dirname "$target")/$next" ;; esac
  done
  if [ -e "$target" ] && [ ! -f "$target" ]; then
    echo "install.sh: expected a regular file at $target" >&2
    return 1
  fi
  printf '%s\n' "$target"
}

# Each replacement uses a temp file on the same filesystem as its target.
rewrite_block() (
  local target="$1" tmp=""
  if [ "$UNINSTALL" = 1 ]; then
    [ -f "$target" ] || return 0
    awk -v s="$START" '{ sub(/\r$/, ""); if ($0 == s) found = 1 } END { exit !found }' "$target" || return 0
  fi
  mkdir -p "$(dirname "$target")"
  trap 'if [ -n "$tmp" ]; then rm -f -- "$tmp"; fi' EXIT
  trap 'exit 130' INT
  trap 'exit 143' TERM
  tmp="$(mktemp "$(dirname "$target")/.paco-install.XXXXXX")"
  if [ -f "$target" ]; then
    cp -p "$target" "$tmp"
    strip_block "$target" | awk 'NF { for (; n > 0; n--) print ""; print; next } { n++ }' > "$tmp"
  fi
  if [ "$UNINSTALL" = 0 ]; then
    if grep -qx '# Paco' "$tmp"; then
      echo "warning: $target has an unmarked '# Paco' section from an older install.sh." >&2
    fi
    {
      if [ -s "$tmp" ]; then printf '\n'; fi
      printf '%s\n' "$START"
      cat "$SRC"
      printf '\n'
      bash "$HERE/persona/tone.sh" "$CYNICISM" "$PROFANITY"
      printf '%s\n' "$END"
    } >> "$tmp"
  fi
  if [ -f "$target" ] && cmp -s "$tmp" "$target"; then
    echo "unchanged $target"
  else
    mv -f -- "$tmp" "$target"
    tmp=""
    echo "updated $target"
  fi
)

codex_target="$(resolve_target "$CODEX_DIR/AGENTS.md")"
gemini_target="$(resolve_target "$GEMINI_DIR/GEMINI.md")"
for target in "$codex_target" "$gemini_target"; do
  if [ -f "$target" ]; then strip_block "$target" >/dev/null; fi
done
rewrite_block "$codex_target"
rewrite_block "$gemini_target"

if [ "$UNINSTALL" = 1 ]; then exit 0; fi

if [ -s "$CODEX_DIR/AGENTS.override.md" ]; then
  echo "warning: $CODEX_DIR/AGENTS.override.md exists; Codex reads it instead of AGENTS.md, so Paco will not load." >&2
fi

mkdir -p "$HOME/.paco"
[ -f "$HOME/.paco/mood" ] || echo idle > "$HOME/.paco/mood"
echo "Done. Pet: python3 $HERE/pet/paco.py"
