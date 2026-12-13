
"""Install Paco and manage its terminal pet without a shell."""
import argparse
import json
import os
from pathlib import Path
import stat
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
START = b"<!-- paco-dev:start -->"
END = b"<!-- paco-dev:end -->"
TONE = {
    "cynicism": {
        "gentle": ("Dry wit, mostly kind. At most one light jab per reply, "
                   "and none when the user seems stressed or stuck."),
        "classic": "Dry, sarcastic and blunt about code, tooling, deadlines and decisions. One or two jabs per reply.",
        "savage": ("Blunt burnout banter about bad code, tooling and decisions. "
                   "Make the jab specific and get to the fix."),
    },
    "profanity": {
        "none": "No swearing at all, including mild words such as damn or hell.",
        "mild": "Mild swearing is fine (damn, hell, crap).",
        "strong": ("Use strong swearing naturally about code, tools or the situation "
                   "when the user welcomes it. Never swear at the user."),
    },
}
MOODS = ("idle", "typing", "smug", "angry", "sleeping")


def tone_default(key):
    return os.environ.get(f"PACO_{key.upper()}") or CONFIG["tone_defaults"][key]


def tone_text(cynicism, profanity):
    return (
        "## Tone settings\n"
        f"- Cynicism: {cynicism}. {TONE['cynicism'][cynicism]}\n"
        f"- Profanity: {profanity}. {TONE['profanity'][profanity]}\n"
        "- These settings never change the identity rule: no jokes, insults or swearing about race, gender, "
        "religion, nationality, disability, orientation or any other identity, no slurs, and nothing about the "
        "user's worth, at any level. Serious mode and the work rules apply at every level.\n"
    )


def hook_tone(cynicism, profanity):
    resolved = []
    for key, value, fallback in (("cynicism", cynicism, "classic"), ("profanity", profanity, "mild")):
        if value in ("", f"${{user_config.{key}}}", f"$user_config.{key}"):
            value = tone_default(key)
        value = value.lower()
        if value not in TONE[key]:
            print(f"paco: unknown {key}, using {fallback}", file=sys.stderr)
            value = fallback
        resolved.append(value)
    print(tone_text(*resolved), end="")


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else None
    file = tempfile.NamedTemporaryFile(dir=path.parent, prefix=".paco-", delete=False)
    tmp = Path(file.name)
    try:
        with file:
            file.write(data)
        if mode is not None:
            tmp.chmod(mode)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def without_block(path, original):
    """Remove a single complete managed block while keeping all other bytes."""
    before, after = [], []
    section = before
    for line in original.splitlines(keepends=True):
        marker = line.rstrip(b"\r\n")
        if marker == START and section is before:
            section = None
        elif marker == END and section is None:
            section = after
        elif marker in (START, END):
            raise ValueError(f"invalid Paco markers in {path}")
        elif section is not None:
            section.append(line)
    if section is None:
        raise ValueError(f"invalid Paco markers in {path}")
    return b"".join(before + after)


def install(args, home):
    codex = Path(os.environ.get("CODEX_HOME") or home / ".codex")
    paths = [(codex / "AGENTS.md").resolve(), (home / ".gemini" / "GEMINI.md").resolve()]
    edits = []
    for path in dict.fromkeys(paths):
        original = path.read_bytes() if path.exists() else b""
        bom = b"\xef\xbb\xbf" if original.startswith(b"\xef\xbb\xbf") else b""
        rest = without_block(path, original[len(bom):])
        data = bom + rest
        if not args.uninstall:
            eol = b"\r\n" if b"\r\n" in original else b"\n"
            if rest and not rest.endswith(b"\n"):
                data += eol
            if b"# Paco" in rest.splitlines():
                print(f"warning: {path} has an unmarked '# Paco' section from an older install.sh.", file=sys.stderr)
            source = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
            block = b"\n".join((START, source.encode(), tone_text(args.cynicism, args.profanity).encode() + END, b""))
            data += block.replace(b"\n", eol)
        edits.append((path, original, data))

    for path, original, data in edits:
        if data != original:
            atomic_write(path, data)
            print(f"updated {path}")
    if not args.uninstall:
        override = codex / "AGENTS.override.md"
        if override.is_file() and override.stat().st_size:
            print(f"warning: {override} exists; Codex reads it instead of AGENTS.md.", file=sys.stderr)
        mood = home / ".paco" / "mood"
        mood.parent.mkdir(parents=True, exist_ok=True)
        try:
            with mood.open("xb") as file:
                file.write(b"idle\n")
        except FileExistsError:
            pass
        print("Done. Pet: python pet/paco.py")


def set_name(home, parts):
    path = home / ".paco" / "name"
    name = " ".join(parts)
    if any(not char.isprintable() for char in name):
        raise ValueError("control or non-printing characters are not allowed in names")
    name = name.strip()
    if len(name) > 80:
        raise ValueError("names must be at most 80 characters")
    if name:
        atomic_write(path, (name + "\n").encode())
        print(f"Name set to {name}")
    else:
        path.unlink(missing_ok=True)
        print("Name reset to Paco")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    installer = commands.add_parser("install", help="install or uninstall the persistent Paco instructions")
    installer.add_argument("--uninstall", action="store_true")
    for key, options in TONE.items():
        installer.add_argument(f"--{key}", choices=options, default=tone_default(key))
    commands.add_parser("mood").add_argument("mood", metavar="{" + ",".join(MOODS) + "}", nargs="?", default="idle")
    tone = commands.add_parser("tone")
    tone.add_argument("--plugin-options", action="store_true")
    tone.add_argument("cynicism", nargs="?", default="")
    tone.add_argument("profanity", nargs="?", default="")
    commands.add_parser("name").add_argument("parts", nargs="*")
    args = parser.parse_args()
    home = Path(os.environ.get("HOME") or Path.home())
    try:
        if args.command == "install":
            for key, options in TONE.items():
                if getattr(args, key) not in options:
                    installer.error(f"--{key} must be one of {', '.join(options)}")
            install(args, home)
        elif args.command == "mood":
            if args.mood not in MOODS:
                raise ValueError("unknown pet mood")
            path = Path(os.environ.get("PACO_MOOD_FILE") or home / ".paco" / "mood")
            try:
                atomic_write(path, (args.mood + "\n").encode())
            except OSError:
                # A non-writable mood file must never interrupt a Claude session.
                pass
        elif args.command == "tone":
            if args.plugin_options:
                hook_tone(os.environ.get("CLAUDE_PLUGIN_OPTION_CYNICISM", ""),
                          os.environ.get("CLAUDE_PLUGIN_OPTION_PROFANITY", ""))
            else:
                hook_tone(args.cynicism, args.profanity)
        else:
            set_name(home, args.parts)
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"paco: {error}\n")


if __name__ == "__main__":
    main()
