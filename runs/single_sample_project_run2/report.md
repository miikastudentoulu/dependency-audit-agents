# Dependency audit of sample_project

Status: made by a single agent without a reviewer, accepted by the user.

Upgraded multiple packages to resolve critical security vulnerabilities, including arbitrary code execution in PyYAML, Pillow, and Jinja2, and remote code execution in Werkzeug. Fixed breaking changes in Flask (JSON provider), Jinja2 (Markup and contextfilter), PyYAML (SafeLoader), and Pillow (Resampling). Removed the unused tabulate package and kept python-dateutil as it has no known vulnerabilities.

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

CVE-2026-27205 allows an attacker to bypass cache headers and potentially see data intended for another client. Version 3.1.3 is the lowest safe version.

Code changes:

app.py:4

```diff
- from flask.json import JSONEncoder
+ from flask.json.provider import DefaultJSONProvider
```

app.py:21

```diff
- class RecipeEncoder(JSONEncoder):
+ class RecipeEncoder(DefaultJSONProvider):
```

app.py:25

```diff
- return super().default(value)
+ return super().default(value)
```

app.py:29

```diff
- app.json_encoder = RecipeEncoder
+ app.json = RecipeEncoder(app)
```

Advisories: CVE-2023-30861, CVE-2026-27205

## werkzeug

Multiple vulnerabilities including CVE-2024-34069 which allows remote code execution in the debugger. Version 3.1.9 is the lowest safe version.

Code changes: none

Advisories: CVE-2023-23934, CVE-2023-25577, CVE-2023-46136, CVE-2024-34069, CVE-2024-49766 and 5 more

## jinja2

CVE-2025-27516 allows an attacker to execute arbitrary code in a sandboxed environment. Version 3.1.6 is the lowest safe version.

Code changes:

filters.py:2

```diff
- from jinja2 import Markup, contextfilter
+ from markupsafe import Markup
```

filters.py:2

```diff
- from jinja2 import Markup, contextfilter
+ from jinja2 import pass_context
```

filters.py:9

```diff
- @contextfilter
+ @pass_context
```

Advisories: CVE-2024-22195, CVE-2024-34064, CVE-2024-56326, CVE-2024-56201, CVE-2025-27516

## pyyaml

CVE-2020-14343 allows arbitrary code execution when processing untrusted YAML. Version 6.0.1 is the lowest safe version.

Code changes:

recipes.py:14

```diff
- recipe = yaml.load(file)
+ recipe = yaml.load(file, Loader=yaml.SafeLoader)
```

Advisories: CVE-2020-14343

## pillow

Numerous vulnerabilities including CVE-2023-50447 which allows arbitrary code execution. Version 13.0.0 is the lowest safe version.

Code changes:

images.py:12

```diff
- image.convert("RGB").resize((320, 240), Image.ANTIALIAS).save(target)
+ image.convert("RGB").resize((320, 240), Image.Resampling.LANCZOS).save(target)
```

Advisories: CVE-2023-50447, PYSEC-2023-175, CVE-2023-4863, CVE-2023-44271, CVE-2024-28219 and 48 more

## requests

CVE-2026-25645 allows an attacker to overwrite files via a predictable filename when extracting zip archives. Version 2.33.0 is the lowest safe version.

Code changes: none

Advisories: CVE-2023-32681, CVE-2024-35195, CVE-2024-47081, CVE-2026-25645

## markdown

CVE-2025-69534 allows a denial of service via malformed HTML-like sequences. Version 3.8.1 is the lowest safe version.

Code changes: none

Advisories: CVE-2025-69534

## python-dateutil

No known vulnerabilities.

Code changes: none

## tabulate

Package is not used in the code.

Code changes: none
