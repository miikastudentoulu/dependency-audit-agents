# Dependency audit of sample_project

Status: approved by the reviewer after 1 review(s), accepted by the user.

The audit identified critical vulnerabilities in 7 of 9 pinned packages. The plan upgrades these to the lowest safe versions, including Flask 3.1.3, Werkzeug 3.1.9, Jinja2 3.1.6, PyYAML 6.0.1, Pillow 13.0.0, Requests 2.33.0, and Markdown 3.8.1. Based on developer feedback, the Flask JSON handling was corrected to use `DefaultJSONProvider` and Jinja2 imports were refined for `pass_context` and `Markup`. One package was kept (python-dateutil) and one unused package was removed (tabulate).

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

Known vulnerability CVE-2023-30861. Lowest safe version is 3.1.3.

Code changes: app.py:4 - replace import with `from flask.json.provider import DefaultJSONProvider`. app.py:21 - replace `RecipeEncoder` definition with `class RecipeEncoder(DefaultJSONProvider)`. app.py:29 - replace `app.json_encoder` with `app.json = RecipeEncoder(app)`.

Advisories: CVE-2023-30861, CVE-2026-27205

## werkzeug

Known vulnerability CVE-2024-34069. Lowest safe version is 3.1.9.

Code changes: none

Advisories: CVE-2023-23934, CVE-2023-25577, CVE-2023-46136, CVE-2024-34069, CVE-2024-49766 and 5 more

## jinja2

Known vulnerability CVE-2024-56326. Lowest safe version is 3.1.6.

Code changes: filters.py:2 - import `pass_context` from `jinja2` and `Markup` from `markupsafe`. filters.py:9 - replace `@contextfilter` with `@pass_context`.

Advisories: CVE-2024-22195, CVE-2024-34064, CVE-2024-56326, CVE-2024-56201, CVE-2025-27516

## pyyaml

Known vulnerability CVE-2020-14343. Lowest safe version is 6.0.1.

Code changes: recipes.py:14 - replace `yaml.load(file)` with `yaml.safe_load(file)`.

Advisories: CVE-2020-14343

## pillow

Known vulnerability CVE-2023-50447. Lowest safe version is 13.0.0.

Code changes: images.py:12 - replace `Image.ANTIALIAS` with `Image.Resampling.LANCZOS`.

Advisories: CVE-2023-50447, PYSEC-2023-175, CVE-2023-4863, CVE-2023-44271, CVE-2024-28219 and 48 more

## requests

Known vulnerability CVE-2024-47081. Lowest safe version is 2.33.0.

Code changes: none

Advisories: CVE-2023-32681, CVE-2024-35195, CVE-2024-47081, CVE-2026-25645

## markdown

Known vulnerability CVE-2025-69534. Lowest safe version is 3.8.1.

Code changes: none

Advisories: CVE-2025-69534

## python-dateutil

No known vulnerabilities.

Code changes: none

## tabulate

Package is not used anywhere in the project code.

Code changes: none
