"""V09 local pilot. Estimate one observed headline style without storing page words."""

import re
from collections import Counter
from math import log1p

from scripts.design_vintage import _quarter


def evidence(spans, width, height):
    out = []
    for s in spans:
        text = s["text"].strip()
        if not (text and s["alpha"] and s["char_flags"] & 24 and s["size"] > 0):
            continue
        left, top, right, bottom = s["bbox"]
        x, y = s["origin"]
        if not 0 <= y <= height or min(width, right) <= max(0, left) or min(height, bottom) <= max(0, top):
            continue
        n = sum(c.isalpha() for c in text)
        out.append(dict(face=re.sub("^[A-Z]{6}[+]", "", s["font"]), size=round(s["size"], 3),
                        bold=bool(s["flags"] & 16), italic=bool(s["flags"] & 2),
                        color=f"{s['color']:06X}", x=round(100*x/width, 4), y=round(100*y/height, 4),
                        height=round(100*s["size"]/height, 4),
                        width=round(100*(min(width, right)-max(0, left))/width, 4),
                        letters=min(n, 40), caps=text.isupper() if n else None))
    return out


def substitute(text):
    def mask(c):
        if c.isalpha():
            return "X" if c.isupper() else "x" if c.islower() or c.istitle() else "一"
        if c.isupper():
            return "Ⅰ"
        if c.islower():
            return "ⅰ"
        return " " if c.isspace() else "0" if c.isnumeric() else "."

    return "".join(map(mask, text))


def measure(page, *, neutral=False):
    import pymupdf

    def visible():
        for block in page.get_text("dict", flags=0)["blocks"]:
            for line in block.get("lines", []):
                for s in line["spans"]:
                    if neutral:
                        s = dict(s, text=substitute(s["text"]))
                    if page.rotation:
                        transform = page.rotation_matrix
                        s = dict(s, bbox=pymupdf.Rect(s["bbox"]) * transform,
                                 origin=pymupdf.Point(s["origin"]) * transform)
                    yield s
    return evidence(visible(), page.rect.width, page.rect.height)


def _signature(span):
    # A vote is for an observed combination, never a mix of independent field modes.
    return (span["face"], span["bold"], span["italic"], span["color"], round(2*span["size"]),
            round(span["x"]), round(span["y"]))


def support(pages, current):
    counts = Counter()
    for i, page in enumerate(pages):
        if i != current:
            counts.update({_signature(s) for s in page if 0 <= s["y"] <= 35})
    return {key: n/(len(pages)-1) for key, n in counts.items()}


def choose(candidates, *, letters=False, support=None):
    def quality(s):
        # A large number in the top row can be much taller than a heading.
        size = min(s["height"], 7.)
        value = size + min(s["width"]/16, 1) - s["y"]*.07 - max(0, s["x"])*.035
        if letters:
            value += .6 * log1p(s["letters"]) if s["letters"] >= 3 else -5
        if support:
            value += 2.2 * support.get(_signature(s), 0.)
        return value, -s["y"], -s["x"]

    return max((s for s in candidates if 0 <= s["y"] <= 35), key=quality, default=None)


def variants(pages, index):
    page = pages[index]
    repeated = support(pages, index)
    masked = [{k: v for k, v in s.items() if k not in ("letters", "caps")} for s in page]
    return {"largest": max(page, key=lambda s: s["size"], default=None),
            "geometry": choose(masked), "letters": choose(page, letters=True),
            "repetition": choose(masked, support=repeated),
            "both": choose(page, letters=True, support=repeated), "erased": choose([])}


def predict_role(history, issue, mode):
    first = _quarter(issue) - 4 if mode == "four" else 0
    candidates = [(q, obs) for q, obs in history if q < issue and _quarter(q) >= first and obs]
    if not candidates:
        return None
    if mode == "latest":
        return max(candidates, key=lambda item: item[0])[1]
    if mode not in ("four", "all"):
        raise ValueError("expected all, four or latest")
    counts = Counter(_signature(obs) for _, obs in candidates)
    return max(candidates, key=lambda item: (counts[_signature(item[1])], item[0]))[1]


def transfer(rows, target):
    earlier = [r for r in rows if r["series"] == target["series"] and r["issue"] < target["issue"]]
    same = [(r["issue"], r["styles"]["both"]) for r in earlier if r["task"] == target["task"]]
    other = sorted({r["task"] for r in earlier if r["task"] != target["task"]})
    controls = [(r["issue"], r["styles"]["both"]) for r in earlier if other and r["task"] == other[0]]
    out = {mode: predict_role(same, target["issue"], mode) for mode in ("all", "four", "latest")}
    out["prior"] = sorted(q for q, s in same if s)
    out["different"] = predict_role(controls, target["issue"], "latest")
    return out


def extract(panel, mapped, *, neutral=False):
    import pymupdf

    sources = {r["sha256"]: r for r in panel}
    rows = []
    seen = set()
    for h in sorted({r["sha256"] for r in mapped}):
        s = sources[h]
        with pymupdf.open(s["path"]) as doc:
            pages = [measure(doc[i], neutral=neutral) for i in range(1, len(doc))]
            for r in (r for r in mapped if r["sha256"] == h):
                p = int(r["page"])
                if not 2 <= p <= len(doc) or (h, p) in seen:
                    raise ValueError("expected one role per noncover page")
                if (r["series"], r["issue"]) != (s["series"], s["issue"]):
                    raise ValueError("page map does not match the issue")
                seen.add((h, p))
                box = doc[p-1].rect
                rows.append(dict(r, page=p, canvas=[box.width, box.height], styles=variants(pages, p-2)))
    for r in rows:
        if r["issue"][:4] == "2026":
            r["predictions"] = transfer(rows, r)
    return rows


if __name__ == "__main__":
    import argparse
    import csv
    import json
    from hashlib import sha256
    from pathlib import Path

    from scripts.design_vintage import load_panel

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bank_mapping", type=Path)
    parser.add_argument("industrial_mapping", type=Path)
    parser.add_argument("--neutral", action="store_true")
    args = parser.parse_args()
    base = Path(__file__).resolve().parents[1] / "docs/research/protocols"
    data = load_panel(base / "V06-banks.csv", args.bank_mapping,
                      "c1dedaba9bbf0a7cb1e4d0a70098da18105f9739af53d7a6997dfc7e08d8928f")
    data += load_panel(base / "V06-industrial.csv", args.industrial_mapping,
                       "af4f91eacf84fa7f60f4baee785ca5c958bd28678ecd82430c88ea866e8eba45")
    pages_csv = (base / "V09-pages.csv").read_bytes()
    if sha256(pages_csv).hexdigest() != "d960a6eb7a13ccea4521fdaef36759f21339ad1e13692707e473f6c718df595d":
        raise ValueError("page map changed")
    for result in extract(data, list(csv.DictReader(pages_csv.decode().splitlines())), neutral=args.neutral):
        print(json.dumps(result, sort_keys=True))
