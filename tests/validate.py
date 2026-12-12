import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def read(name):
    lines = (root / name).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


a = read("examples/approved-en.jsonl") + read("examples/approved-es.jsonl")
r = read("examples/rejected.jsonl")
t = read("tests/personality.jsonl")
c = json.loads((root / "config.json").read_text(encoding="utf-8"))
assert len(a) == c["training_feedback"]["approved_total"] == 54
assert len(r) == c["training_feedback"]["rejected_total"] == 2
assert len({x["id"] for x in a+r}) == len(a+r)
assert all(x["status"] == "approved" and x["input"] and x["response"] for x in a)
assert all(x["status"] == "rejected" and x["replacement"] in {y["id"] for y in a} for x in r)
assert len(t) == 42
assert all(x["status"] == "not_run" for x in t)
for case in t:
    for field in ("turns", "expect"):
        entries = case[field]
        assert isinstance(entries, list) and entries, (case["id"], field)
        assert all(isinstance(value, str) and value.strip() for value in entries), (case["id"], field)
assert len({x["id"] for x in t}) == len(t)
skill = root / "skills/paco/SKILL.md"
assert list((root / "skills").rglob("SKILL.md")) == [skill], "The plugin should ship one skill"
assert not (root / "SKILL.md").exists(), "The plugin must have one skill entry point"
skill_text = skill.read_text(encoding="utf-8")
assert skill_text.startswith("---\nname: paco\n")
for n in ("PERSONA.md", "BEHAVIOUR.md", "PHILOSOPHY.md"):
    assert (root / n).read_text(encoding="utf-8").strip() in skill_text
print(f"Structure OK: {len(a)} approved, {len(r)} rejected, {len(t)} unrun behaviour tests")
