"""V10. Estimate the page subject and weight from measured local PDF evidence."""

import argparse
import csv
import io
import json
import re
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from scripts.design_heading import measure, variants

MANIFEST = "0f413c0b8547cf8a84e0cc23d5832e1ca5e195e0a688c4b3518633bc6ee0db64"


def sample(n):
    return sorted({3, 4, (n + 1) // 2, (3*n + 3) // 4, n-2} & set(range(2, n+1)))


def _adjacent(page, first):
    if first["width"] > 35:
        return None
    end = first["x"] + first["width"]
    options = [s for s in page if s["x"] > first["x"] and abs(s["y"] - first["y"]) <= .4
               and abs(s["x"] - end) <= 1 and s["width"] >= 4 and s["color"] != first["color"]
               and s["face"] == first["face"] and abs(s["size"] - first["size"]) <= .5]
    return min(options, key=lambda s: abs(s["x"] - end), default=None)


def _aligned(a, b):
    return (a is not None and b is not None and a["color"] == b["color"] and a["face"] == b["face"]
            and a["bold"] == b["bold"] and a["italic"] == b["italic"]
            and abs(a["x"] - b["x"]) <= 1 and abs(a["y"] - b["y"]) <= 1
            and abs(a["size"] - b["size"]) <= .5)


def choose_subject(pages, index, first):
    if not first:
        return None
    second = _adjacent(pages[index], first)
    if second and any(_aligned(first, start) and _aligned(second, _adjacent(page, start))
                      for i, page in enumerate(pages) if i != index for start in page):
        return {k: v for k, v in second.items() if k in first}
    return first


def _base(name):
    return re.sub("^[A-Z]{6}[+]", "", name)


def embedded_style(span, records):
    if span is None:
        return None
    face = span["face"]
    weights = {weight for _, weight in records}
    weight = next(iter(weights)) if len(weights) == 1 else None
    names = {_base(ps) if ps else None for ps, _ in records}
    # Some exports add six mixed-case letters without a plus. Require embedded confirmation.
    if len(names) == 1 and re.fullmatch(r"[A-Za-z]{6}.+", face) and face[6:] in names:
        face = face[6:]
    return dict(span, face=face, pdf_bold=span["bold"], weight=weight,
                bold=span["bold"] if weight is None else weight >= 700)


def _metadata(doc, xref):
    from fontTools.ttLib import TTFont

    if xref <= 0:
        return None, None
    try:
        raw = doc.extract_font(xref)[3]
        if not raw or len(raw) > 32 * 1024 * 1024:
            return None, None
        with TTFont(io.BytesIO(raw), lazy=True) as font:
            weight = font["OS/2"].usWeightClass if "OS/2" in font else None
            ps = font["name"].getDebugName(6) if "name" in font else None
            return ps, weight if weight is not None and 1 <= weight <= 1000 else None
    except Exception:
        # A PDF can include Type 1, bare CFF or incomplete subsets. The flag remains auditable.
        return None, None


def _resources(doc, number, cache):
    result = defaultdict(list)
    for ref, _, _, name, *_ in doc.get_page_fonts(number-1):
        if ref not in cache:
            cache[ref] = _metadata(doc, ref)
        result[_base(name)].append(cache[ref])
    return result


def corrections(pages, index, fonts):
    base = variants(pages, index)
    first = base["geometry"]
    subject = choose_subject(pages, index, first)

    def weight(s):
        return embedded_style(s, fonts.get(s["face"], [])) if s else None

    return dict(base, prefix=first if first != subject else None, split=subject,
                weight=weight(first), joint=weight(subject))


def examine(path, h, numbers, *, neutral=False):
    import pymupdf

    if sha256(path.read_bytes()).hexdigest() != h:
        raise ValueError("source bytes changed")
    with pymupdf.open(path) as doc:
        pages = [measure(doc[i], neutral=neutral) for i in range(1, len(doc))]
        cache = {}
        for p in numbers:
            if not 2 <= p <= len(doc):
                raise ValueError("invalid noncover page")
            page = doc[p-1].rect
            styles = corrections(pages, p-2, _resources(doc, p, cache))
            yield dict(sha256=h, page=p, canvas=[page.width, page.height], styles=styles)


def run(locations, *, neutral=False):
    source = Path(__file__).resolve().parents[1] / "docs/research/protocols/V10-sources.csv"
    if sha256(source.read_bytes()).hexdigest() != MANIFEST:
        raise ValueError("manifest changed")
    mapping = json.loads(locations.read_text())
    seen = set()
    for row in csv.DictReader(source.read_text().splitlines()):
        h = row["sha256"]
        numbers = sample(int(row["pages"]))
        if h in seen or numbers != list(map(int, row["sample"].split())):
            raise ValueError("repeated bytes or invalid sample")
        seen.add(h)
        yield from examine(locations.parent / mapping[h], h, numbers, neutral=neutral)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mapping", type=Path)
    parser.add_argument("--neutral", action="store_true")
    args = parser.parse_args()
    for record in run(args.mapping, neutral=args.neutral):
        print(json.dumps(record, sort_keys=True))
