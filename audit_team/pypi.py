from functools import lru_cache

import httpx
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import InvalidWheelFilename, canonicalize_name, parse_wheel_filename
from packaging.version import InvalidVersion, Version

PYPI = "https://pypi.org/pypi"


@lru_cache(maxsize=None)
def _fetch(path: str) -> dict:
    response = httpx.get(f"{PYPI}/{path}/json", timeout=30, follow_redirects=True)
    if response.status_code == 404:
        raise LookupError(f"{path} does not exist on PyPI")
    response.raise_for_status()
    return response.json()


def package_info(name: str) -> dict:
    return _fetch(canonicalize_name(name, validate=True))


def release_info(name: str, version: str) -> dict:
    return _fetch(f"{canonicalize_name(name, validate=True)}/{Version(version)}")


def supports_python(requires_python: str | None, python: str) -> bool:
    return SpecifierSet(requires_python or "").contains(python)


def installable(files: list[dict], python: str) -> bool:
    live = [f for f in files if not f["yanked"] and supports_python(f["requires_python"], python)]
    wheels = [f["filename"] for f in files if f["packagetype"] == "bdist_wheel"]
    if not wheels:
        return bool(live)
    minor = int(python.split(".")[1])
    for file in live:
        if file["packagetype"] != "bdist_wheel":
            continue
        for tag in parse_wheel_filename(file["filename"])[3]:
            if tag.interpreter in ("py3", f"py3{minor}", f"cp3{minor}"):
                return True
            if tag.abi == "abi3" and int(tag.interpreter[3:]) <= minor:
                return True
    return False


def stable_versions(name: str, python: str) -> list[Version]:
    found = []
    for text, files in package_info(name)["releases"].items():
        try:
            version = Version(text)
            if not version.is_prerelease and installable(files, python):
                found.append(version)
        except (InvalidVersion, InvalidWheelFilename):
            continue
    return sorted(found)


def release_date(name: str, version: Version | str) -> str:
    for text, files in package_info(name)["releases"].items():
        try:
            if files and Version(text) == Version(str(version)):
                return min(f["upload_time"] for f in files)[:10]
        except InvalidVersion:
            continue
    return "unknown"


def advisories(name: str, version: str) -> list[dict]:
    current = Version(version)
    merged = {}
    for entry in release_info(name, version)["vulnerabilities"]:
        if entry.get("withdrawn"):
            continue
        cves = sorted(i for i in [entry["id"], *entry["aliases"]] if i.startswith("CVE-"))
        key = cves[0] if cves else entry["id"]
        fixes = [Version(v) for v in entry["fixed_in"] if Version(v) > current]
        text = " ".join((entry.get("summary") or entry["details"] or "").split())
        item = merged.setdefault(key, {"id": key, "summary": text[:160], "fixes": set()})
        item["fixes"].update(fixes)
    return [
        {"id": a["id"], "summary": a["summary"], "fixed_in": str(min(a["fixes"])) if a["fixes"] else None}
        for a in merged.values()
    ]


def lowest_safe_version(name: str, version: str, python: str) -> str | None:
    fixes = [Version(a["fixed_in"]) for a in advisories(name, version) if a["fixed_in"]]
    if not fixes:
        return None
    for candidate in stable_versions(name, python):
        if candidate >= max(fixes) and not any(a["fixed_in"] for a in advisories(name, str(candidate))):
            return str(candidate)
    return None


def conflicts(pins: dict[str, str], python: str) -> list[str]:
    problems = []
    environment = {"python_version": python, "python_full_version": f"{python}.0", "extra": ""}
    for name, version in pins.items():
        for line in release_info(name, version)["info"]["requires_dist"] or []:
            needed = Requirement(line)
            other = canonicalize_name(needed.name)
            if needed.marker and not needed.marker.evaluate(environment):
                continue
            if other in pins and not needed.specifier.contains(pins[other], prereleases=True):
                problems.append(f"{name} {version} needs {other}{needed.specifier} but the plan has {other} {pins[other]}")
    return problems
