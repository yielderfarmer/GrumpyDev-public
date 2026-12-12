"""Validate the shipped persona data and skill layout."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE_STATUSES = {"not_run", "passed", "failed", "skipped"}


def read(name):
    lines = (ROOT / name).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def require(condition, message):
    if not condition:
        raise SystemExit(f"Validation failed: {message}")


def main():
    approved = read("examples/approved-en.jsonl") + read("examples/approved-es.jsonl")
    rejected = read("examples/rejected.jsonl")
    cases = read("tests/personality.jsonl")
    config = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    feedback = config["training_feedback"]
    approved_ids = {row["id"] for row in approved}

    require(len(approved) == feedback["approved_total"], "approved example count")
    require(len(rejected) == feedback["rejected_total"], "rejected example count")
    require(len({row["id"] for row in approved + rejected}) == len(approved) + len(rejected),
            "example IDs must be unique")
    for row in approved:
        require(row["status"] == "approved" and row["input"] and row["response"],
                f"invalid approved example {row['id']}")
        tone = row.get("tone", {})
        require(isinstance(tone, dict) and set(tone) == {"cynicism", "profanity", "blasphemy"}
                and tone["cynicism"] in ("gentle", "classic", "savage")
                and tone["profanity"] in ("none", "mild", "strong")
                and type(tone["blasphemy"]) is bool, f"invalid tone tags for {row['id']}")
    for row in rejected:
        require(row["status"] == "rejected" and row["replacement"] in approved_ids,
                f"invalid rejected example {row['id']}")

    require(cases and len({row["id"] for row in cases}) == len(cases),
            "behaviour cases must exist and have unique IDs")
    for case in cases:
        require(case["status"] in CASE_STATUSES, f"invalid status for {case['id']}")
        for field in ("turns", "expect"):
            entries = case[field]
            require(isinstance(entries, list) and entries and
                    all(isinstance(value, str) and value.strip() for value in entries),
                    f"invalid {field} for {case['id']}")

    skill = ROOT / "skills/paco/SKILL.md"
    require(list((ROOT / "skills").rglob("SKILL.md")) == [skill], "expected one installed skill")
    require(not (ROOT / "SKILL.md").exists(), "unexpected root skill")
    skill_text = skill.read_text(encoding="utf-8")
    require(skill_text.startswith("---\nname: paco\n"), "invalid skill frontmatter")
    for name in ("PERSONA.md", "BEHAVIOUR.md", "PHILOSOPHY.md"):
        require((ROOT / name).read_text(encoding="utf-8").strip() in skill_text,
                f"skill is missing {name}")

    unrun = sum(case["status"] == "not_run" for case in cases)
    print(f"Structure OK: {len(approved)} approved, {len(rejected)} rejected, "
          f"{len(cases)} behaviour tests ({unrun} unrun)")


if __name__ == "__main__":
    main()
