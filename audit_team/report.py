import json
from pathlib import Path

from . import pypi
from .tools import current_plan


def result(state: dict, project: str, models: dict, stats: dict, accepted: bool) -> dict:
    packages = {}
    for name, decision in current_plan(state).items():
        before = pypi.advisories(name, state["pins"][name])
        target = decision["target_version"]
        after = pypi.advisories(name, target) if target else []
        packages[name] = {
            "current_version": state["pins"][name],
            **decision,
            "vulnerabilities_now": len(before),
            "vulnerabilities_after": len(after),
            "advisories": [a["id"] for a in before],
        }
    return {
        "project": project,
        "python": state["python"],
        "models": models,
        "approved_by_reviewer": bool(state.get("approved")),
        "reviews": state.get("reviews", 0),
        "review_notes": state.get("review", "none"),
        "accepted_by_user": accepted,
        "summary": state.get("summary", ""),
        "not_audited": state["skipped"],
        "packages": packages,
        "stats": stats,
    }


def plan_table(data: dict) -> str:
    rows = [("Package", "Now", "Decision", "New", "Vulnerabilities")]
    for name, item in data["packages"].items():
        new = item["target_version"] if item["action"] == "upgrade" else "-"
        change = f"{item['vulnerabilities_now']} -> {item['vulnerabilities_after']}"
        rows.append((name, item["current_version"], item["action"], new, change))
    widths = [max(len(row[i]) for row in rows) for i in range(5)]
    return "\n".join("  ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip() for row in rows)


def markdown(data: dict) -> str:
    review = "approved by the reviewer" if data["approved_by_reviewer"] else "NOT approved by the reviewer"
    user = "accepted by the user" if data["accepted_by_user"] else "waiting for the user"
    lines = [
        f"# Dependency audit of {Path(data['project']).name}",
        "",
        f"Status: {review} after {data['reviews']} review(s), {user}.",
        "",
        data["summary"],
        "",
        "| Package | Now | Decision | New version | Known vulnerabilities |",
        "|---|---|---|---|---|",
    ]
    for name, item in data["packages"].items():
        new = item["target_version"] if item["action"] == "upgrade" else "-"
        change = f"{item['vulnerabilities_now']} -> {item['vulnerabilities_after']}"
        lines.append(f"| {name} | {item['current_version']} | {item['action']} | {new} | {change} |")
    for name, item in data["packages"].items():
        lines += ["", f"## {name}", "", item["reason"], "", f"Code changes: {item['code_changes']}"]
        if item["advisories"]:
            shown, rest = item["advisories"][:5], len(item["advisories"]) - 5
            lines += ["", f"Advisories: {', '.join(shown)}" + (f" and {rest} more" if rest > 0 else "")]
    if not data["approved_by_reviewer"]:
        lines += ["", "## Open problems from the review", "", data["review_notes"]]
    if data["not_audited"]:
        lines += ["", f"Not audited because the version is not pinned: {', '.join(data['not_audited'])}"]
    return "\n".join(lines) + "\n"


def save(data: dict, out: Path):
    (out / "report.md").write_text(markdown(data), encoding="utf-8")
    (out / "result.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
