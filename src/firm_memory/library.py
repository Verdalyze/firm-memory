"""Visual library: one entry per common board-book slide type, built from public board books (no images, no bank names)."""
import json
import re
import statistics
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
from itertools import groupby
from pathlib import Path

from .harvest import atomic_write
from .pack import BANKS, _banks, _load, _rx, _split_banks, design_slides, excluded_ciks, train_slides
from .reference_firms import FIRMS, identify

MIN_SLIDES, MIN_BANKS = 5, 2


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def recipe_for(pack_text: str, name: str) -> str | None:
    n = " ".join(name.lower().split())
    if len(n) < 4:
        return None
    found = []
    for sec in re.split(r"(?m)^(?=#{2,3} )", pack_text):
        m = re.match(r"### \d+(?:\.\d+)*\.?\s+(.+)", sec)
        if m:
            found.append((" ".join(m.group(1).lower().split()), sec.strip()))
    for h, sec in found:
        if h == n:
            return sec
    hits = [(h, sec) for h, sec in found if re.search(rf"(?<!\w){re.escape(n)}(?!\w)", h)]
    return max(hits, key=lambda x: len(x[0]))[1] if hits else None


def _scrub(text: str, names: list[str]) -> str:
    """Drop lines naming a bank, including a name split across two lines."""
    rx, lines, drop = _rx(names), text.splitlines(), set()
    for i, l in enumerate(lines):
        if rx.search(l):
            drop.add(i)
        elif i + 1 < len(lines) and rx.search(l + " " + lines[i + 1]) and not rx.search(lines[i + 1]):
            drop |= {i, i + 1}
    return "\n".join(l for i, l in enumerate(lines) if i not in drop)


def _layout(raw, names):
    clean = _scrub(raw, names).strip()
    if clean:
        return clean
    # A whole public page can be described on one line ending with a logo credit.
    text = _rx(sorted(names, key=len, reverse=True)).sub("adviser", raw).strip()
    return text if len(text.split()) >= 6 else ""


def _strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from _strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from _strings(x)


# Earliest confirmed edition within a specific series and exhibit family.
# Evidence and applicability limits in docs/research/design-editions.md.
DESIGN_STARTS = {
    "hl-cyber-dashboard": "2025-Q1",
    "lincoln-chemicals-valuation": "2024-Q4",
    "db-fixed-income-ratings-liquidity": "2024-Q3",
    "bip-investor-day-interior": "2025-Q3",
}


def _current_issue(d, as_of, design_starts):
    start = design_starts.get(d.get("design_series"))
    if start is None:
        return True
    issue = d.get("design_issue") or ""
    return (isinstance(issue, str) and bool(re.fullmatch(r"[0-9]{4}-Q[1-4]", issue))
            and start <= issue <= f"{as_of.year:04}-Q{(as_of.month - 1) // 3 + 1}")


def _image(path, row):
    image, = [name for name in row["images"] if Path(name).stem == path.stem]
    return image


def _pages(slides):
    """The sorted public manifest repeats the same exhibit for each co-filer."""
    for path, group in groupby(slides, key=lambda item: item[0]):
        items = list(group)
        _, row, slide = items[0]
        if any(any(r.get(k) != row.get(k) for k in ("date", "accession", "exhibit", "images"))
               for _, r, _ in items[1:]):
            raise ValueError("conflicting manifest records for a page")
        filers = sorted({r["cik"] for _, r, _ in items})
        yield path, dict(row, filers=filers, cik=filers[0]), slide


def _candidate(path, row, slide):
    def digest(file):
        if not file.is_file() or not file.stat().st_size:
            raise ValueError("missing source for design review")
        return sha256(file.read_bytes()).hexdigest()

    image = _image(path, row)
    return {
        "accession": row["accession"], "exhibit": row["exhibit"], "image": image,
        "filers": row["filers"], "filed": row.get("date"), "role": slide["slide_type"],
        "cover_sha256": digest(path.parent / Path(row["images"][0]).name),
        "image_sha256": digest(path.parent / Path(image).name),
        "reading_sha256": sha256(json.dumps(slide, sort_keys=True).encode()).hexdigest(),
    }


def review_candidates(root):
    """Local checklist only. Inspect the original cover, page and reading before inclusion."""
    for path, row, slide in _pages(_load(design_slides(root, excluded_ciks(root)))):
        yield {**_candidate(path, row, slide), "book_date": None, "decision": "pending"}


def _review_date(value, *, month_ok=False):
    if month_ok and isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}", value):
        # A month-only cover clears a lower bound only if the entire month does.
        value += "-01"
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("invalid date in design review")
    return date.fromisoformat(value)


def _reviewed(slides, reviews, since, as_of, design_starts):
    if not since <= as_of <= date.today():
        raise ValueError("require since on or before as-of and as-of no later than today")
    decisions, dates = {}, {}
    for review in map(json.loads, Path(reviews).read_text().splitlines()):
        if not isinstance(review, dict) or review.get("decision") not in ("include", "exclude", "pending"):
            raise ValueError("invalid design review decision")
        key = tuple(review.get(f) for f in ("accession", "exhibit", "image"))
        if not all(isinstance(x, str) and x for x in key) or key in decisions:
            raise ValueError("missing or duplicate page in design review")
        decisions[key] = review
        if review["decision"] == "include":
            book = _review_date(review.get("book_date"), month_ok=True)
            filed = _review_date(review.get("filed"))
            if book > filed or dates.setdefault(key[:2], review["book_date"]) != review["book_date"]:
                raise ValueError("inconsistent book date in design review")

    seen = set()
    for path, row, slide in _pages(slides):
        key = (row["accession"], row["exhibit"], _image(path, row))
        review = decisions.get(key)
        if not review or review["decision"] != "include":
            continue
        book = _review_date(review["book_date"], month_ok=True)
        if not since <= book <= _review_date(row.get("date")) <= as_of:
            continue
        if not _current_issue(slide, as_of, design_starts):
            continue
        evidence = _candidate(path, row, slide)
        if any(review.get(k) != v for k, v in evidence.items()):
            raise ValueError("reviewed evidence changed, inspect the page again")
        if evidence["image_sha256"] in seen:
            continue
        seen.add(evidence["image_sha256"])
        yield path, dict(row, date=book.isoformat()), slide


def _recent_layouts(group, names, as_of, design_starts, *, curated=True):
    """Filing date is a proxy for design vintage. Prefer a different issuer per slot."""
    dated = []
    for row, d in group:
        try:
            filed = date.fromisoformat(row.get("date"))
        except (ValueError, TypeError):
            continue
        if filed <= as_of and _current_issue(d, as_of, design_starts):
            dated.append((filed, row["cik"], d["layout"]))
    first, rest, seen = [], [], set()
    for _, cik, raw in sorted(dated, key=lambda item: item[0], reverse=True):
        clean = _layout(raw, names) if curated else _scrub(raw, names).strip()
        if not clean or clean in first or clean in rest:
            continue
        (rest if cik in seen else first).append(clean)
        seen.add(cik)
        if len(first) == 3:
            break
    return first + rest


def build_library(root: Path, pack_md: Path | None, out: Path, *,
                  curated: bool = True, recent_layouts: bool = True, as_of: date | None = None,
                  design_starts: dict[str, str] | None = None,
                  reviews: Path | None = None, since: date | None = None) -> dict:
    if design_starts is None:
        design_starts = DESIGN_STARTS
    root = Path(root)
    if (reviews is None) != (since is None):
        raise ValueError("supply both --reviews and --since")
    if reviews is not None and (not curated or not recent_layouts or pack_md is not None):
        raise ValueError("reviewed builds require curated recent layouts and cannot use an external pack")
    as_of = as_of or date.today()
    slides = list(_load((design_slides if curated else train_slides)(root, excluded_ciks(root))))
    if reviews is not None:
        slides = list(_reviewed(slides, reviews, since, as_of, design_starts))
    if curated and pack_md and (metadata := Path(pack_md).with_suffix(".json")).is_file():
        info = json.loads(metadata.read_text())
        if "train_accessions" in info and info.get("reference_firms") != sorted(FIRMS):
            raise ValueError("Rebuild the pack with the current reference firms or omit --pack")
    pack_text = Path(pack_md).read_text() if pack_md else ""
    names = [*BANKS, *FIRMS, *{b for _, _, d in slides for b in _split_banks(d.get("bank"))}]
    by = defaultdict(list)
    for _, row, d in slides:
        by[d["slide_type"]].append((row, d))
    entries = []
    for typ in sorted(by):
        ds = [d for _, d in by[typ]]
        banks = set().union(*(identify(d.get("bank")) if curated else _banks(d) for d in ds))
        if len(ds) < MIN_SLIDES or len(banks) < MIN_BANKS:
            continue
        layouts = _recent_layouts(by[typ], names, as_of, design_starts, curated=curated) if recent_layouts else []
        fallback = [] if recent_layouts else Counter(d["layout"] for d in ds).most_common()
        for lay, _ in fallback:
            if len(layouts) >= 3:
                break
            clean = _scrub(lay, names).strip()
            if clean and clean not in layouts:
                layouts.append(clean)
        recipe = recipe_for(pack_text, typ)
        entries.append({
            "id": slug(typ), "name": typ, "slides": len(ds), "banks": len(banks),
            "chart_types": [c for c, _ in Counter(c for d in ds for c in d["chart_types"]).most_common(5)],
            "footnote_share": sum(d["footnotes"] for d in ds) / len(ds),
            "action_title_share": sum(d["title_is_action_title"] for d in ds) / len(ds),
            "median_words": statistics.median(len(d["text"].split()) for d in ds),
            "layouts": layouts[:3], "recipe": _scrub(recipe, names) if recipe else None,
            "source": "public board books"})
    lib = {"built": date.today().isoformat(), "pack": Path(pack_md).name if pack_md else None, "entries": entries}
    if reviews is not None:
        lib["reviewed"] = {"since": since.isoformat(), "as_of": as_of.isoformat()}
    blob = json.dumps(lib, indent=1)
    rx = _rx(names)
    if any(rx.search(re.sub(r"\s+", " ", v)) for v in _strings(lib)):
        raise ValueError("bank name survived scrubbing")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    if reviews is not None:
        with Path(out).open("x", encoding="utf-8") as stream:
            stream.write(blob)
    else:
        atomic_write(Path(out), blob.encode())
    return lib
