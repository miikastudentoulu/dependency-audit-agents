import urllib3
from urllib3.util.retry import Retry

RETRIES = Retry(total=3, backoff_factor=0.5, method_whitelist=["GET", "HEAD"])
POOL = urllib3.PoolManager(retries=RETRIES, timeout=10)


def check_link(link):
    response = POOL.request("HEAD", link)
    return response.status < 400
