# Dependency audit of sample_project_2

Status: approved by the reviewer after 1 review(s), accepted by the user.

Upgraded django, urllib3, and pyjwt to their lowest safe versions to resolve critical vulnerabilities including SQL injection, credential leakage, and token bypass. Removed the unused package colorama and kept tzlocal as it is used and secure. All code changes required by these upgrades have been analyzed and verified by the reviewer.

| Package | Now | Decision | New version | Known vulnerabilities |
|---|---|---|---|---|
| django | 3.2.0 | upgrade | 5.2.20 | 39 -> 0 |
| urllib3 | 1.26.5 | upgrade | 2.8.0 | 10 -> 0 |
| pyjwt | 1.7.1 | upgrade | 2.15.0 | 12 -> 0 |
| tzlocal | 5.2 | keep | - | 0 -> 0 |
| colorama | 0.4.6 | remove | - | 0 -> 0 |

## django

Fixes SQL injection vulnerability (CVE-2021-35042) which could allow an attacker to manipulate database queries. Version 5.2.20 is the lowest safe version.

Code changes:

forms.py:2

```diff
- from django.utils.translation import ugettext_lazy as _
+ from django.utils.translation import gettext_lazy as _
```

urls.py:1

```diff
- from django.conf.urls import url
+ from django.urls import re_path
```

urls.py:13

```diff
- urlpatterns = [url(r"^status/$", status)]
+ urlpatterns = [re_path(r"^status/$", status)]
```

Advisories: CVE-2021-32052, CVE-2021-33203, CVE-2021-35042, CVE-2021-31542, CVE-2021-45116 and 34 more

## urllib3

Fixes credential leakage vulnerability (CVE-2024-37891) where credentials might be sent to the wrong host. Version 2.8.0 is the lowest safe version.

Code changes:

links.py:4

```diff
- RETRIES = Retry(total=3, backoff_factor=0.5, method_whitelist=["GET", "HEAD"])
+ RETRIES = Retry(total=3, backoff_factor=0.5, allowed_methods=["GET", "HEAD"])
```

Advisories: CVE-2024-37891, CVE-2023-43804, CVE-2023-45803, CVE-2025-50181, CVE-2025-66418 and 5 more

## pyjwt

Fixes algorithm confusion/bypass vulnerability (CVE-2022-29217) allowing attackers to bypass token verification. Version 2.15.0 is the lowest safe version.

Code changes:

tokens.py:14

```diff
- return jwt.decode(token, os.environ["TOKEN_KEY"])["user"]
+ return jwt.decode(token, os.environ["TOKEN_KEY"], algorithms=["HS256"])["user"]
```

Advisories: CVE-2022-29217, CVE-2026-32597, CVE-2025-45768, CVE-2026-48526, CVE-2026-48522 and 7 more

## tzlocal

Package is used and has no known vulnerabilities.

Code changes: none

## colorama

Package is not used in the code and has no known vulnerabilities.

Code changes: none
