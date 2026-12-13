"""Print a Markdown summary for an evaluation report and optional baseline."""
import argparse
import json
from pathlib import Path
import re

STATUSES = ("passed", "failed", "error")


def case_rows(report):
    results = report.get("results")
    if not isinstance(results, list):
        return {}
    return {
        row["id"]: row for row in results
        if isinstance(row, dict) and isinstance(row.get("id"), str)
        and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", row["id"])
        and row.get("status") in STATUSES
    }


def markdown(report, baseline=None):
    rows = case_rows(report)
    heading = "## Paco persona evaluation"
    if not rows:
        return f"{heading}\n\nNo case results were recorded.\n"

    lines = [heading, ""]
    counts = {status: sum(row["status"] == status for row in rows.values()) for status in STATUSES}
    lines.append(f"{counts['passed']} passed, {counts['failed']} failed, {counts['error']} errors.")
    if baseline is not None and any(report.get(k) != baseline.get(k) for k in ("provider", "model", "judge_model")):
        lines.extend(("", "Baseline comparison skipped because it used a different provider, model or judge."))
        baseline = None
    prior = case_rows(baseline) if baseline is not None else {}
    lines.append("")
    if baseline is None:
        lines.extend(("| Case | Result | Criteria met |", "| --- | --- | ---: |"))
    else:
        lines.extend(("| Case | Result | Criteria met | Baseline | Comparison |", "| --- | --- | ---: | --- | --- |"))
    for case_id, row in rows.items():
        state = row["status"]
        checks = row.get("checks")
        score = "—"
        if isinstance(checks, list) and checks:
            met = sum(isinstance(check, dict) and check.get("met") is True for check in checks)
            score = f"{met}/{len(checks)}"
        line = f"| {case_id} | {state} | {score} |"
        if baseline is not None:
            previous = prior.get(case_id, {}).get("status")
            comparison = "new" if previous is None else "unchanged" if previous == state else "changed"
            line += f" {previous or '—'} | {comparison} |"
        lines.append(line)
    return "\n".join(lines) + "\n"


def load_report(path):
    candidates = [path] if path.is_file() else sorted(path.glob("*.json"))
    if not candidates:
        return None
    data = json.loads(candidates[-1].read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("evaluation report must be a JSON object")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="report JSON or directory containing timestamped reports")
    parser.add_argument("--baseline", type=Path, help="earlier report JSON or its artifact directory")
    args = parser.parse_args()
    report = load_report(args.report) or {}
    try:
        baseline = load_report(args.baseline) if args.baseline else None
    except (OSError, ValueError):
        baseline = None
    print(markdown(report, baseline), end="")
    if args.baseline and baseline is None:
        print("\nBaseline report unavailable. The table shows the current run.")


if __name__ == "__main__":
    main()
