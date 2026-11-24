import io
import json
import urllib.error
from pathlib import Path

import pytest

from firm_memory import graph as g


class Resp:
    def __init__(self, body=b"", status=200, headers=None, url=""):
        self.body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.status, self.headers, self._url = status, headers or {}, url

    def read(self):
        return self.body

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def http_error(code, headers=None, body=b"{}"):
    return urllib.error.HTTPError("u", code, "x", headers or {}, io.BytesIO(body))


class Fake:
    """Replays queued responses (or raises queued exceptions); records requests."""

    def __init__(self, *queue):
        self.queue, self.reqs = list(queue), []

    def __call__(self, req, timeout=30):
        self.reqs.append(req)
        item = self.queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def test_check_url_allowlist():
    g.check_url("https://graph.microsoft.com/v1.0/me")
    g.check_url("https://login.microsoftonline.com/t/oauth2/v2.0/token")
    for bad in ["http://graph.microsoft.com/x", "https://evil.com/x", "https://graph.microsoft.com.evil.com/x",
                "https://x.sharepoint.com/f", "ftp://graph.microsoft.com/x"]:
        with pytest.raises(ValueError):
            g.check_url(bad)
    g.check_url("https://contoso.sharepoint.com/f", download=True)
    with pytest.raises(ValueError):
        g.check_url("https://evilsharepoint.com/f", download=True)


@pytest.mark.parametrize("bad", ["https://u:p@graph.microsoft.com/x", "https://u@graph.microsoft.com/x",
                                 "https://graph.microsoft.com:443/x", "https://graph.microsoft.com:8443/x"])
def test_check_url_rejects_userinfo_and_port(bad):
    with pytest.raises(ValueError):
        g.check_url(bad)


def test_network_errors_retried_like_5xx():
    f = Fake(urllib.error.URLError("x"), TimeoutError(), Resp({"ok": 1}))
    assert g.Graph("tok", f, sleep=lambda s: None).get_json("/a") == {"ok": 1}
    f = Fake(*[ConnectionResetError() for _ in range(9)])
    with pytest.raises(RuntimeError) as e:
        g.Graph("tok", f, sleep=lambda s: None).get_json("/a")
    assert len(f.reqs) == 5 and "tok" not in str(e.value)


def test_device_login_message_fallback():
    f = Fake(Resp({"device_code": "DC", "user_code": "UC", "verification_uri": "https://v/x", "interval": 1}),
             Resp({"access_token": "T"}))
    out = io.StringIO()
    g.device_login("t", "c", "s", f, out, lambda s: None)
    assert "Open https://v/x and enter code UC" in out.getvalue()


def test_paged_follows_next_link():
    nxt = "https://graph.microsoft.com/v1.0/a?page=2"
    f = Fake(Resp({"value": [1, 2], "@odata.nextLink": nxt}), Resp({"value": [3]}))
    assert list(g.Graph("tok", f).paged("/a")) == [1, 2, 3]
    assert f.reqs[0].full_url == g.GRAPH + "/a" and f.reqs[1].full_url == nxt
    assert f.reqs[0].get_header("Authorization") == "Bearer tok"


def test_retry_after_429_then_ok():
    waits = []
    f = Fake(http_error(429, {"Retry-After": "7"}), http_error(503, {"Retry-After": "500"}), Resp({"ok": 1}))
    assert g.Graph("tok", f, sleep=waits.append).get_json("/a") == {"ok": 1}
    assert waits == [7, 60]
    f = Fake(*[http_error(429, {"Retry-After": "1"}) for _ in range(9)])
    with pytest.raises(RuntimeError) as e:
        g.Graph("tok", f, sleep=lambda s: None).get_json("/a")
    assert len(f.reqs) == 5 and "tok" not in str(e.value)


def test_download_redirect_drops_auth_header(tmp_path: Path):
    loc = "https://contoso.sharepoint.com/blob"
    f = Fake(http_error(302, {"Location": loc}), Resp(b"PPTX", url=loc))
    n = g.Graph("tok", f).download("/drives/d/items/i/content", tmp_path / "a.pptx")
    assert n == 4 and (tmp_path / "a.pptx").read_bytes() == b"PPTX"
    assert f.reqs[0].get_header("Authorization") == "Bearer tok"
    assert f.reqs[1].full_url == loc and f.reqs[1].get_header("Authorization") is None
    # redirect off the allowlist is refused
    f = Fake(Resp(b"", 302, {"Location": "https://evil.com/x"}))
    with pytest.raises(ValueError):
        g.Graph("tok", f).download("/x", tmp_path / "b")
    # get_json never follows redirects to sharepoint
    f = Fake(http_error(302, {"Location": loc}))
    with pytest.raises(ValueError):
        g.Graph("tok", f).get_json("/x")


def test_default_opener_does_not_follow_redirects():
    assert g._NoRedirect().redirect_request(None, None, 302, "", {}, "https://evil.com") is None


def login(*tokens):
    dc = Resp({"device_code": "DC", "user_code": "U", "message": "go enter U", "interval": 5, "expires_in": 900})
    return Fake(dc, *tokens)


def test_device_login_polls_until_token():
    pend = http_error(400, body=b'{"error":"authorization_pending"}')
    slow = http_error(400, body=b'{"error":"slow_down"}')
    f = login(pend, slow, Resp({"access_token": "SECRET"}))
    out, waits = io.StringIO(), []
    assert g.device_login("t", "c", "Files.Read.All", f, out, waits.append) == "SECRET"
    assert waits == [5, 5, 10]
    assert f.reqs[0].full_url == "https://login.microsoftonline.com/t/oauth2/v2.0/devicecode"
    assert b"device_code=DC" in f.reqs[1].data and b"urn%3Aietf" in f.reqs[1].data
    assert "go enter U" in out.getvalue()


@pytest.mark.parametrize("err", ["access_denied", "expired_token"])
def test_device_login_denied_raises(err):
    f = login(http_error(400, body=json.dumps({"error": err}).encode()))
    with pytest.raises(RuntimeError, match=err):
        g.device_login("t", "c", "s", f, io.StringIO(), lambda s: None)


def test_token_never_printed():
    f = login(Resp({"access_token": "SECRET-TOKEN"}))
    out = io.StringIO()
    g.device_login("t", "c", "s", f, out, lambda s: None)
    assert "SECRET-TOKEN" not in out.getvalue()
    f = Fake(http_error(500), http_error(500), http_error(500), http_error(500), http_error(500))
    with pytest.raises(RuntimeError) as e:
        g.Graph("SECRET-TOKEN", f, sleep=lambda s: None).get_json("/a")
    assert "SECRET-TOKEN" not in str(e.value)
