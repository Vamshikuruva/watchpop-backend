import re
import time
import threading
import requests as http_requests
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests

GOOGLE_CLIENT_ID = "881288169563-1h7o3ocu33tv8f907720ddh6l3n2d6l1.apps.googleusercontent.com"

_session = http_requests.Session()
_cert_lock = threading.Lock()
_cert_cache: dict[str, tuple[float, int, dict[str, str], bytes]] = {}


class _CachedResponse:
    def __init__(self, status: int, headers: dict[str, str], data: bytes):
        self.status = status
        self.headers = headers
        self.data = data


def _extract_max_age(cache_control: str) -> int:
    match = re.search(r"max-age=(\d+)", cache_control or "")
    return int(match.group(1)) if match else 300


def _cached_request(url, method="GET", body=None, headers=None, timeout=None, **kwargs):
    if method.upper() == "GET":
        now = time.monotonic()
        with _cert_lock:
            entry = _cert_cache.get(url)
            if entry and entry[0] > now:
                _, status, cached_headers, cached_data = entry
                return _CachedResponse(status, cached_headers, cached_data)

        resp = _session.request(
            method=method,
            url=url,
            data=body,
            headers=headers,
            timeout=timeout or 10,
            **kwargs,
        )
        resp_headers = dict(resp.headers)
        if resp.status_code == 200:
            max_age = _extract_max_age(resp_headers.get("Cache-Control", ""))
            with _cert_lock:
                _cert_cache[url] = (
                    time.monotonic() + max_age,
                    resp.status_code,
                    resp_headers,
                    resp.content,
                )
        return _CachedResponse(resp.status_code, resp_headers, resp.content)

    return google_requests.Request(session=_session)(
        url=url, method=method, body=body, headers=headers, timeout=timeout, **kwargs
    )


def verify_google_token(token: str):
    return id_token.verify_oauth2_token(
        token,
        _cached_request,
        audience=GOOGLE_CLIENT_ID,
    )
