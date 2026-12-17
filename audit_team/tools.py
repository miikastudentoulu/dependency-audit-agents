import re
from pathlib import Path

from google.adk.tools import ToolContext
from packaging.utils import canonicalize_name
from packaging.version import Version

from . import pypi
from .project import source_files

MAX_ADVISORIES = 6
MAX_MATCHES = 40
MAX_LINES = 300
MAX_REVIEWS = 3


def _split(pin: str) -> tuple[str, str]:
    name, separator, version = pin.partition("==")
    if not separator:
        raise ValueError(f"'{pin}' is not in the form name==version")
    return canonicalize_name(name.strip(), validate=True), str(Version(version.strip()))


def _per_package(items: list[str], lookup) -> dict:
    results = {}
    if isinstance(items, str):
        items = re.findall(r"[^\s,\[\]\"']+", items)
    for item in items:
        try:
            results[item] = lookup(item)
        except Exception as error:
            results[item] = {"error": str(error)}
    return results


def _as_text(value) -> str:
    return "; ".join(str(item) for item in value) if isinstance(value, list) else str(value).strip()


def current_plan(state) -> dict[str, dict]:
    plan = {name: state.get(f"decision:{name}") for name in state["pins"]}
    return {name: decision for name, decision in plan.items() if decision}


def planned_pins(state) -> dict[str, str]:
    return {
        name: decision["target_version"]
        for name, decision in current_plan(state).items()
        if decision["action"] != "remove"
    }


def read_requirements(tool_context: ToolContext) -> dict:
    """Returns the pinned packages of the audited project and its Python version."""
    state = tool_context.state
    return {
        "python_version": state["python"],
        "pinned": [f"{name}=={version}" for name, version in state["pins"].items()],
        "not_pinned_and_not_audited": state["skipped"],
    }


def check_vulnerabilities(pins: list[str], tool_context: ToolContext) -> dict:
    """Looks up the known vulnerabilities of exact package versions in the PyPI advisory data.

    Args:
        pins: Package versions to check, each written as name==version, for example ["flask==2.2.2"].
    """

    python = tool_context.state["python"]

    def lookup(pin: str) -> dict:
        name, version = _split(pin)
        found = pypi.advisories(name, version)
        return {
            "known_vulnerabilities": len(found),
            "lowest_safe_version": pypi.lowest_safe_version(name, version, python),
            "examples": found[:MAX_ADVISORIES],
        }

    return _per_package(pins, lookup)


def list_versions(packages: list[str], tool_context: ToolContext) -> dict:
    """Lists the upgrade options and release dates of packages that are pinned in the project.

    Args:
        packages: Package names, for example ["flask", "jinja2"].
    """
    pins, python = tool_context.state["pins"], tool_context.state["python"]

    def lookup(package: str) -> dict:
        name = canonicalize_name(package.partition("==")[0].strip(), validate=True)
        if name not in pins:
            raise ValueError(f"{name} is not pinned in the project")
        current = Version(pins[name])
        newer = [v for v in pypi.stable_versions(name, python) if v > current]
        same_major = [v for v in newer if v.major == current.major]
        latest = newer[-1] if newer else current
        return {
            "current": str(current),
            "current_released": pypi.release_date(name, current),
            "newest_with_same_major": str(same_major[-1]) if same_major else str(current),
            "latest": str(latest),
            "latest_released": pypi.release_date(name, latest),
            "major_versions_behind": latest.major - current.major,
            "newer_versions": [str(v) for v in newer[-12:]],
        }

    return _per_package(packages, lookup)


def search_code(text: str, tool_context: ToolContext) -> dict:
    """Finds the lines in the project's Python files that contain a text, for example an import name.

    Args:
        text: Plain text to search for. Upper and lower case count as the same.
    """
    if not text.strip():
        return {"error": "text is empty"}
    root = Path(tool_context.state["project"])
    matches = [
        f"{path.relative_to(root).as_posix()}:{number}: {line.strip()[:200]}"
        for path in source_files(root)
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1)
        if text.lower() in line.lower()
    ]
    return {"matches": matches[:MAX_MATCHES], "total": len(matches)}


def list_files(tool_context: ToolContext) -> dict:
    """Lists the Python files of the audited project."""
    root = Path(tool_context.state["project"])
    return {"files": [path.relative_to(root).as_posix() for path in source_files(root)]}


def read_file(path: str, tool_context: ToolContext) -> dict:
    """Reads one Python file of the audited project with line numbers.

    Args:
        path: File path exactly as list_files returns it.
    """
    root = Path(tool_context.state["project"])
    allowed = {file.relative_to(root).as_posix(): file for file in source_files(root)}
    if path not in allowed:
        return {"error": f"{path} is not one of the project's Python files", "files": list(allowed)}
    lines = allowed[path].read_text(encoding="utf-8", errors="replace").splitlines()
    numbered = [f"{number}: {line}" for number, line in enumerate(lines[:MAX_LINES], 1)]
    return {"path": path, "content": "\n".join(numbered), "lines_left_out": max(0, len(lines) - MAX_LINES)}


def set_decision(
    package: str, action: str, target_version: str, reason: str, code_changes: str, tool_context: ToolContext
) -> dict:
    """Saves the decision for one package. Invalid decisions are refused with the reason.

    Args:
        package: Package name from the requirements.
        action: One of upgrade, keep or remove.
        target_version: Version after the change. For keep it is the current version and for remove an empty text.
        reason: One or two sentences that explain the decision.
        code_changes: What has to change in the code, with file and line, or "none".
    """
    state = tool_context.state
    name, action = canonicalize_name(package.partition("==")[0].strip()), action.strip().lower()
    if name not in state["pins"]:
        return {"error": f"{name} is not in the requirements", "packages": list(state["pins"])}
    if action not in ("upgrade", "keep", "remove"):
        return {"error": "action must be upgrade, keep or remove"}
    if not str(reason).strip():
        return {"error": "reason is missing"}

    current, python = state["pins"][name], state["python"]
    target = ""
    if action != "remove":
        target = current if action == "keep" else str(Version(target_version.strip().lstrip("=v")))
        if action == "upgrade":
            if Version(target) <= Version(current):
                return {"error": f"{target} is not newer than the current version {current}"}
            if Version(target) not in pypi.stable_versions(name, python):
                return {"error": f"{name} {target} is not a stable PyPI release that installs on Python {python}"}
        found = pypi.advisories(name, target)
        safe = pypi.lowest_safe_version(name, target, python)
        if safe:
            return {"error": f"{name} {target} has known vulnerabilities ({len(found)}). The lowest safe version is {safe}."}

    state[f"decision:{name}"] = {
        "action": action,
        "target_version": target,
        "reason": str(reason).strip(),
        "code_changes": _as_text(code_changes) or "none",
    }
    state["approved"] = False
    state["report_saved"] = False
    return {"status": "saved", "package": name, "action": action, "target_version": target}


def read_plan(tool_context: ToolContext) -> dict:
    """Returns the current upgrade plan, packages without a decision and version conflicts between packages."""
    state = tool_context.state
    plan = current_plan(state)
    return {
        "python_version": state["python"],
        "plan": {name: {"current_version": state["pins"][name], **decision} for name, decision in plan.items()},
        "packages_without_decision": [name for name in state["pins"] if name not in plan],
        "version_conflicts": pypi.conflicts(planned_pins(state), state["python"]),
    }


def submit_review(approved: bool, problems: str, tool_context: ToolContext) -> dict:
    """Saves the review result. Call this once when the review is done.

    Args:
        approved: True only when the plan has no problems left.
        problems: The problems to fix, package by package, or "none".
    """
    state = tool_context.state
    approved = str(approved).strip().lower() == "true"
    missing = [name for name in state["pins"] if name not in current_plan(state)]
    found = pypi.conflicts(planned_pins(state), state["python"])
    if approved and (missing or found):
        return {"error": "The plan can't be approved yet", "without_decision": missing, "version_conflicts": found}
    state["approved"] = approved
    state["review"] = _as_text(problems) or "none"
    return {"status": "saved", "approved": approved}


def save_report(summary: str, tool_context: ToolContext) -> dict:
    """Finishes the audit and saves the report. Works only after the reviewer has approved the plan.

    Args:
        summary: Summary of the audit for the developer in 3 to 5 sentences.
    """
    state = tool_context.state
    missing = [name for name in state["pins"] if name not in current_plan(state)]
    if missing:
        return {"error": "These packages have no decision yet", "packages": missing}
    reviews = state.get("reviews", 0)
    if not state.get("approved") and reviews < MAX_REVIEWS:
        return {"error": f"The reviewer has not approved this plan. Reviews left: {MAX_REVIEWS - reviews}."}
    state["summary"] = summary.strip()
    state["report_saved"] = True
    return {"status": "saved", "approved_by_reviewer": bool(state.get("approved"))}
