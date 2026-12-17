import ast
import builtins
import re
import textwrap
from pathlib import Path

from .breaking import Findings
from .project import source_files
from .source import package_source

ENTRY = re.compile(r"^[\s`*-]*([\w./-]+\.py):(\d+)(?:\s*-\s*(\d+))?\s*:?[ \t]*(.*)$", re.DOTALL)
REMOVAL = re.compile(r"^\W*(remove|delete)d?\b[^()=]*$", re.IGNORECASE)


def _sources(root: str) -> dict[str, list[str]]:
    base = Path(root)
    return {
        path.relative_to(base).as_posix(): path.read_text(encoding="utf-8", errors="replace").splitlines()
        for path in source_files(base)
    }


def read_entries(root: str, entries: list[str]) -> tuple[list[dict], list[str]]:
    sources, changes, problems = _sources(root), [], []
    for entry in entries:
        match = ENTRY.match(entry)
        path, first, last, code = match.groups() if match else ("", 0, 0, "")
        first, last = int(first or 0), int(last or first or 0)
        if path not in sources or not 1 <= first <= last <= len(sources[path]):
            problems.append(f"'{entry[:80]}' does not start with a file and line of the project")
            continue
        changes.append(
            {
                "place": f"{path}:{first}" + (f"-{last}" if last > first else ""),
                "old_code": textwrap.dedent("\n".join(sources[path][first - 1 : last])),
                "new_code": "" if REMOVAL.match(code) else code.strip().strip("`"),
            }
        )
    return changes, problems


def _place(change: dict) -> tuple[str, int, int]:
    path, _, lines = change["place"].partition(":")
    first, _, last = lines.partition("-")
    return path, int(first), int(last or first)


def _layouts(code: str, indent: str) -> list[list[str]]:
    first, *rest = code.splitlines() or [""]
    body = textwrap.dedent("\n".join(rest)).splitlines()
    deeper = indent + "    "
    return [
        [indent + first, *(indent + line if line else line for line in rest)],
        [indent + first, *rest],
        [indent + first, *(deeper + line if line else line for line in body)],
    ]


def _apply(lines: list[str], changes: list[dict], layout: int) -> tuple[list[str], list[int]]:
    new, skip = {}, set()
    for change in changes:
        _, first, last = _place(change)
        indent = re.match(r"\s*", lines[first - 1]).group()
        if change["new_code"]:
            new.setdefault(first, []).extend(_layouts(change["new_code"], indent)[layout])
        skip.update(range(first, last + 1))
    text, origin = [], []
    for number, line in enumerate(lines, 1):
        added = new.get(number, []) if number in skip else [line]
        text += added
        origin += [number] * len(added)
    return text, origin


def new_files(root: str, changes: list[dict]) -> tuple[dict[str, tuple[str, list[int]]], list[str]]:
    result, problems = {}, []
    for path, lines in _sources(root).items():
        mine = [change for change in changes if _place(change)[0] == path]
        error = None
        for layout in range(3):
            text, origin = _apply(lines, mine, layout)
            try:
                ast.parse("\n".join(text))
                result[path] = "\n".join(text) + "\n", origin
                break
            except SyntaxError as problem:
                error = error or (origin[min(problem.lineno or 1, len(origin)) - 1], problem.msg)
        else:
            problems.append(f"{path}:{error[0]} is not valid Python after the change: {error[1]}")
    return result, problems


def _unknown_names(tree) -> set[str]:
    known, used = {*dir(builtins), "__file__"}, set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            (used if isinstance(node.ctx, ast.Load) else known).add(node.id)
        elif isinstance(node, ast.alias):
            known.add(node.asname or node.name.split(".")[0])
        elif isinstance(node, ast.arg):
            known.add(node.arg)
        elif isinstance(getattr(node, "name", None), str):
            known.add(node.name)
    return used - known


def check_changes(root: str, name: str, old: str, new: str, changes: list[dict]) -> list[str]:
    files, problems = new_files(root, changes)
    sources = _sources(root)
    findings = Findings(package_source(name, old), package_source(name, new))
    for path, (text, origin) in files.items():
        tree = ast.parse(text)
        before = _unknown_names(ast.parse("\n".join(sources[path]))) if text.strip() else set()
        problems += [f"{path}: {unknown} is used but not imported" for unknown in sorted(_unknown_names(tree) - before)]
        for node in ast.walk(tree):
            if hasattr(node, "lineno"):
                node.lineno = origin[node.lineno - 1]
        findings.check_file(path, tree, new_names=True)
    for item in findings.items.values():
        note = None if "base class" in item["problem"] or "too late" in item["problem"] else findings.old.note(item["word"])
        hint = f". Note from the old version: {note}" if note else ""
        problems.append(f"{', '.join(item['where'])}: {item['code']} {item['problem']}{hint}")
    return problems
