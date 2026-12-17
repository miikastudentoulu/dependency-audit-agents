import re
from pathlib import Path

from google.adk.tools import ToolContext
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

from . import pypi
from .breaking import breaking_code, used_in
from .project import source_files
from .proposal import check_changes, read_entries
from .source import package_source

MAX_ADVISORIES = 6
MAX_MATCHES = 40
MAX_LINES = 300
MAX_REVIEWS = 3
MAX_DEFINITIONS = 4
MAX_LOOKUPS = 20
MAX_REFUSALS = 2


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
    text = "\n".join(str(item).strip() for item in value) if isinstance(value, list) else str(value).strip()
    return text.replace('\\"', '"')


def current_plan(state) -> dict[str, dict]:
    plan = {}
    for name in state["pins"]:
        decision = state.get(f"decision:{name}")
        if decision:
            changes = state.get(f"changes:{name}") if decision["action"] == "upgrade" else None
            plan[name] = {**decision, "code_changes": changes or []}
    return plan


def planned_pins(state) -> dict[str, str]:
    return {
        name: decision["target_version"]
        for name, decision in current_plan(state).items()
        if decision["action"] != "remove"
    }


def _planned_version(state, item: str) -> tuple[str, str]:
    if "==" in item:
        return _split(item)
    name = canonicalize_name(item.strip(), validate=True)
    if name not in state["pins"]:
        raise ValueError(f"{name} is not pinned in the project")
    decision, current = state.get(f"decision:{name}"), state["pins"][name]
    if decision and decision["target_version"]:
        return name, decision["target_version"]
    return name, pypi.lowest_safe_version(name, current, state["python"]) or current


def _readable_version(state, item: str) -> tuple[str, str, str]:
    text, _, version = item.strip().partition("==")
    root = re.split(r"[./]", text)[0]
    for pinned, current in state["pins"].items():
        if pinned == canonicalize_name(text) or root in package_source(pinned, current).roots:
            return *_planned_version(state, f"{pinned}=={version}" if version else pinned), ""
    name = canonicalize_name(root, validate=True)
    for pinned in state["pins"]:
        for line in pypi.release_info(*_planned_version(state, pinned))["info"]["requires_dist"] or []:
            if canonicalize_name(Requirement(line).name) == name:
                newest = str(pypi.stable_versions(name, state["python"])[-1])
                return name, newest, f"{name} is installed together with {pinned}, so the code can import it"
    raise ValueError(
        f"This tool can't read {name}. That does not mean that the code is wrong. "
        f"Use one of these package names: {', '.join(state['pins'])}"
    )


def _refuse(state, key: str) -> bool:
    used = state.get(key, 0)
    state[key] = used + 1
    return used < MAX_REFUSALS


def _problems(state, name: str, version: str, changes: list[dict]) -> list[str]:
    try:
        return check_changes(state["project"], name, state["pins"][name], version, changes)
    except LookupError:
        return []


def _plan_problems(state, name: str, decision: dict) -> list[str]:
    if decision["action"] != "upgrade" or not used_in(state["project"], name, state["pins"][name]):
        return []
    return _problems(state, name, decision["target_version"], decision["code_changes"])


def _shown(findings: list[dict]) -> list[dict]:
    return [{key: item[key] for key in ("code", "problem", "where", "note") if item[key]} for item in findings]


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


def find_breaking_code(packages: list[str], tool_context: ToolContext) -> dict:
    """Shows where packages are imported and compares the names and arguments that the project uses with the real source code of the new package version. It finds names that no longer exist and arguments that are gone or became required. It can't see changed behaviour.

    Args:
        packages: Package names. Each one is checked against the lowest safe version. Write name==version to check another version.
    """
    state = tool_context.state

    def lookup(item: str) -> dict:
        name, version = _planned_version(state, item)
        if name not in state["pins"]:
            raise ValueError(f"{name} is not pinned in the project")
        current = state["pins"][name]
        return {
            "current": current,
            "checked_against": version,
            "import_names": sorted(r for r in package_source(name, current).roots if not r.startswith("_")),
            "imported_in": list(used_in(state["project"], name, current)),
            "breaking_code": _shown(breaking_code(state["project"], name, current, version)),
        }

    return _per_package(packages, lookup)


def look_up_api(package: str, text: str, tool_context: ToolContext) -> dict:
    """Finds functions, classes, constants and attributes by name in the real source code of the new package version. Use it to check that a replacement exists and how it has to be used. Look up a name only once.

    Args:
        package: Package name. The planned version is used. Write name==version to look in another version.
        text: Only a name or a part of it, for example "JSONEncoder" or "filter".
    """
    state, key = tool_context.state, f"lookups:{tool_context.agent_name}"
    if state.get(key, 0) >= MAX_LOOKUPS:
        return {"error": "No lookups are left. Decide with what you know now."}
    state[key] = state.get(key, 0) + 1
    name, version, info = _readable_version(state, package)
    words = [w for w in re.findall(r"[A-Za-z_]\w*", text.split("(")[0]) if w not in ("def", "class", "self", "import")]
    if not words:
        return {"error": "text has no name to look up"}
    found = package_source(name, version).definitions(words[-1], MAX_DEFINITIONS)
    result = {"package": f"{name}=={version}", "found": found or f"nothing has {words[-1]} in its name"}
    return {**result, "info": info} if info else result


def save_code_changes(package: str, changes: list[str], tool_context: ToolContext) -> dict:
    """Saves the code changes that an upgrade of one package needs. The plan and the report use them as they are. The project is not changed. The new code is checked on a copy for syntax errors, missing imports and names or arguments that the new version does not have.

    Args:
        package: Package name. Write name==version when another version than the lowest safe one was asked for.
        changes: All changes of the package in one call. One entry for every line that changes, with file, line and only the new Python code that replaces the line, for example ["app.py:4: from package import new_name"]. Write "app.py:4: remove" to delete a line. Empty when nothing changes.
    """
    state = tool_context.state
    name, version = _planned_version(state, package)
    if name not in state["pins"]:
        return {"error": f"{name} is not in the requirements", "packages": list(state["pins"])}
    entries = [line for line in ([changes] if isinstance(changes, str) else changes) if str(line).strip(" .") not in ("", "none")]
    saved, problems = read_entries(state["project"], [_as_text(line) for line in entries])
    problems += _problems(state, name, version, saved)
    if problems and _refuse(state, f"refused_changes:{name}"):
        return {"error": "The changes are not saved. Fix the problems and send all changes of the package again.", "problems": problems}
    state[f"changes:{name}"] = saved
    state["approved"] = False
    state["report_saved"] = False
    return {"status": "saved", "package": f"{name}=={version}", "changes": saved, "open_problems": problems}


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


def set_decision(package: str, action: str, target_version: str, reason: str, tool_context: ToolContext) -> dict:
    """Saves the decision for one package. Invalid decisions are refused with the reason.

    Args:
        package: Package name from the requirements.
        action: One of upgrade, keep or remove.
        target_version: Version after the change. For keep it is the current version and for remove an empty text.
        reason: One or two sentences that explain the decision.
    """
    state = tool_context.state
    name, action = canonicalize_name(package.partition("==")[0].strip()), action.strip().lower()
    if name not in state["pins"]:
        return {"error": f"{name} is not in the requirements", "packages": list(state["pins"])}
    if action not in ("upgrade", "keep", "remove"):
        return {"error": "action must be upgrade, keep or remove"}
    if not str(reason).strip():
        return {"error": "reason is missing"}

    current, python, target = state["pins"][name], state["python"], ""
    imports = used_in(state["project"], name, current)
    if action == "remove" and imports:
        return {"error": f"{name} can't be removed because the code imports it", "imported_in": list(imports)}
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
    if action == "upgrade" and imports:
        changes = state.get(f"changes:{name}")
        problems = _problems(state, name, target, changes or [])
        if (changes is None or problems) and _refuse(state, f"refused_decision:{name}"):
            return {
                "error": f"The code changes for {name}=={target} are not saved or have problems. They have to be saved "
                "with save_code_changes first. That is the job of the code_analyst if you have one.",
                "problems": problems,
            }

    state[f"decision:{name}"] = {"action": action, "target_version": target, "reason": str(reason).strip()}
    state["approved"] = False
    state["report_saved"] = False
    return {"status": "saved", "package": name, "action": action, "target_version": target}


def read_plan(tool_context: ToolContext) -> dict:
    """Returns the upgrade plan with the old and the new code, the problems that the automatic check found in the new code, packages without a decision and version conflicts. The plan is a proposal, so the files of the project still have the old code."""
    state = tool_context.state
    plan = current_plan(state)
    return {
        "python_version": state["python"],
        "plan": {
            name: {
                "current_version": state["pins"][name],
                **decision,
                "problems_in_new_code": _plan_problems(state, name, decision),
            }
            for name, decision in plan.items()
        },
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
    broken = {name: _plan_problems(state, name, decision) for name, decision in current_plan(state).items()}
    broken = {name: problems for name, problems in broken.items() if problems}
    if approved and (missing or found or broken):
        return {
            "error": "The plan can't be approved yet",
            "without_decision": missing,
            "version_conflicts": found,
            "problems_in_new_code": broken,
        }
    state["approved"] = approved
    state["review"] = _as_text(problems) or "none"
    return {"status": "saved", "approved": approved}


def save_report(summary: str, tool_context: ToolContext) -> dict:
    """Finishes the audit and saves the report. Works only when every package has a decision and the review is done.

    Args:
        summary: Summary of the audit for the developer in 3 to 5 sentences.
    """
    state = tool_context.state
    missing = [name for name in state["pins"] if name not in current_plan(state)]
    if missing:
        return {"error": "These packages have no decision yet", "packages": missing}
    reviews = state.get("reviews", 0)
    if state["reviewer"] and not state.get("approved") and reviews < MAX_REVIEWS:
        return {"error": f"The reviewer has not approved this plan. Reviews left: {MAX_REVIEWS - reviews}."}
    state["summary"] = summary.strip()
    state["report_saved"] = True
    return {"status": "saved", "approved_by_reviewer": bool(state.get("approved"))}
