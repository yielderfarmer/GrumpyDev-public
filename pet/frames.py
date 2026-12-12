"""Frame data for the Paco pet.

Each mood maps to a list of (face, caption) frames. Frames cycle once per
FRAME_SECONDS. EARS is drawn above the face in multi-line mode only.
"""

DEFAULT_MOOD = "idle"
FRAME_SECONDS = 1.0
# The animated band (hooks/pet.tsx) redraws on its own timer, so it can run
# faster than the status line, which redraws only when Claude Code asks.
BAND_FRAME_SECONDS = 0.5
EARS = " /\\_/\\"

FRAMES = {
    # Three open-eye frames and one blink.
    "idle": [
        ("( o.o )", "ugh."),
        ("( o.o )", "ugh."),
        ("( o.o )", "ugh.."),
        ("( -.- )", "ugh."),
    ],
    "typing": [
        ("( >_<)~ ", "grinding."),
        ("( >_<)~~", "grinding.."),
        ("( >_<)~ ", "grinding..."),
    ],
    "angry": [
        ("(ò_ó)╯︵┻━┻", "tests red."),
        ("(ಠ益ಠ)", "tests red!!"),
    ],
    "smug": [
        ("(¬‿¬)", "obviously."),
        ("(¬‿¬)b", "obviously."),
        ("(-‿¬)b", "obviously."),
    ],
    "sleeping": [
        ("(-.-) z", "wake me later."),
        ("(-.-) zZ", "wake me later."),
        ("(-.-) zZz", "wake me later."),
    ],
}

MOODS = tuple(FRAMES)
