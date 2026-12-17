# Dependency audit of sample_project

Status: approved by the reviewer after 1 review(s), accepted by the user.

The audit identified security vulnerabilities in 7 out of 9 packages, including risks of remote code execution and arbitrary code execution. These packages (flask, werkzeug, jinja2, pyyaml, pillow, requests, and markdown) are scheduled for upgrade to their lowest safe versions. The unused package 'tabulate' will be removed, while 'python-dateutil' is kept as it is safe and used. The plan includes necessary code updates to handle breaking changes in flask, jinja2, pyyaml, and pillow.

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

CVE-2023-30861 allows cache poisoning. Version 3.1.3 is the lowest safe version.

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
+ app.json = RecipeProvider(app)
```

Advisories: CVE-2023-30861, CVE-2026-27205

## werkzeug

CVE-2024-34069 allows remote code execution. Version 3.1.9 is the lowest safe version.

Code changes: none

Advisories: CVE-2023-23934, CVE-2023-25577, CVE-2023-46136, CVE-2024-34069, CVE-2024-49766 and 5 more

## jinja2

CVE-2024-56326 allows arbitrary code execution. Version 3.1.6 is the lowest safe version.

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

filters.py:6

```diff
- return Markup(markdown.markdown(text))
+ return Markup(markdown.markdown(text))
```

filters.py:9

```diff
- @contextfilter
+ @pass_context
```

Advisories: CVE-2024-22195, CVE-2024-34064, CVE-2024-56326, CVE-2024-56201, CVE-2025-27516

## pyyaml

CVE-2020-14343 allows arbitrary code execution. Version 6.0.1 is the lowest safe version.

Code changes:

recipes.py:14

```diff
- recipe = yaml.load(file)
+ recipe = yaml.load(file, Loader=yaml.SafeLoader)
```

Advisories: CVE-2020-14343

## pillow

CVE-2023-50447 allows arbitrary code execution. Version 13.0.0 is the lowest safe version.

Code changes:

images.py:12

```diff
- image.convert("RGB").resize((320, 240), Image.ANTIALIAS).save(target)
+ image.convert("RGB").resize((320, 240), Image.Resampling.LANCZOS).save(target)
```

Advisories: CVE-2023-50447, PYSEC-2023-175, CVE-2023-4863, CVE-2023-44271, CVE-2024-28219 and 48 more

## requests

CVE-2024-47081 can lead to credential leaks. Version 2.33.0 is the lowest safe version.

Code changes: none

Advisories: CVE-2023-32681, CVE-2024-35195, CVE-2024-47081, CVE-2026-25645

## markdown

CVE-2025-69534 allows denial of service. Version 3.8.1 is the lowest safe version.

Code changes: none

Advisories: CVE-2025-69534

## python-dateutil

No known vulnerabilities and the package is used in the code.

Code changes: none

## tabulate

The package is not used anywhere in the code and has no known vulnerabilities.

Code changes: none
