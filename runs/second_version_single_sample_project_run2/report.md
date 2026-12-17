# Dependency audit of sample_project

Status: made by a single agent without a reviewer, accepted by the user.

Upgraded several packages to resolve critical security vulnerabilities, including Remote Code Execution (RCE) risks in Pillow, PyYAML, and Jinja2, as well as various DoS and information leak vulnerabilities in Flask, Werkzeug, and Requests. The upgrade of Flask required implementing a new JSON provider to replace the deprecated JSONEncoder. Jinja2 updates necessitated moving Markup to markupsafe and renaming contextfilter to pass_context. Pillow and PyYAML updates required API changes to ensure compatibility and security.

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
| tabulate | 0.9.0 | keep | - | 0 -> 0 |

## flask

Vulnerabilities CVE-2023-30861 (caching data for other clients) and CVE-2026-27205 (incorrect Vary header). Fixed in 3.1.3.

Code changes:

app.py:4

```diff
- from flask.json import JSONEncoder
+ from flask.json.provider import DefaultJSONProvider
```

app.py:21

```diff
- class RecipeEncoder(JSONEncoder):
+ class RecipeProvider(DefaultJSONProvider):
```

app.py:22

```diff
- def default(self, value):
+ def default(self, obj):
```

app.py:23

```diff
- if isinstance(value, date):
+ if isinstance(obj, date):
```

app.py:24

```diff
- return value.isoformat()
+ return obj.isoformat()
```

app.py:25

```diff
- return super().default(value)
+ return super().default(obj)
```

app.py:29

```diff
- app.json_encoder = RecipeEncoder
+ app.json_provider_class = RecipeProvider
```

Advisories: CVE-2023-30861, CVE-2026-27205

## werkzeug

Multiple vulnerabilities including CVE-2024-34069 (RCE in debugger) and CVE-2024-49767 (DoS). Fixed in 3.1.9.

Code changes: none

Advisories: CVE-2023-23934, CVE-2023-25577, CVE-2023-46136, CVE-2024-34069, CVE-2024-49766 and 5 more

## jinja2

Vulnerabilities CVE-2024-56326 and CVE-2025-27516 (sandbox bypass/RCE). Fixed in 3.1.6.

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

CVE-2020-14343 allows arbitrary code execution via untrusted YAML. Fixed in 6.0.1.

Code changes:

recipes.py:14

```diff
- recipe = yaml.load(file)
+ recipe = yaml.load(file, Loader=yaml.SafeLoader)
```

Advisories: CVE-2020-14343

## pillow

Many vulnerabilities including CVE-2023-50447 (RCE) and CVE-2024-28219 (buffer overflow). Fixed in 13.0.0.

Code changes:

images.py:12

```diff
- image.convert("RGB").resize((320, 240), Image.ANTIALIAS).save(target)
+ image.convert("RGB").resize((320, 240), Image.Resampling.LANCZOS).save(target)
```

Advisories: CVE-2023-50447, PYSEC-2023-175, CVE-2023-4863, CVE-2023-44271, CVE-2024-28219 and 48 more

## requests

Vulnerabilities CVE-2023-32681 (credential leak) and CVE-2026-25645 (predictable temp files). Fixed in 2.33.0.

Code changes: none

Advisories: CVE-2023-32681, CVE-2024-35195, CVE-2024-47081, CVE-2026-25645

## markdown

CVE-2025-69534 causes unhandled AssertionError (DoS). Fixed in 3.8.1.

Code changes: none

Advisories: CVE-2025-69534

## python-dateutil

No known vulnerabilities.

Code changes: none

## tabulate

No known vulnerabilities.

Code changes: none
