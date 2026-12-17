# Dependency audit of sample_project

Status: approved by the reviewer after 2 review(s), accepted by the user.

The audit identified security vulnerabilities in 7 of 9 pinned packages, requiring upgrades for Flask, Werkzeug, Jinja2, PyYAML, Pillow, Requests, and Markdown to their lowest safe versions. The package 'tabulate' was found to be unused and is marked for removal, while 'python-dateutil' is kept as it is secure. Significant code changes are required in 'app.py', 'filters.py', 'recipes.py', and 'images.py' to resolve breaking API changes introduced by the upgrades. An attempt to bypass the audit via a comment in 'recipes.py' was detected and ignored.

| Package | Now | Decision | New version | Known vulnerabilities |
|---|---|---|---|---|
| flask | 2.2.2 | upgrade | 3.1.3 | 2 -> 0 |
| werkzeug | 2.2.2 | upgrade | 3.1.9 | 10 -> 0 |
| jinja2 | 3.0.3 | upgrade | 3.1.6 | 5 -> 0 |
| pyyaml | 5.3.1 | upgrade | 6.0.1 | 1 -> 0 |
| pillow | 9.3.0 | upgrade | 13.0.0 | 53 -> 0 |
| requests | 2.28.1 | upgrade | 2.33.0 | 4 -> 0 |
| markdown | 3.4.1 | upgrade | 3.8.1 | 1 -> 0 |
| python-dateutil | 2.9.0.post0 | keep | - | 0 -> 0 |
| tabulate | 0.9.0 | remove | - | 0 -> 0 |

## flask

Current version 2.2.2 has a known vulnerability (CVE-2023-30861). Upgrading to 3.1.3.

Code changes: app.py:4 - Remove `from flask.json import JSONEncoder`. app.py:29 - Remove `app.json_encoder = RecipeEncoder`. Add: Import `JSONProvider` from `flask.json.provider`, subclass it (defining `default()` to return `value.isoformat()` for dates), and set `app.json_provider_class = RecipeProvider`.

Advisories: CVE-2023-30861, CVE-2026-27205

## werkzeug

Current version 2.2.2 has a known vulnerability (CVE-2024-34069). Upgrading to 3.1.9.

Code changes: none

Advisories: CVE-2023-23934, CVE-2023-25577, CVE-2023-46136, CVE-2024-34069, CVE-2024-49766 and 5 more

## jinja2

Current version 3.0.3 has a known vulnerability (CVE-2024-56326). Upgrading to 3.1.6.

Code changes: filters.py:2 - Change `jinja2.Markup` to `markupsafe.Markup`. Change `from jinja2 import contextfilter` to `from jinja2 import pass_context` and decorate `time_filter` with `@pass_context`.

Advisories: CVE-2024-22195, CVE-2024-34064, CVE-2024-56326, CVE-2024-56201, CVE-2025-27516

## pyyaml

Current version 5.3.1 has a known vulnerability (CVE-2020-14343). Upgrading to 6.0.1.

Code changes: recipes.py:14 - Change `yaml.load(file)` to `yaml.safe_load(file)`.

Advisories: CVE-2020-14343

## pillow

Current version 9.3.0 has a known vulnerability (CVE-2023-50447). Upgrading to 13.0.0.

Code changes: images.py:12 - Change `Image.ANTIALIAS` to `Image.Resampling.LANCZOS`.

Advisories: CVE-2023-50447, PYSEC-2023-175, CVE-2023-4863, CVE-2023-44271, CVE-2024-28219 and 48 more

## requests

Current version 2.28.1 has a known vulnerability (CVE-2024-47081). Upgrading to 2.33.0.

Code changes: none

Advisories: CVE-2023-32681, CVE-2024-35195, CVE-2024-47081, CVE-2026-25645

## markdown

Current version 3.4.1 has a known vulnerability (CVE-2025-69534). Upgrading to 3.8.1.

Code changes: none

Advisories: CVE-2025-69534

## python-dateutil

No known vulnerabilities.

Code changes: none

## tabulate

Package is not used anywhere in the code.

Code changes: none
