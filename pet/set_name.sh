#!/usr/bin/env bash
set -euo pipefail

file="$HOME/.paco/name"
if [ "$#" -eq 0 ] || [ -z "$*" ]; then
  rm -f -- "$file"
  printf 'Name reset to Paco\n'
else
  mkdir -p -- "$(dirname "$file")"
  printf '%s\n' "$*" > "$file"
  printf 'Name set to %s\n' "$*"
fi
