"""Visual library: one entry per common board-book slide type, built from public board books (no images, no bank names)."""
import json
import re
import statistics
from collections import Counter, defaultdict
from datetime import date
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


def _recent_layouts(group, names, as_of, design_starts, *, curated=True):
    """Filing date is a proxy for design vintage. Prefer a different issuer per slot."""
    dated = []
    for row, d in group:
        try:
            filed = date.fromisoformat(row.get("date"))
        except (ValueError, TypeError):
            continue
        start = design_starts.get(d.get("design_series"))
        if start is not None:
            issue = d.get("design_issue") or ""
            if not re.fullmatch(r"[0-9]{4}-Q[1-4]", issue) or issue < start:
                continue
            if issue > f"{as_of.year:04}-Q{(as_of.month - 1) // 3 + 1}":
                continue
        if filed <= as_of:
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
                  design_starts: dict[str, str] | None = None) -> dict:
    if design_starts is None:
        design_starts = DESIGN_STARTS
    root = Path(root)
    slides = list(_load((design_slides if curated else train_slides)(root, excluded_ciks(root))))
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
        layouts = _recent_layouts(by[typ], names, as_of or date.today(), design_starts, curated=curated) if recent_layouts else []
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
    blob = json.dumps(lib, indent=1)
    rx = _rx(names)
    if any(rx.search(re.sub(r"\s+", " ", v)) for v in _strings(lib)):
        raise ValueError("bank name survived scrubbing")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    atomic_write(Path(out), blob.encode())
    return lib
