"""Download board-book exhibits and their slide images from SEC EDGAR, with provenance."""
import json
import os
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin

from .edgar import filing_base_url, parse_exhibit_images, parse_filing_index, parse_form_idx

INDEX = "https://www.sec.gov/Archives/edgar/full-index/{year}/QTR{q}/form.idx"


def default_user_agent() -> str:
    # The SEC asks for a contact; never put a personal one in code.
    return os.environ.get("SEC_USER_AGENT", "firm-memory-research admin@example.com")


class RateLimitedFetcher:
    """GET with a fixed User-Agent, at most `per_second` requests (SEC fair access allows 10)."""

    def __init__(self, user_agent: str, per_second: float = 8):
        self.user_agent, self.gap, self.last = user_agent, 1 / per_second, 0.0
        self.lock = threading.Lock()

    def __call__(self, url: str) -> bytes:
        with self.lock:
            time.sleep(max(0.0, self.last + self.gap - time.monotonic()))
            self.last = time.monotonic()
        req = urllib.request.Request(url, headers={"User-Agent": self.user_agent})
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read()


def resolve(base_url: str, src: str) -> str:
    return urljoin(base_url + "/", src)


def harvest(years: list[int], deals: int | None, root: Path, fetch: Callable[[str], bytes]) -> int:
    """Download every (c) exhibit of 13E-3 filings in `years`, newest first; return exhibits newly saved.

    `deals` stops after that many filings that have at least one (c) exhibit.
    """
    out = Path(root) / "edgar"
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / "manifest.jsonl"
    done = set()
    if manifest.exists():
        done = {(r["accession"], r["exhibit"]) for r in map(json.loads, manifest.read_text().splitlines())}

    filings = []
    for year in years:
        for q in (1, 2, 3, 4):
            try:
                filings += parse_form_idx(fetch(INDEX.format(year=year, q=q)).decode("latin1"))
            except urllib.error.HTTPError as e:
                if e.code != 404:  # a future quarter has no index yet
                    raise
    filings.sort(key=lambda f: f.date, reverse=True)

    saved = seen = 0
    for f in filings:
        if deals is not None and seen >= deals:
            break
        base = filing_base_url(f)
        exhibits = parse_filing_index(fetch(f"{base}/{f.accession}-index.htm").decode("latin1"))
        if not exhibits:
            continue
        seen += 1
        for name, etype in exhibits:
            if (f.accession, name) in done:
                continue
            url = f"{base}/{name}"
            html = fetch(url).decode("latin1")
            folder = out / f.accession / Path(name).stem
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "exhibit.htm").write_text(html, encoding="latin1")
            images = parse_exhibit_images(html)
            for src in images:
                target = folder / Path(src).name
                if not target.exists():
                    target.write_bytes(fetch(resolve(base, src)))
            # Manifest line last: an interrupted exhibit is redone on the next run.
            row = {"accession": f.accession, "form": f.form, "company": f.company, "cik": f.cik,
                   "date": f.date, "exhibit": name, "type": etype, "url": url,
                   "images": [Path(s).name for s in images], "source": "official",
                   "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            with manifest.open("a") as m:
                m.write(json.dumps(row) + "\n")
            saved += 1
    return saved
