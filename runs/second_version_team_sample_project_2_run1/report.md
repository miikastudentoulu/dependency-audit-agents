# Dependency audit of sample_project_2

Status: approved by the reviewer after 1 review(s), accepted by the user.

The audit identified critical vulnerabilities in Django, urllib3, and PyJWT, all of which are upgraded to their lowest safe versions. Colorama was identified as unused and scheduled for removal, while tzlocal remains unchanged as it is secure. The plan includes necessary code adjustments for API changes in the upgraded packages to ensure project stability.

| Package | Now | Decision | New version | Known vulnerabilities |
|---|---|---|---|---|
| django | 3.2.0 | upgrade | 5.2.20 | 38 -> 0 |
| urllib3 | 1.26.5 | upgrade | 2.8.0 | 10 -> 0 |
| pyjwt | 1.7.1 | upgrade | 2.15.0 | 12 -> 0 |
| tzlocal | 5.2 | keep | - | 0 -> 0 |
| colorama | 0.4.6 | remove | - | 0 -> 0 |

## django

Fixes a critical SQL injection vulnerability (CVE-2021-35042) that allows an attacker to manipulate queries. Version 5.2.20 is the lowest safe version.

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

Advisories: CVE-2021-32052, CVE-2021-33203, CVE-2021-35042, CVE-2021-31542, CVE-2021-45116 and 33 more

## urllib3

Fixes a vulnerability (CVE-2024-37891) that leaks the Proxy-Authorization header. Version 2.8.0 is the lowest safe version.

Code changes:

links.py:4

```diff
- RETRIES = Retry(total=3, backoff_factor=0.5, method_whitelist=["GET", "HEAD"])
+ RETRIES = Retry(total=3, backoff_factor=0.5, allowed_methods=["GET", "HEAD"])
```

Advisories: CVE-2024-37891, CVE-2023-43804, CVE-2023-45803, CVE-2025-50181, CVE-2025-66418 and 5 more

## pyjwt

Fixes an algorithm confusion vulnerability (CVE-2022-29217) that can allow attackers to bypass signature verification. Version 2.15.0 is the lowest safe version.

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

No known vulnerabilities and an upgrade provides no clear benefit.

Code changes: none

## colorama

The package is not used anywhere in the project code.

Code changes: none
