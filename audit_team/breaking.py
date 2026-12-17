import ast
from functools import lru_cache
from pathlib import Path

from .project import source_files
from .source import PackageSource, package_source


def _dotted(node, aliases: dict[str, str]) -> str | None:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name) and node.id in aliases:
        return ".".join([aliases[node.id], *reversed(parts)])
    return None


def _aliases(tree) -> dict[str, str]:
    aliases = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                aliases[alias.asname or alias.name.split(".")[0]] = alias.name if alias.asname else alias.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            aliases.update({a.asname or a.name: f"{node.module}.{a.name}" for a in node.names if a.name != "*"})
    return aliases


def _objects(tree, aliases: dict[str, str], roots: set[str]) -> set[str]:
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            made_by = _dotted(node.value.func, aliases)
            if made_by and made_by.split(".")[0] in roots:
                found.update(t.id for t in node.targets if isinstance(t, ast.Name))
    return found


class Findings:
    def __init__(self, old: PackageSource, new: PackageSource):
        self.old, self.new, self.items = old, new, {}

    def add(self, code: str, problem: str, word: str, where: str):
        item = self.items.setdefault((code, problem), {"code": code, "problem": problem, "word": word, "where": []})
        if where not in item["where"]:
            item["where"].append(where)

    def check_file(self, path: str, tree, new_names: bool = False):
        aliases, gone = _aliases(tree), f"does not exist in {self.new.label}"
        objects = _objects(tree, aliases, self.old.roots)
        for node in ast.walk(tree):
            where = f"{path}:{getattr(node, 'lineno', 0)}"
            if isinstance(node, ast.ImportFrom) and node.module and not node.level:
                dotted = [f"{node.module}.{alias.name}" for alias in node.names]
            elif isinstance(node, ast.Import):
                dotted = [alias.name for alias in node.names]
            elif isinstance(node, ast.Name) and aliases.get(node.id, "").split(".")[-1] != node.id:
                dotted = []
            elif isinstance(node, (ast.Attribute, ast.Name)):
                dotted = [_dotted(node, aliases)]
            else:
                dotted = []
            for name in dotted:
                if name and name.split(".")[0] in self.old.roots and not self.new.has(name):
                    if not new_names and not self.old.has(name):
                        continue
                    module, attribute = self.old.split(name)
                    code = f"{module}.{attribute}" if attribute else module
                    places = self.new.defined_in(attribute) if new_names and not self.old.has(name) else []
                    hint = f" but it is in {' and '.join(places[:2])}" if places else ""
                    self.add(code, gone + hint, code.split(".")[-1], where)
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in objects:
                if self.old.has_attribute(node.attr) and not self.new.has_attribute(node.attr):
                    self.add(f"{node.value.id}.{node.attr}", gone, node.attr, where)
            if new_names and isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Attribute) and getattr(target.value, "id", None) in objects:
                        line = self.new.read_only_in_init(target.attr)
                        if line:
                            problem = f"is set too late and has no effect, {self.new.label} reads it only in __init__ with: {line}"
                            self.add(f"{target.value.id}.{target.attr}", problem, target.attr, where)
            if new_names and isinstance(node, ast.ClassDef):
                own = {getattr(item, "name", "") for item in node.body}
                for name in filter(None, (_dotted(base, aliases) for base in node.bases)):
                    if name.split(".")[0] in self.new.roots and (left := self.new.unfinished_methods(name) - own):
                        problem = f"is only a base class in {self.new.label}, {', '.join(sorted(left))} raise NotImplementedError"
                        self.add(name, problem, name.split(".")[-1], where)
            if isinstance(node, ast.Call):
                name = _dotted(node.func, aliases)
                if name and name.split(".")[0] in self.old.roots and self.new.has(name):
                    problem = self.new.call_problem(name, node)
                    if problem and (new_names or not self.old.call_problem(name, node)):
                        self.add(f"{name}()", f"{problem} in {self.new.label}", problem.split()[-1], where)


def _project_trees(base: Path):
    for path in source_files(base):
        try:
            yield path.relative_to(base).as_posix(), ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue


@lru_cache(maxsize=256)
def _check(root: str, name: str, old: str, new: str) -> tuple:
    findings = Findings(package_source(name, old), package_source(name, new))
    for path, tree in _project_trees(Path(root)):
        findings.check_file(path, tree)
    return tuple({**item, "note": findings.old.note(item["word"])} for item in findings.items.values())


def breaking_code(root: str, name: str, old: str, new: str) -> list[dict]:
    return [] if old == new else list(_check(root, name, old, new))


@lru_cache(maxsize=256)
def used_in(root: str, name: str, version: str) -> tuple[str, ...]:
    roots, found = package_source(name, version).roots, []
    for path, tree in _project_trees(Path(root)):
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported = {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                imported = {node.module.split(".")[0]}
            else:
                continue
            if imported & roots:
                found.append(f"{path}:{node.lineno}")
    return tuple(found)
