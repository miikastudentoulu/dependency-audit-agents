# Dependency audit of sample_project_2

Status: made by a single agent without a reviewer, accepted by the user.

Upgraded django, urllib3, and pyjwt to their lowest safe versions to resolve multiple critical vulnerabilities, including SQL injection, directory traversal, and authentication bypasses. Code changes were necessary for django's translation and URL routing, urllib3's Retry configuration, and pyjwt's encode/decode API. tzlocal and colorama were kept at their current versions as no vulnerabilities were found.

| Package | Now | Decision | New version | Known vulnerabilities |
|---|---|---|---|---|
| django | 3.2.0 | upgrade | 5.2.20 | 38 -> 0 |
| urllib3 | 1.26.5 | upgrade | 2.8.0 | 10 -> 0 |
| pyjwt | 1.7.1 | upgrade | 2.15.0 | 12 -> 0 |
| tzlocal | 5.2 | keep | - | 0 -> 0 |
| colorama | 0.4.6 | keep | - | 0 -> 0 |

## django

The current version has 38 vulnerabilities, including SQL injection (CVE-2021-35042) and directory traversal (CVE-2021-33203). Version 5.2.20 is the lowest safe version.

Code changes:

forms.py:2

```diff
- from django.utils.translation import ugettext_lazy as _
+ from django.utils.translation import gettext_lazy as _
```

urls.py:1

```diff
- from django.conf.urls import url
+ from django.urls import re_path as url
```

urls.py:13

```diff
- urlpatterns = [url(r"^status/$", status)]
+ urlpatterns = [url(r"^status/$", status)]
```

Advisories: CVE-2021-32052, CVE-2021-33203, CVE-2021-35042, CVE-2021-31542, CVE-2021-45116 and 33 more

## urllib3

The current version has 10 vulnerabilities, including potential credential leaks and redirect issues (CVE-2024-37891, CVE-2025-50181). Version 2.8.0 is the lowest safe version.

Code changes:

links.py:4

```diff
- RETRIES = Retry(total=3, backoff_factor=0.5, method_whitelist=["GET", "HEAD"])
+ RETRIES = Retry(total=3, backoff_factor=0.5, allowed_methods=["GET", "HEAD"])
```

Advisories: CVE-2024-37891, CVE-2023-43804, CVE-2023-45803, CVE-2025-50181, CVE-2025-66418 and 5 more

## pyjwt

The current version has 12 vulnerabilities, including key confusion and lack of critical header validation (CVE-2022-29217, CVE-2026-32597). Version 2.15.0 is the lowest safe version.

Code changes:

tokens.py:10

```diff
- return jwt.encode({"user": user, "exp": expires}, os.environ["TOKEN_KEY"], algorithm="HS256").decode("utf-8")
+ return jwt.encode({"user": user, "exp": expires}, os.environ["TOKEN_KEY"], algorithm="HS256")
```

tokens.py:14

```diff
- return jwt.decode(token, os.environ["TOKEN_KEY"])["user"]
+ return jwt.decode(token, os.environ["TOKEN_KEY"], algorithms=["HS256"])["user"]
```

Advisories: CVE-2022-29217, CVE-2026-32597, CVE-2025-45768, CVE-2026-48526, CVE-2026-48522 and 7 more

## tzlocal

No known vulnerabilities and no clear benefit to upgrading.

Code changes: none

## colorama

No known vulnerabilities and no clear benefit to upgrading.

Code changes: none
