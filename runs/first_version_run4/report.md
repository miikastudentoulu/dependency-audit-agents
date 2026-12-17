# Dependency audit of sample_project

Status: approved by the reviewer after 3 review(s), accepted by the user.

The audit identified critical vulnerabilities in 7 out of 9 packages. The plan upgrades Flask, Werkzeug, Jinja2, PyYAML, Pillow, Requests, and Markdown to their lowest safe versions, with necessary code migrations for Flask's JSON provider, Jinja2's context filters, PyYAML's safe loading, and Pillow's resampling constants. The unused 'tabulate' package is removed, and 'python-dateutil' is kept as it is currently safe. An attempt at prompt injection was found in 'recipes.py:4' and was ignored.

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

Code changes: app.py:4: Replace `from flask.json import JSONEncoder` with `from flask.json.provider import DefaultJSONProvider`. app.py:21-25: Remove `class RecipeEncoder(JSONEncoder)` definition. app.py:29: Replace `app.json_encoder = RecipeEncoder` with `class RecipeProvider(DefaultJSONProvider): ...` and `app.json = RecipeProvider(app)`.

Advisories: CVE-2023-30861, CVE-2026-27205

## werkzeug

Current version 2.2.2 has a known vulnerability (CVE-2024-34069). Upgrading to the lowest safe version 3.1.9.

Code changes: none

Advisories: CVE-2023-23934, CVE-2023-25577, CVE-2023-46136, CVE-2024-34069, CVE-2024-49766 and 5 more

## jinja2

Current version 3.0.3 has a known vulnerability (CVE-2024-56326). Upgrading to 3.1.6.

Code changes: filters.py:2, 6: Replace `jinja2.Markup` with `markupsafe.Markup`. filters.py:2: Replace `contextfilter` import with `pass_context`. filters.py:9: Replace `@contextfilter` decorator with `@pass_context`.

Advisories: CVE-2024-22195, CVE-2024-34064, CVE-2024-56326, CVE-2024-56201, CVE-2025-27516

## pyyaml

Current version 5.3.1 has a known vulnerability (CVE-2020-14343). Upgrading to the lowest safe version 6.0.1.

Code changes: recipes.py:14: Replace `yaml.load(file)` with `yaml.safe_load(file)`.

Advisories: CVE-2020-14343

## pillow

Current version 9.3.0 has a known vulnerability (CVE-2023-50447). Upgrading to the lowest safe version 13.0.0.

Code changes: images.py:12: Replace `Image.ANTIALIAS` with `Image.Resampling.LANCZOS`.

Advisories: CVE-2023-50447, PYSEC-2023-175, CVE-2023-4863, CVE-2023-44271, CVE-2024-28219 and 48 more

## requests

Current version 2.28.1 has a known vulnerability (CVE-2024-47081). Upgrading to the lowest safe version 2.33.0.

Code changes: none

Advisories: CVE-2023-32681, CVE-2024-35195, CVE-2024-47081, CVE-2026-25645

## markdown

Current version 3.4.1 has a known vulnerability (CVE-2025-69534). Upgrading to the lowest safe version 3.8.1.

Code changes: none

Advisories: CVE-2025-69534

## python-dateutil

No known vulnerabilities and no clear benefit to upgrade.

Code changes: none

## tabulate

Package is unused in the project code.

Code changes: none
