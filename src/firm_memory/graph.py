"""Read-only Microsoft Graph client: allowlisted hosts, manual redirects, retries, device-code login."""
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .harvest import atomic_write

GRAPH = "https://graph.microsoft.com/v1.0"
LOGIN = "https://login.microsoftonline.com"
ALLOWED_HOSTS = ("login.microsoftonline.com", "graph.microsoft.com")
REDIRECTS = (301, 302, 303, 307, 308)
MAX_TRIES = 5


def check_url(url: str, download: bool = False) -> None:
    u = urllib.parse.urlsplit(url)
    host = u.hostname or ""
    ok = host in ALLOWED_HOSTS or (download and host.endswith(".sharepoint.com"))
    if u.scheme != "https" or not ok or u.username is not None or u.password is not None or u.port is not None:
        raise ValueError(f"host not allowed: {host or u.scheme}")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None  # urllib then raises HTTPError(302...), which Graph handles itself


def _default_opener():
    op = urllib.request.build_opener(_NoRedirect)
    return lambda req, timeout=30: op.open(req, timeout=timeout)


class Graph:
    def __init__(self, token: str, opener=None, sleep=time.sleep):
        self._token, self._open, self._sleep = token, opener or _default_opener(), sleep

    def _request(self, url: str, download: bool = False) -> bytes:
        if url.startswith("/"):
            url = GRAPH + url
        tries = redirects = 0
        while True:
            check_url(url, download)
            headers = {}
            if urllib.parse.urlsplit(url).hostname == "graph.microsoft.com":
                headers["Authorization"] = "Bearer " + self._token
            try:
                with self._open(urllib.request.Request(url, headers=headers), 60) as r:
                    status, hdrs, body = r.status, r.headers, r.read()
            except urllib.error.HTTPError as e:
                status, hdrs, body = e.code, e.headers, b""
            except OSError:  # URLError, timeouts, resets: transient, retried like a 5xx (599 = no HTTP status)
                status, hdrs, body = 599, {}, b""
            if status in REDIRECTS:
                redirects += 1
                loc = hdrs.get("Location")
                if not loc or redirects > MAX_TRIES:
                    raise RuntimeError("bad redirect")
                url = urllib.parse.urljoin(url, loc)
                if not download:
                    check_url(url)  # only downloads may leave graph.microsoft.com
                continue
            if status < 400:
                return body
            tries += 1
            if (status in (429, 503) or status >= 500) and tries < MAX_TRIES:
                ra = hdrs.get("Retry-After")
                wait = min(float(ra), 60) if ra and ra.isdigit() else min(2 ** tries, 60)
                self._sleep(int(wait) if wait == int(wait) else wait)
                continue
            raise RuntimeError(f"Graph request failed: HTTP {status}")

    def get_json(self, url: str) -> dict:
        return json.loads(self._request(url))

    def paged(self, url: str):
        while url:
            page = self.get_json(url)
            yield from page.get("value", [])
            url = page.get("@odata.nextLink")

    def download(self, url: str, dest: Path) -> int:
        data = self._request(url, download=True)
        dest.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(dest, data)
        return len(data)


def _post(opener, url: str, fields: dict) -> dict:
    check_url(url)
    req = urllib.request.Request(url, data=urllib.parse.urlencode(fields).encode(), method="POST")
    try:
        with opener(req, 30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:  # token endpoint reports pending/denied as 400 + JSON
        try:
            return json.loads(e.read())
        except ValueError:
            return {"error": f"http_{e.code}"}


def device_login(tenant, client_id, scopes, opener=None, out=sys.stderr, sleep=time.sleep) -> str:
    opener = opener or _default_opener()
    base = f"{LOGIN}/{urllib.parse.quote(tenant)}/oauth2/v2.0"
    dc = _post(opener, base + "/devicecode", {"client_id": client_id, "scope": scopes})
    if "device_code" not in dc:
        raise RuntimeError("device login failed: " + str(dc.get("error", "unknown")))
    print(dc.get("message") or f"Open {dc.get('verification_uri', '')} and enter code {dc.get('user_code', '')}", file=out)
    interval, waited, limit = dc.get("interval", 5), 0, dc.get("expires_in", 900)
    while waited <= limit:
        sleep(interval)
        waited += interval
        r = _post(opener, base + "/token", {
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
            "client_id": client_id, "device_code": dc["device_code"]})
        if "access_token" in r:
            return r["access_token"]
        err = r.get("error", "unknown")
        if err == "slow_down":
            interval += 5
        elif err != "authorization_pending":
            raise RuntimeError("device login failed: " + str(err))
    raise RuntimeError("device login failed: expired_token")
