#!/usr/bin/env python3
"""Paco, an ASCII terminal pet whose face follows ~/.paco/mood.

Usage:
  paco.py               animate in the current terminal (Ctrl+C to quit)
  paco.py --once        print the current frame (ears, face, caption)
  paco.py --statusline  print a frame sized for the Claude Code status line

Environment:
  PACO_NAME             name in the idle caption (default ~/.paco/name or Paco)
  PACO_MOOD_FILE        mood file path (default ~/.paco/mood)
  PACO_SLEEP_AFTER      seconds without a mood change before Paco sleeps
                        (default 300, 0 disables)
  PACO_STATUSLINE       "multi" for a three-line status line, else one line
  COLUMNS               terminal width, set by Claude Code for status lines
"""
import math
import os
import sys
import time
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frames import DEFAULT_MOOD, EARS, FRAME_SECONDS, FRAMES  # noqa: E402

DEFAULT_SLEEP_AFTER = 300
DEFAULT_COLUMNS = 80
# Claude Code adds spacing on both sides of the status line; output wider
# than COLUMNS - 4 is cut off with an ellipsis.
STATUSLINE_MARGIN = 4


def paco_path(filename):
    # Git Bash and Windows Python can resolve the user's home differently.
    home = os.environ.get("HOME") or os.path.expanduser("~")
    return os.path.join(home, ".paco", filename)


def name():
    override = os.environ.get("PACO_NAME", "").strip()
    if override and override.isprintable():
        return override
    try:
        with open(paco_path("name"), encoding="utf-8") as file:
            saved = file.read(256).strip()
    except (OSError, UnicodeError):
        return "Paco"
    return saved if saved and saved.isprintable() else "Paco"


def mood_path():
    if os.environ.get("PACO_MOOD_FILE"):
        return os.environ["PACO_MOOD_FILE"]
    return paco_path("mood")


def sleep_after():
    try:
        seconds = float(os.environ.get("PACO_SLEEP_AFTER", DEFAULT_SLEEP_AFTER))
    except ValueError:
        return float(DEFAULT_SLEEP_AFTER)
    return max(0.0, seconds) if math.isfinite(seconds) else float(DEFAULT_SLEEP_AFTER)


def read_mood(path=None, now=None, idle_limit=None):
    """Return the mood to display.

    Falls back to DEFAULT_MOOD when the file is missing, unreadable or holds
    an unknown value. Returns "sleeping" when the file has not changed for
    idle_limit seconds.
    """
    path = path or mood_path()
    now = time.time() if now is None else now
    idle_limit = sleep_after() if idle_limit is None else idle_limit
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            raw = f.read(64)
        mtime = os.stat(path).st_mtime
    except (OSError, ValueError):
        return DEFAULT_MOOD
    mood = raw.strip().lower()
    if mood not in FRAMES:
        mood = DEFAULT_MOOD
    if idle_limit and now - mtime >= idle_limit:
        return "sleeping"
    return mood


def frame(mood, t):
    """Return the (face, caption) frame for mood at time t."""
    frames = FRAMES.get(mood) or FRAMES[DEFAULT_MOOD]
    return frames[int(t // FRAME_SECONDS) % len(frames)]


def char_width(ch):
    if unicodedata.category(ch) in ("Cf", "Mn", "Me"):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def display_width(text):
    return sum(char_width(ch) for ch in text)


def truncate(text, max_width):
    """Cut text to max_width terminal columns, ending with an ellipsis."""
    if max_width <= 0:
        return ""
    if display_width(text) <= max_width:
        return text
    out, used = [], 0
    for ch in text:
        w = char_width(ch)
        if used + w > max_width - 1:
            break
        out.append(ch)
        used += w
    return "".join(out).rstrip() + "…"


def columns():
    try:
        return int(os.environ.get("COLUMNS", DEFAULT_COLUMNS))
    except ValueError:
        return DEFAULT_COLUMNS


def render_statusline(mood, t, width, multi=False):
    """Return status line rows that fit in width terminal columns."""
    ears, face, caption = render_full(mood, t)
    max_width = width - STATUSLINE_MARGIN
    if multi:
        rows = [ears, face, caption]
    else:
        rows = [f"{face} {caption}"]
        # On very narrow terminals drop the caption before cutting the face.
        if display_width(rows[0]) > max_width:
            rows = [face]
    rows = (truncate(row, max_width) for row in rows)
    # Print nothing rather than a lone ellipsis.
    return [r for r in rows if r.strip() not in ("", "…")]


def render_full(mood, t):
    face, caption = frame(mood, t)
    if mood == DEFAULT_MOOD:
        caption = f"{name()}: {caption}"
    return [EARS, face, caption]


def main(argv):
    if "--statusline" in argv:
        multi = os.environ.get("PACO_STATUSLINE", "").lower() == "multi"
        rows = render_statusline(read_mood(), time.time(), columns(), multi)
        if rows:
            print("\n".join(rows))
        return 0
    if "--once" in argv:
        print("\n".join(render_full(read_mood(), time.time())))
        return 0
    try:
        while True:
            print("\033[2J\033[H" + "\n".join(render_full(read_mood(), time.time())), flush=True)
            time.sleep(FRAME_SECONDS / 2)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
