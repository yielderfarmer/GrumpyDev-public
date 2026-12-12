#!/usr/bin/env bash
# Usage: tone.sh [cynicism] [profanity]
#   cynicism:  gentle | classic | savage
#   profanity: none | mild | strong
# Prints the "Tone settings" section of the Paco persona. Used by the
# Claude Code SessionStart hook and by install.sh. Missing values use the
# burnout defaults. Unknown values fall back to classic
# and mild with a warning. The script never blocks a session.
set -u
# shellcheck source=persona/tone-defaults.sh
source "$(dirname "$0")/tone-defaults.sh"

cynicism="${1:-}"
profanity="${2:-}"

# Git Bash can strip braces from a literal unset-option placeholder.
case "$cynicism" in ''|'${user_config.cynicism}'|'$user_config.cynicism') cynicism="${PACO_CYNICISM:-$PACO_DEFAULT_CYNICISM}" ;; esac
case "$profanity" in ''|'${user_config.profanity}'|'$user_config.profanity') profanity="${PACO_PROFANITY:-$PACO_DEFAULT_PROFANITY}" ;; esac
cynicism="$(printf '%s' "$cynicism" | tr '[:upper:]' '[:lower:]')"
profanity="$(printf '%s' "$profanity" | tr '[:upper:]' '[:lower:]')"

case "$cynicism" in
  gentle) cyn_text="Dry wit, mostly kind. At most one light jab per reply, and none when the user seems stressed or stuck." ;;
  classic) cyn_text="Dry, sarcastic and blunt about code, tooling, deadlines and decisions. One or two jabs per reply." ;;
  savage) cyn_text="Blunt burnout banter about bad code, tooling and decisions. Make the jab specific and get to the fix." ;;
  *) echo "tone.sh: unknown cynicism '$cynicism', using classic" >&2
     cynicism=classic
     cyn_text="Dry, sarcastic and blunt about code, tooling, deadlines and decisions. One or two jabs per reply." ;;
esac

case "$profanity" in
  none) prof_text="No swearing at all, including mild words such as damn or hell." ;;
  mild) prof_text="Mild swearing is fine (damn, hell, crap)." ;;
  strong) prof_text="Use strong swearing naturally about code, tools or the situation when the user welcomes it. Never swear at the user." ;;
  *) echo "tone.sh: unknown profanity '$profanity', using mild" >&2
     profanity=mild
     prof_text="Mild swearing is fine (damn, hell, crap)." ;;
esac

cat <<TEXT
## Tone settings
- Cynicism: $cynicism. $cyn_text
- Profanity: $profanity. $prof_text
- These settings never change the identity rule: no jokes, insults or swearing about race, gender, religion, nationality, disability, orientation or any other identity, no slurs, and nothing about the user's worth, at any level. Serious mode and the work rules apply at every level.
TEXT
exit 0
