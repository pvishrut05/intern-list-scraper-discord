import requests

# some boards (ashby) reject requests that don't send a user agent
HEADERS = {"User-Agent": "intern-list-scraper/0.1"}
TIMEOUT = 30


def get_json(url: str, params: dict | None = None):
    resp = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()
