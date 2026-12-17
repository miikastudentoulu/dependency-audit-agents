import re
from pathlib import Path

from packaging.requirements import InvalidRequirement, Requirement
from packaging.utils import canonicalize_name

IGNORED = {"venv", "env", "node_modules", "site-packages", "build", "dist", "__pycache__"}
MAX_FILE_SIZE = 200_000


def _pin(line: str) -> tuple[str, str] | None:
    try:
        requirement = Requirement(line.split("#")[0].strip())
    except InvalidRequirement:
        return None
    specifiers = list(requirement.specifier)
    if len(specifiers) != 1 or specifiers[0].operator != "==" or "*" in specifiers[0].version:
        return None
    return canonicalize_name(requirement.name), specifiers[0].version


def read_pins(root: Path) -> tuple[dict[str, str], list[str]]:
    pins, skipped = {}, []
    for line in (root / "requirements.txt").read_text(encoding="utf-8").splitlines():
        if not line.split("#")[0].strip():
            continue
        found = _pin(line)
        if found:
            pins[found[0]] = found[1]
        else:
            skipped.append(line.strip())
    return pins, skipped


def python_version(root: Path) -> str:
    path = root / ".python-version"
    text = path.read_text(encoding="utf-8").strip() if path.exists() else "3.12"
    return ".".join(text.split(".")[:2])


def source_files(root: Path) -> list[Path]:
    files = []
    for path in sorted(root.rglob("*.py")):
        parts = path.relative_to(root).parts
        hidden = any(part.startswith(".") or part in IGNORED for part in parts)
        if hidden or path.is_symlink() or path.stat().st_size > MAX_FILE_SIZE:
            continue
        files.append(path)
    return files


def updated_requirements(root: Path, decisions: dict[str, dict]) -> str:
    lines = []
    for line in (root / "requirements.txt").read_text(encoding="utf-8").splitlines():
        found = _pin(line)
        decision = decisions.get(found[0]) if found else None
        if decision and decision["action"] == "remove":
            continue
        if decision and decision["action"] == "upgrade":
            line = re.sub(rf"==\s*{re.escape(found[1])}", f"=={decision['target_version']}", line, count=1)
        lines.append(line)
    return "\n".join(lines) + "\n"
