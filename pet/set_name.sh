#!/usr/bin/env bash
set -euo pipefail

file="$HOME/.paco/name"
name="$*"
if [[ "$name" =~ [[:cntrl:]] ]]; then
  printf 'set_name.sh: control characters are not allowed\n' >&2
  exit 1
fi
name="${name#"${name%%[![:space:]]*}"}"
name="${name%"${name##*[![:space:]]}"}"
if [ -z "$name" ]; then
  rm -f -- "$file"
  printf 'Name reset to Paco\n'
else
  dir="$(dirname "$file")"
  mkdir -p -- "$dir"
  tmp="$(mktemp "$dir/.name.XXXXXX")"
  trap 'rm -f -- "$tmp"' EXIT
  trap 'exit 130' INT
  trap 'exit 143' TERM
  printf '%s\n' "$name" > "$tmp"
  mv -f -- "$tmp" "$file"
  printf 'Name set to %s\n' "$name"
fi
