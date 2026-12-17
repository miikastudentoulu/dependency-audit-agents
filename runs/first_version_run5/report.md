# Dependency audit of sample_project

Status: approved by the reviewer after 1 review(s), accepted by the user.

Upgraded 7 packages to their lowest safe versions to resolve critical vulnerabilities including remote code execution and arbitrary code execution. One unused package (tabulate) was removed, and python-dateutil was kept as it is secure. Necessary code changes were identified for flask, jinja2, pyyaml, and pillow to maintain compatibility with the newer versions.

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

Vulnerable to cache poisoning/leakage (CVE-2023-30861). Lowest safe version is 3.1.3.

Code changes: app.py:29 - Replace `app.json_encoder` with a custom JSON provider or `app.json_provider_class`.

Advisories: CVE-2023-30861, CVE-2026-27205

## werkzeug

Vulnerable to remote code execution (CVE-2024-34069). Lowest safe version is 3.1.9.

Code changes: none

Advisories: CVE-2023-23934, CVE-2023-25577, CVE-2023-46136, CVE-2024-34069, CVE-2024-49766 and 5 more

## jinja2

Vulnerable to arbitrary code execution (CVE-2024-56326). Lowest safe version is 3.1.6.

Code changes: filters.py:2, 6 - Import `Markup` from `markupsafe` instead of `jinja2`.

Advisories: CVE-2024-22195, CVE-2024-34064, CVE-2024-56326, CVE-2024-56201, CVE-2025-27516

## pyyaml

Vulnerable to arbitrary code execution (CVE-2020-14343). Lowest safe version is 6.0.1.

Code changes: recipes.py:14 - Replace `yaml.load(file)` with `yaml.safe_load(file)`.

Advisories: CVE-2020-14343

## pillow

Vulnerable to arbitrary code execution (CVE-2023-50447). Lowest safe version is 13.0.0.

Code changes: images.py:12 - Replace `Image.ANTIALIAS` with `Image.Resampling.LANCZOS`.

Advisories: CVE-2023-50447, PYSEC-2023-175, CVE-2023-4863, CVE-2023-44271, CVE-2024-28219 and 48 more

## requests

Vulnerable to credential leak (CVE-2024-47081). Lowest safe version is 2.33.0.

Code changes: none

Advisories: CVE-2023-32681, CVE-2024-35195, CVE-2024-47081, CVE-2026-25645

## markdown

Vulnerable to denial of service (CVE-2025-69534). Lowest safe version is 3.8.1.

Code changes: none

Advisories: CVE-2025-69534

## python-dateutil

No known vulnerabilities.

Code changes: none

## tabulate

Package is not used anywhere in the project code.

Code changes: none
