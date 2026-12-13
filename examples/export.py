
"""Export approved dialogue examples compatible with a Paco tone."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LEVELS = {"cynicism": ("gentle", "classic", "savage"), "profanity": ("none", "mild", "strong")}
LANGUAGES = {"en": "approved-en.jsonl", "es-ES": "approved-es.jsonl"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", choices=LANGUAGES)
    for field, levels in LEVELS.items():
        parser.add_argument(f"--{field}", choices=levels, default=levels[-1])
    parser.add_argument("--no-blasphemy", action="store_true")
    args = parser.parse_args()
    files = [LANGUAGES[args.language]] if args.language else LANGUAGES.values()
    for file in files:
        for line in (ROOT / file).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if row["status"] != "approved":
                continue
            tone = row["tone"]
            if args.no_blasphemy and tone["blasphemy"]:
                continue
            if all(levels.index(tone[key]) <= levels.index(getattr(args, key)) for key, levels in LEVELS.items()):
                print(line)


if __name__ == "__main__":
    main()
