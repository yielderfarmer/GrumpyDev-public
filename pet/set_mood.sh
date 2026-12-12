#!/usr/bin/env bash
# Usage: set_mood.sh <idle|typing|angry|smug|sleeping>
# Writes the mood to $PACO_MOOD_FILE (default ~/.paco/mood). Used by the
# plugin hooks, so write failures exit 0 and never interrupt a session.
set -u
mood="${1:-idle}"
case "$mood" in
  idle|typing|angry|smug|sleeping) ;;
  *) echo "set_mood.sh: unknown mood '$mood'" >&2; exit 1 ;;
esac
file="${PACO_MOOD_FILE:-$HOME/.paco/mood}"
dir="$(dirname "$file")"
mkdir -p "$dir" 2>/dev/null || exit 0
tmp="$(mktemp "$dir/.mood.XXXXXX" 2>/dev/null)" || exit 0
if printf '%s\n' "$mood" > "$tmp"; then
  mv -f "$tmp" "$file" 2>/dev/null || rm -f "$tmp"
else
  rm -f "$tmp"
fi
exit 0
