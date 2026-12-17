import ast
import hashlib
import io
import re
import zipfile
from functools import lru_cache

import httpx
from packaging.utils import InvalidWheelFilename, parse_wheel_filename

from .pypi import release_info

FILE_HOST = "https://files.pythonhosted.org/"
MAX_WHEEL = 40_000_000
MAX_MODULE = 2_000_000
MAX_CODE_LINES = 30
NOTE = re.compile(r"deprecat|removed|renamed|instead", re.IGNORECASE)


def _python3_wheel(file: dict) -> bool:
    if file["packagetype"] != "bdist_wheel" or file["size"] > MAX_WHEEL or not file["url"].startswith(FILE_HOST):
        return False
    try:
        tags = parse_wheel_filename(file["filename"])[3]
    except InvalidWheelFilename:
        return False
    return any(tag.interpreter.startswith(("py3", "cp3")) for tag in tags)


def _read_wheel(name: str, version: str) -> tuple[dict[str, str], set[str]]:
    wheels = [f for f in release_info(name, version)["urls"] if _python3_wheel(f)]
    if not wheels:
        raise LookupError(f"{name} {version} has no wheel that can be read")
    wheel = min(wheels, key=lambda f: f["size"])
    response = httpx.get(wheel["url"], timeout=120)
    response.raise_for_status()
    if hashlib.sha256(response.content).hexdigest() != wheel["digests"]["sha256"]:
        raise ValueError(f"the checksum of {wheel['filename']} is wrong")
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        entries = [e for e in archive.infolist() if ".dist-info/" not in e.filename and ".data/" not in e.filename]
        texts = {
            e.filename: archive.read(e).decode("utf-8", errors="replace")
            for e in entries
            if e.filename.endswith(".py") and e.file_size <= MAX_MODULE
        }
    compiled = {e.filename.split(".")[0].replace("/", ".") for e in entries if e.filename.endswith((".so", ".pyd"))}
    return texts, compiled


def _module_name(path: str) -> str:
    return path.removesuffix(".py").removesuffix("/__init__").replace("/", ".")


def _statements(body: list):
    for node in body:
        yield node
        for field in ("body", "orelse", "finalbody"):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                yield from _statements(getattr(node, field, None) or [])
        for handler in getattr(node, "handlers", []):
            yield from _statements(handler.body)


def _targets(node) -> list[str]:
    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
    return [item.id for target in targets for item in ast.walk(target) if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Store)]


class PackageSource:
    def __init__(self, name: str, version: str):
        self.label = f"{name} {version}"
        texts, self.compiled = _read_wheel(name, version)
        self.paths, self.trees = {}, {}
        for path, text in texts.items():
            try:
                self.trees[_module_name(path)] = ast.parse(text)
                self.paths[_module_name(path)] = path
            except (SyntaxError, ValueError):
                self.compiled.add(_module_name(path))
        self.roots = {module.split(".")[0] for module in [*self.trees, *self.compiled]}
        self._names, self._words = {}, {}

    def _absolute(self, module: str, node: ast.ImportFrom) -> str:
        if not node.level:
            return node.module or ""
        parts = module.split(".")
        if self.paths[module].endswith("__init__.py"):
            parts.append("")
        return ".".join([*parts[: -node.level], *([node.module] if node.module else [])])

    def names(self, module: str) -> tuple[dict, list[str]]:
        if module not in self._names:
            found, stars = {}, []
            for node in _statements(self.trees[module].body):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    found[node.name] = node
                elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                    found.update(dict.fromkeys(_targets(node), node))
                elif isinstance(node, ast.Import):
                    found.update({(a.asname or a.name.split(".")[0]): None for a in node.names})
                elif isinstance(node, ast.ImportFrom):
                    origin = self._absolute(module, node)
                    for alias in node.names:
                        if alias.name == "*":
                            stars.append(origin)
                        else:
                            found[alias.asname or alias.name] = (origin, alias.name)
            self._names[module] = found, stars
        return self._names[module]

    def words(self, module: str) -> set[str]:
        if module not in self._words:
            words = set()
            for node in ast.walk(self.trees[module]):
                for field in ("id", "attr", "name", "arg"):
                    value = getattr(node, field, None)
                    if isinstance(value, str):
                        words.add(value)
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.isidentifier():
                    words.add(node.value)
            self._words[module] = words
        return self._words[module]

    def find(self, module: str, name: str, seen: frozenset = frozenset()):
        if (module, name) in seen:
            return False, None
        seen |= {(module, name)}
        child = f"{module}.{name}"
        if child in self.trees or child in self.compiled:
            return True, None
        if module not in self.trees:
            return module.split(".")[0] not in self.roots or module in self.compiled, None
        found, stars = self.names(module)
        if name in found:
            target = found[name]
            return self.find(*target, seen) if isinstance(target, tuple) else (True, target)
        for star in stars:
            exists, node = self.find(star, name, seen)
            if exists:
                return True, node
        return name in self.words(module), None

    def split(self, dotted: str) -> tuple[str, str]:
        parts = dotted.split(".")
        for size in range(len(parts), 0, -1):
            module = ".".join(parts[:size])
            if module in self.trees or module in self.compiled:
                return module, parts[size] if size < len(parts) else ""
        return parts[0], parts[1] if len(parts) > 1 else ""

    def has(self, dotted: str) -> bool:
        module, name = self.split(dotted)
        return not name or self.find(module, name)[0]

    def has_attribute(self, name: str) -> bool:
        return any(name in self.words(module) for module in self.trees)

    def call_problem(self, dotted: str, call: ast.Call) -> str | None:
        node = self.find(*self.split(dotted))[1]
        skipped = 0
        if isinstance(node, ast.ClassDef):
            node, skipped = next((n for n in node.body if getattr(n, "name", "") == "__init__"), None), 1
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return None
        given = {k.arg for k in call.keywords}
        if None in given or any(isinstance(a, ast.Starred) for a in call.args):
            return None
        a = node.args
        positional = [arg.arg for arg in [*a.posonlyargs, *a.args]][skipped:]
        accepted = {*positional, *(arg.arg for arg in a.kwonlyargs)}
        unknown = sorted(given - accepted)
        if unknown and not a.kwarg:
            return f"no longer accepts the argument {', '.join(unknown)}"
        required = positional[: len(positional) - len(a.defaults)][len(call.args) :]
        required += [arg.arg for arg, default in zip(a.kwonlyargs, a.kw_defaults) if default is None]
        missing = [name for name in required if name not in given]
        return f"now needs the argument {', '.join(missing)}" if missing else None

    def unfinished_methods(self, dotted: str) -> set[str]:
        node = self.find(*self.split(dotted))[1]
        methods = [item for item in getattr(node, "body", []) if isinstance(item, ast.FunctionDef)]
        return {
            method.name
            for method in methods
            if isinstance(method.body[-1], ast.Raise) and "NotImplementedError" in ast.dump(method.body[-1]) and len(method.body) <= 2
        }

    def read_only_in_init(self, name: str) -> str | None:
        def reads(tree) -> list:
            return [n for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr == name and isinstance(n.ctx, ast.Load)]

        total, in_init, line = 0, 0, None
        for tree in self.trees.values():
            total += len(reads(tree))
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) and node.name == "__init__":
                    for statement in _statements(node.body):
                        if not hasattr(statement, "body") and reads(statement):
                            in_init += len(reads(statement))
                            line = ast.unparse(statement)
        return line if total and total == in_init else None

    def note(self, name: str) -> str | None:
        word = re.compile(rf"\b{re.escape(name)}\b")
        notes = []
        for tree in self.trees.values():
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and NOTE.search(node.value):
                    text = " ".join(node.value.split())
                    if word.search(text):
                        notes.append(text)
        return min(notes, key=len)[:300] if notes else None

    def definitions(self, text: str, limit: int) -> list[dict]:
        found = []
        for module, tree in self.trees.items():
            if re.search(r"(^|\.)(tests?|_vendor)(\.|$)", module):
                continue
            for owner, name, node in _definitions(tree):
                if text.lower() in name.lower():
                    rank = (name != text, name.lower() != text.lower(), name.startswith("_"), len(name), bool(owner))
                    found.append((rank, module, node.lineno, owner, name, node))
        found.sort(key=lambda item: item[:3])
        return [
            {
                "where": f"{self.paths[module]}:{line}",
                **({"class": owner} if owner else {"import": f"from {module} import {name}"}),
                "code": _compact(node),
            }
            for _, module, line, owner, name, node in found[:limit]
        ]

    def defined_in(self, name: str) -> list[str]:
        return [module for module in self.trees if getattr(self.names(module)[0].get(name), "name", "") == name]


def _definitions(tree):
    for node in _statements(tree.body):
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            yield from (("", name, node) for name in _targets(node))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            yield "", node.name, node
        if isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    yield node.name, item.name, item
                    yield from ((node.name, name, line) for name, line in _own_attributes(item))
                elif isinstance(item, (ast.Assign, ast.AnnAssign)):
                    yield from ((node.name, name, item) for name in _targets(item))


def _own_attributes(function):
    for node in ast.walk(function):
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                if isinstance(target, ast.Attribute) and getattr(target.value, "id", "") == "self":
                    yield target.attr, node


def _compact(node) -> str:
    copy = ast.parse(ast.unparse(node))
    for item in ast.walk(copy):
        body = getattr(item, "body", None)
        if isinstance(body, list):
            code = [n for n in body if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))]
            item.body = code or [ast.Expr(ast.Constant(...))]
    lines = ast.unparse(copy).splitlines()
    return "\n".join(lines[:MAX_CODE_LINES]) + ("\n..." if len(lines) > MAX_CODE_LINES else "")


@lru_cache(maxsize=64)
def package_source(name: str, version: str) -> PackageSource:
    return PackageSource(name, version)
