import json
import os
import urllib.error

import pytest
from conftest import FIX, read
from firm_memory.harvest import default_user_agent, harvest, resolve

IDX = "https://www.sec.gov/Archives/edgar/full-index/2025/QTR{}/form.idx"
BASE = "https://www.sec.gov/Archives/edgar/data/1606745/000110465925005457"
ASPEN = "https://www.sec.gov/Archives/edgar/data/1897982/000114036125003641"


class FakeFetch:
    """Serves fixtures by URL; anything unknown is a 404, like EDGAR."""

    def __init__(self):
        self.calls = []
        self.pages = {
            IDX.format(1): read("form.idx").encode("latin1"),
            BASE + "/0001104659-25-005457-index.htm": read("filing-index.htm").encode("latin1"),
            ASPEN + "/0001140361-25-003641-index.htm": b"<html>no exhibits</html>",
        }
        for name, _ in __import__("firm_memory.edgar", fromlist=["x"]).parse_filing_index(read("filing-index.htm")):
            self.pages[f"{BASE}/{name}"] = read("exhibit.htm").encode("latin1") if name.endswith("c2.htm") \
                else b"<html><p>letter</p></html>"
        for i in (1, 2, 3):
            self.pages[f"{BASE}/tm251763d2_ex99-c2img00{i}.jpg"] = b"\xff\xd8jpg"

    def __call__(self, url):
        self.calls.append(url)
        if url not in self.pages:
            raise urllib.error.HTTPError(url, 404, "Not Found", None, None)
        return self.pages[url]


def manifest(root):
    return [json.loads(l) for l in (root / "edgar/manifest.jsonl").read_text().splitlines()]


def test_harvest_writes_files_and_manifest(tmp_path):
    fake = FakeFetch()
    n = harvest([2025], None, tmp_path, fake)
    m = manifest(tmp_path)
    assert n == len(m) > 0
    deck = next(r for r in m if r["images"])
    assert deck["source"] == "official" and deck["form"] == "SC 13E3" and deck["company"].startswith("Liberty")
    assert deck["url"] == BASE + "/tm251763d2_ex99-c2.htm" and len(deck["images"]) == 3
    assert (tmp_path / "edgar/0001104659-25-005457/tm251763d2_ex99-c2/tm251763d2_ex99-c2img001.jpg").exists()


def test_text_only_exhibit_recorded_without_images(tmp_path):
    harvest([2025], None, tmp_path, FakeFetch())
    assert any(r["images"] == [] for r in manifest(tmp_path))


def test_harvest_is_idempotent(tmp_path):
    fake = FakeFetch()
    harvest([2025], None, tmp_path, fake)
    before = len(fake.calls)
    assert harvest([2025], None, tmp_path, fake) == 0
    assert not any(u.endswith(".jpg") or "ex99" in u for u in fake.calls[before:])


def test_deals_limit_counts_filings_with_exhibits(tmp_path):
    harvest([2025], 1, tmp_path, FakeFetch())
    assert {r["accession"] for r in manifest(tmp_path)} == {"0001104659-25-005457"}


def test_failing_image_skips_only_its_exhibit(tmp_path, capsys):
    fake = FakeFetch()
    del fake.pages[f"{BASE}/tm251763d2_ex99-c2img002.jpg"]  # EDGAR keeps answering 404/504 for one image
    harvest([2025], None, tmp_path, fake)
    m = manifest(tmp_path)
    assert m and not any(r["exhibit"].endswith("c2.htm") for r in m)  # no manifest line: retried next run
    assert "img002" in capsys.readouterr().err


def test_filing_listed_twice_is_harvested_once_under_its_subject(tmp_path):
    fake = FakeFetch()
    # form.idx lists a 13E-3 once per filer: the buyer's row must not duplicate the deal.
    fake.pages[IDX.format(1)] += (b"SC 13E3          Zeta Buyer LP                                                 9999999     "
                                  b"2025-01-23  edgar/data/9999999/0001104659-25-005457.txt         \n")
    harvest([2025], None, tmp_path, fake)
    m = [r for r in manifest(tmp_path) if r["accession"] == "0001104659-25-005457"]
    assert len(m) == len({r["exhibit"] for r in m}) > 0
    assert {r["cik"] for r in m} == {"1606745"}


def test_missing_quarter_is_skipped(tmp_path):
    fake = FakeFetch()
    harvest([2025], None, tmp_path, fake)
    assert IDX.format(4) in fake.calls


def test_resolve_absolute_and_relative():
    b = "https://www.sec.gov/Archives/edgar/data/1/2"
    assert resolve(b, "a.jpg") == b + "/a.jpg"
    assert resolve(b, "/Archives/x.jpg") == "https://www.sec.gov/Archives/x.jpg"


def test_default_user_agent_is_generic(monkeypatch):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    assert default_user_agent() == "firm-memory-research admin@example.com"
    monkeypatch.setenv("SEC_USER_AGENT", "Other x@y.org")
    assert default_user_agent() == "Other x@y.org"


class FakeResp:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self.body


def flaky_urlopen(errors):
    calls = []

    def urlopen(req, timeout=None):
        calls.append(req.full_url)
        if len(calls) <= len(errors):
            raise errors[len(calls) - 1]
        return FakeResp(b"ok")
    return urlopen, calls


def test_fetcher_retries_transient_errors(monkeypatch):
    from firm_memory import harvest as h
    urlopen, calls = flaky_urlopen([urllib.error.HTTPError("u", 503, "x", None, None),
                                    urllib.error.URLError("timeout")])
    monkeypatch.setattr(h.urllib.request, "urlopen", urlopen)
    assert h.RateLimitedFetcher("ua", per_second=1000, backoff=0)("https://x") == b"ok"
    assert len(calls) == 3


def test_fetcher_does_not_retry_404(monkeypatch):
    from firm_memory import harvest as h
    urlopen, calls = flaky_urlopen([urllib.error.HTTPError("u", 404, "x", None, None)])
    monkeypatch.setattr(h.urllib.request, "urlopen", urlopen)
    with pytest.raises(urllib.error.HTTPError):
        h.RateLimitedFetcher("ua", per_second=1000, backoff=0)("https://x")
    assert len(calls) == 1


def test_interrupted_write_leaves_no_partial_file(monkeypatch, tmp_path):
    from firm_memory import harvest as h

    def boom(src, dst):
        raise KeyboardInterrupt

    monkeypatch.setattr(h.os, "replace", boom)
    with pytest.raises(KeyboardInterrupt):
        h.atomic_write(tmp_path / "img.jpg", b"data")
    assert not (tmp_path / "img.jpg").exists()


@pytest.mark.skipif(os.name != "posix", reason="POSIX file modes")
def test_atomic_write_uses_private_unique_files(tmp_path):
    from firm_memory.harvest import atomic_write

    path = tmp_path / "records.json"
    prior = tmp_path / "records.json.tmp"
    prior.write_bytes(b"other writer")
    atomic_write(path, b"first")
    atomic_write(path, b"second")
    assert path.read_bytes() == b"second"
    assert path.stat().st_mode & 0o777 == 0o600
    assert prior.read_bytes() == b"other writer"


def test_atomic_write_cleans_up_failed_writes(tmp_path):
    from firm_memory.harvest import atomic_write

    path = tmp_path / "records.json"
    path.write_bytes(b"original")
    with pytest.raises(TypeError):
        atomic_write(path, "invalid")
    assert list(tmp_path.iterdir()) == [path]
    assert path.read_bytes() == b"original"
