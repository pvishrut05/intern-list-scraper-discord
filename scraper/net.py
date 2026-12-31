import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# some boards (ashby) reject requests that don't send a user agent
HEADERS = {"User-Agent": "intern-list-scraper/0.1"}
TIMEOUT = 30

# retry a few times on flaky errors (timeouts, 429, 5xx) but keep it short.
# worst case is a few seconds of waiting per board, not minutes, so a bad
# day on one site can't drag the action out and burn minutes
_retry = Retry(
    total=3,
    backoff_factor=1,
    status_forcelist=(429, 500, 502, 503, 504),
    allowed_methods=("GET",),
    respect_retry_after_header=False,
)

session = requests.Session()
session.headers.update(HEADERS)
session.mount("https://", HTTPAdapter(max_retries=_retry))


def get_json(url: str, params: dict | None = None):
    resp = session.get(url, params=params, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()
