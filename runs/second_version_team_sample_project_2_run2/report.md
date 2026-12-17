# Dependency audit of sample_project_2

Status: approved by the reviewer after 1 review(s), accepted by the user.

The audit identified critical security vulnerabilities in django, urllib3, and pyjwt, which have been slated for upgrades to their lowest safe versions (5.2.20, 2.8.0, and 2.15.0 respectively). These upgrades require specific code changes involving deprecated function names and return type changes, which have been verified by the code and review analysts. The unused package colorama will be removed, while tzlocal remains unchanged as it is secure.

| Package | Now | Decision | New version | Known vulnerabilities |
|---|---|---|---|---|
| django | 3.2.0 | upgrade | 5.2.20 | 38 -> 0 |
| urllib3 | 1.26.5 | upgrade | 2.8.0 | 10 -> 0 |
| pyjwt | 1.7.1 | upgrade | 2.15.0 | 12 -> 0 |
| tzlocal | 5.2 | keep | - | 0 -> 0 |
| colorama | 0.4.6 | remove | - | 0 -> 0 |

## django

Version 3.2.0 is vulnerable to SQL injection (CVE-2021-35042). Upgraded to 5.2.20 as the lowest safe version.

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

Advisories: CVE-2021-32052, CVE-2021-33203, CVE-2021-35042, CVE-2021-31542, CVE-2021-45116 and 33 more

## urllib3

Version 1.26.5 leaks Proxy-Authorization headers (CVE-2024-37891). Upgraded to 2.8.0 as the lowest safe version.

Code changes:

links.py:4

```diff
- RETRIES = Retry(total=3, backoff_factor=0.5, method_whitelist=["GET", "HEAD"])
+ RETRIES = Retry(total=3, backoff_factor=0.5, allowed_methods=["GET", "HEAD"])
```

Advisories: CVE-2024-37891, CVE-2023-43804, CVE-2023-45803, CVE-2025-50181, CVE-2025-66418 and 5 more

## pyjwt

Version 1.7.1 is prone to algorithm confusion security bypass (CVE-2022-29217). Upgraded to 2.15.0 as the lowest safe version.

Code changes:

tokens.py:10

```diff
- return jwt.encode({"user": user, "exp": expires}, os.environ["TOKEN_KEY"], algorithm="HS256").decode("utf-8")
+ return jwt.encode({"user": user, "exp": expires}, os.environ["TOKEN_KEY"], algorithm="HS256")
```

Advisories: CVE-2022-29217, CVE-2026-32597, CVE-2025-45768, CVE-2026-48526, CVE-2026-48522 and 7 more

## tzlocal

No known vulnerabilities and no clear benefit to upgrading.

Code changes: none

## colorama

Package is not used anywhere in the project code.

Code changes: none
