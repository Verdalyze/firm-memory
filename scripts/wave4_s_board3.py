"""Wave 4 S: board 3, absolute accept/reject ratings of single pages with seeded defects
(protocol docs/research/protocols/S-board3.md). No model calls.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave4_s_board3.py render    # clean + seeded PNGs
    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run --with pillow python scripts/wave4_s_board3.py real  # rebranded real pages
    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave4_s_board3.py board     # board-3 + key

Clean pages are strict-valid wave 3 K picks (sweep4), re-rendered with today's renderer. Each seeded page is one clean
page with exactly one known flaw at a graded severity (mild / strong). The flaw is made either in the slide spec (so the
renderer draws it as it would draw a real mistake) or in the rendered slide XML (geometry, type size, colour). The board
and its key live outside the repository (firm-memory-human-pairs/); only aggregates come back.
"""
import copy
import json
import multiprocessing
import random
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path("<workspace>")
SWEEP = ROOT / "firm-memory-wave3-k/sweep4"
WORK = ROOT / "firm-memory-wave4-s"
HUMAN = ROOT / "firm-memory-human-pairs"
SEED = 20261225
DECK = {"company": "", "firm": "Kestrel Lane Advisory", "date": "", "status": ""}

# Eight strict-valid wave 3 K picks, looked at one by one (wave 3 K board-2 pages): 4 styles, 2 page shapes,
# football field, comps and DCF pages, table-led and chart-led.
BASES = {
    "B1": "MS9@1056_morgan-stanley-1",
    "B2": "KR-COMPS-v2@1056_morgan-stanley-1",
    "B3": "GS-DCF-v2@1600_citi-1",
    "B4": "MO-DCF-v2@1600_default-1",
    "B5": "CV-DCF-v2-s2@1056_citi-3",
    "B6": "G-LE-DCF@1100_auto-1",
    "B7": "SOHO3.5@1056_morgan-stanley-1",
    "B8": "MQ-DCF-v2@1056_goldman-sachs-3",
}

# (base, defect, severity, parameters). Every defect appears once mild and once strong, on two different bases, so no
# base shows the same defect twice. Parameters name the exhibit the flaw goes into.
SEEDS = [
    ("B4", "band", "mild", {"cut": "TEV to Equity", "f": 0.85}),
    ("B7", "band", "strong", {"cut": "Weighted Average", "f": 0.62}),
    ("B2", "type", "mild", {"shapes": {"Table: Trading Multiples": -1.5}}),
    ("B3", "type", "strong", {"shapes": {"Table: Unlevered": -1.0, "Labelled: Discount Rate": 1.5,
                                         "Labelled: Enterprise Value": 0.5}}),
    ("B2", "align", "mild", {"table": "Table: Operating Metrics", "cols": {2: "ctr"}}),
    ("B6", "align", "strong", {"table": "Table: ", "cols": {1: "l", 2: "ctr", 4: "l", 5: "ctr"}}),
    ("B8", "title", "mild", {"tail": " of the Company Based on Management Projections"}),
    ("B1", "title", "strong", {"tail": " for the Company, Including Trading, Precedent, Sum-of-the-Parts"
                                       " and DCF Ranges"}),
    ("B4", "squeeze", "mild", {"widths": {0: 0.5, 1: 0.5}}),
    ("B7", "squeeze", "strong", {"widths": {1: 0.26, 2: 0.74}}),
    ("B8", "sparse", "mild", {"keep": {}, "drop": [2]}),
    ("B3", "sparse", "strong", {"keep": {0: 4, 1: 3}, "drop": [2]}),
    ("B5", "dense", "mild", {"panel": 1, "ratios": [
        ("UFCF % of tax-affected EBIT", "Unlevered Free", "Tax-Affected"),
        ("Tax-affected EBIT % of Adj. EBIT", "Tax-Affected", "Adjusted EBIT")]}),
    ("B7", "dense", "strong", {"ratios": [
        ("UFCF % of Adj. EBITDA", "Unlevered Free", "Adjusted EBITDA"), ("UFCF % of revenue", "Unlevered Free", "Total Revenue"),
        ("CapEx % of revenue", "Less: CapEx", "Total Revenue"), ("Cash taxes % of Adj. EBITDA", "Less: Cash Taxes", "Adjusted EBITDA")]}),
    ("B1", "colour", "mild", {"shapes": ["Table"], "from": "C3E8F8", "to": "E2EFDA"}),
    ("B5", "colour", "strong", {"shapes": ["Column", "Legend swatch"], "from": "2058E0", "to": "ED7D31"}),
    ("B2", "source", "mild", {}),
    ("B6", "source", "strong", {}),
    ("B1", "formats", "mild", {}),
    ("B4", "formats", "strong", {}),
]

DEFECTS = {
    "band": "an empty band across the page",
    "type": "more type sizes than the house uses",
    "align": "a misaligned number column",
    "title": "an overlong title",
    "squeeze": "a squeezed table whose labels wrap",
    "sparse": "density too low",
    "dense": "density too high",
    "colour": "a colour off the house palette",
    "source": "a missing source / units line",
    "formats": "inconsistent number formats",
}

# Real bank pages (public SEC exhibits) as a ceiling. Boxes (fractions of the image) cover the bank's name or mark; the
# fictional firm's name is written in the first box.
REAL = {
    "R1": (ROOT / "firm-memory-wave2-g/LE-DCF/real.jpg", [(0.81, 0.915, 0.19, 0.075)]),
    "R2": (ROOT / "firm-memory-wave3-l/MO-COMPS/real.jpg", [(0.03, 0.935, 0.135, 0.05)]),
    "R3": (ROOT / "firm-memory-wave2-g/CV-FF/real.jpg", [(0.745, 0.945, 0.175, 0.028)]),
    "R4": (ROOT / "firm-memory-wave2-g/MQ-FF/real.jpg", [(0.05, 0.928, 0.27, 0.022)]),
}


# --- loading the clean pages ------------------------------------------------------------------------------------------

def base_spec(vid):
    """(slide, style, size, opts) of a wave 3 K pick, from sweep4/sweep.jsonl."""
    fid, j = vid.rsplit("-", 1)
    content, rest = fid.split("@")
    width, style = rest.split("_", 1)
    for line in (SWEEP / "sweep.jsonl").read_text().splitlines():
        r = json.loads(line)
        if r["content"].replace(":", "-") == content and str(r["size"][0]) == width and (r["style"] or "default") == style:
            p = r["picks"][int(j) - 1]
            return p["slide"], (r["profile"] if r["style"] == "auto" else r["style"]), tuple(r["size"]), p["opts"]
    raise KeyError(vid)


# --- spec seeds: the renderer draws the flaw ---------------------------------------------------------------------------

_PAREN_NEG = re.compile(r"^\((\$?)([\d,.]+)(%?)\)$")


def _value_cells(sl):
    """(row cells, index) of every numeric cell in table panels and the football field's table below."""
    panels = list(sl.get("panels") or []) + list((sl.get("below") or {}).get("panels") or [])
    for p in panels:
        if p.get("kind") != "table":
            continue
        for r in p["rows"]:
            for i, c in enumerate(r["cells"][1:], 1):
                if re.search(r"\d", c):
                    yield p, r, i


def reformat(cell, how):
    """One number in another (equally correct) convention; the value never changes."""
    m = _PAREN_NEG.match(cell)
    if how == "minus" and m:
        return f"-{m.group(1)}{m.group(2)}{m.group(3)}"
    if how == "nocomma":
        return cell.replace(",", "")
    if how == "dollar" and re.fullmatch(r"\(?[\d,.]+\)?", cell):
        return f"(${cell[1:]}" if cell.startswith("(") else f"${cell}"
    if how == "decimal" and re.fullmatch(r"\(?\$?[\d,]+(\.\d+)?%?\)?", cell):
        num = re.search(r"[\d,]+(\.\d+)?", cell)
        return cell[:num.end()] + ("0" if num.group(1) else ".0") + cell[num.end():]
    return cell


def seed_formats(sl, sev, _):
    """mild: one row of one table switches convention (minus signs, a decimal more); strong: four conventions mixed
    across the rows of the lead table (no thousands separator, $ on every cell, minus signs, a decimal more)."""
    cells = list(_value_cells(sl))
    rows = []
    for p, r, i in cells:
        if r not in rows:
            rows.append(r)
    if sev == "mild":
        target = next(r for r in rows if any(_PAREN_NEG.match(c) for c in r["cells"][1:]))
        target["cells"][1:] = [reformat(reformat(c, "minus"), "decimal") for c in target["cells"][1:]]
        return sl
    plan = ["nocomma", "dollar", "minus", "decimal"]
    lead = [r for p, r, i in cells if p is cells[0][0]]
    seen = []
    for r in lead:
        if r not in seen:
            seen.append(r)
    for k, r in enumerate(seen):
        how = plan[k % len(plan)]
        r["cells"][1:] = [reformat(c, how) for c in r["cells"][1:]]
    return sl


def seed_title(sl, sev, prm):
    """The house title runs on into a descriptive tail. The renderer keeps a title to 2 lines and shrinks it to its
    floor, so mild is a title that wraps to a second line and strong is 2 full lines at a smaller size."""
    sl["title"] = sl["title"] + prm["tail"]
    return sl


_UNITS = re.compile(r"\s*\((?:\$|US\$|RMB|%)[^)]*\)|\s*\(%\)")


def seed_source(sl, sev, _):
    """mild: the source line is gone; strong: the source line and every units statement are gone."""
    sl.pop("source", None)
    sl["footnotes"] = [f for f in sl.get("footnotes") or [] if not f.lower().startswith("source")]
    if sev == "strong":
        for p in sl.get("panels") or []:
            if p.get("title"):
                p["title"] = _UNITS.sub("", p["title"])
            p.pop("units", None)
            if p.get("columns"):
                p["columns"][0] = "" if re.search(r"\$|in (millions|thousands|billions)", p["columns"][0]) else p["columns"][0]
        if sl.get("subtitle"):
            sl["subtitle"] = _UNITS.sub("", sl["subtitle"])
    return sl


def seed_squeeze(sl, sev, prm):
    for i, w in prm["widths"].items():
        sl["panels"][int(i)]["width"] = w
    return sl


def seed_sparse(sl, sev, prm):
    """Fewer rows in the named panels and whole panels dropped: the same frame, much less on it."""
    for i, n in prm["keep"].items():
        p = sl["panels"][int(i)]
        p["rows"] = p["rows"][:n]
    sl["panels"] = [p for i, p in enumerate(sl["panels"]) if i not in prm["drop"]]
    return sl


def _num(c):
    c = c.strip().replace("$", "").replace(",", "")
    neg = c.startswith("(") and c.endswith(")")
    c = c.strip("()")
    try:
        return -float(c) if neg else float(c)
    except ValueError:
        return None


def _ratio_row(label, num, den):
    """A derived row (num / den as a percentage, negatives in brackets as on the page) where both are numbers."""
    out = [label]
    for a, b in zip(num[1:], den[1:]):
        x, y = _num(a), _num(b)
        r = 100 * x / y if x is not None and y not in (None, 0) else None
        out.append("n.a." if r is None else f"({-r:.1f}%)" if r < 0 else f"{r:.1f}%")
    return {"cells": out}


_NOTES = ["Note: Ratio rows are computed from the figures shown above and are provided for reference only; they are not "
          "separately reviewed and may not sum due to rounding.",
          "Projections are unaudited and were prepared by management for internal planning; actual results may differ "
          "materially from the projections shown and from the assumptions underlying them.",
          "Totals and subtotals are computed on unrounded figures. Per share figures use fully diluted shares under the "
          "treasury stock method, as stated in the proxy statement.",
          "Figures for periods after the terminal year are not shown. The Advisor did not independently verify any of the "
          "projections and assumed they were reasonably prepared on bases reflecting the best estimates then available."]


def seed_dense(sl, sev, prm):
    """Padding a reviewer would cut: ratio rows computed from rows already on the page (no new figure; prm["ratios"]:
    label, numerator row, denominator row, matched by the start of the row label) and more notes."""
    lead = sl["panels"][prm.get("panel", 0)]
    row = lambda key: next(r["cells"] for r in lead["rows"] if r["cells"][0].strip().lower().startswith(key.lower()))
    lead["rows"] = lead["rows"] + [_ratio_row(label, row(n), row(d)) for label, n, d in prm["ratios"]]
    sl["footnotes"] = list(sl.get("footnotes") or []) + _NOTES[:len(prm["ratios"])]
    return sl


# --- slide-XML seeds: geometry, alignment, type size, colour of the rendered page ------------------------------------

_EL = re.compile(r"<(/?)p:(sp|grpSp|graphicFrame|cxnSp|pic)\b[^>]*?(/?)>")
_XFRM = re.compile(r'<a:off x="(-?\d+)" y="(-?\d+)"/><a:ext cx="(\d+)" cy="(\d+)"/>')
_MIN_MAR = 9144  # 0.01 in


def elements(xml):
    """(start, end, name) of every top-level shape in the slide's spTree."""
    out, depth, start = [], 0, None
    for m in _EL.finditer(xml, xml.index("<p:spTree>")):
        if m.group(3):
            continue
        if not m.group(1):
            if depth == 0:
                start = m.start()
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                name = re.search(r'<p:cNvPr id="\d+" name="([^"]*)"', xml[start:m.end()])
                out.append((start, m.end(), name.group(1) if name else ""))
    return out


def _edit(xml, fn):
    """Apply fn(element xml, name) to every top-level shape; fn returns the new element ('' deletes it)."""
    out, last = [], 0
    for s, e, n in elements(xml):
        out += [xml[last:s], fn(xml[s:e], n)]
        last = e
    return "".join(out) + xml[last:]


def _shrink_table(el, f):
    """Table rows times f, taken out of each cell's top and bottom margin, so the type and the wrap stay as drawn."""
    def row(m):
        tr = m.group(0)
        h = int(re.search(r'<a:tr h="(\d+)"', tr).group(1))
        cut = h * (1 - f) / 2
        tr = tr.replace(f'<a:tr h="{h}"', f'<a:tr h="{round(h * f)}"', 1)
        return re.sub(r'marT="(\d+)" marB="(\d+)"', lambda q: 'marT="%d" marB="%d"' % (
            max(_MIN_MAR, round(int(q.group(1)) - cut)), max(_MIN_MAR, round(int(q.group(2)) - cut))), tr)
    el = re.sub(r'<a:tr h="\d+">.*?</a:tr>', row, el, flags=re.S)
    x, y, cx, cy = map(int, _XFRM.search(el).groups())
    return _XFRM.sub(f'<a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{round(cy * f)}"/>', el, count=1)


def _shift(el, dy):
    x, y, cx, cy = map(int, _XFRM.search(el).groups())
    return _XFRM.sub(f'<a:off x="{x}" y="{y + round(dy)}"/><a:ext cx="{cx}" cy="{cy}"/>', el, count=1)


def seed_band(xml, sev, prm):
    """An empty band between the top and bottom rows of exhibits. Every table's rows are drawn tighter (times f, out
    of the cell padding the renderer adds to fill the page; type and wraps unchanged); the top row keeps its top, the
    bottom row keeps its bottom, so the space between them opens up."""
    els = elements(xml)
    geo = {}
    for s, e, n in els:
        m = _XFRM.search(xml[s:e])
        geo[n, s] = tuple(map(int, m.groups())) if m else None
    ys = lambda pred: [g[1] for (n, s), g in geo.items() if g and pred(n)]
    cut = min(ys(lambda n: n.startswith("Panel title") and prm["cut"] in n))
    notes = min(ys(lambda n: n.startswith("Notes")))
    top = min(ys(lambda n: n.startswith("Panel title")))
    table = lambda s: xml.startswith("<p:graphicFrame", s)
    dy = (1 - prm["f"]) * max(g[3] for (n, s), g in geo.items() if g and table(s) and cut <= g[1] < notes)
    out, last = [], 0
    for s, e, n in els:
        el, g = xml[s:e], geo[n, s]
        if g and top <= g[1] < notes:
            if table(s):
                el = _shrink_table(el, prm["f"])
            if g[1] >= cut:
                el = _shift(el, dy)
        out += [xml[last:s], el]
        last = e
    return "".join(out) + xml[last:]


def seed_align(xml, sev, prm):
    """The numbers (not the header) of the named columns of one table lose their right alignment: centred or left,
    so the digits no longer line up. The renderer right-aligns numbers whatever the spec says, hence the XML edit."""
    def table(el, n):
        if not n.startswith(prm["table"]):
            return el
        rows = re.findall(r'<a:tr h="\d+">.*?</a:tr>', el, flags=re.S)
        for tr in rows[prm.get("header", 1):]:
            cells = re.findall(r"<a:tc\b.*?</a:tc>", tr, flags=re.S)
            new = tr
            for c, a in prm["cols"].items():
                new = new.replace(cells[c], cells[c].replace('algn="r"', f'algn="{a}"'), 1)
            el = el.replace(tr, new, 1)
        return el
    return _edit(xml, table)


def seed_type(xml, sev, prm):
    """Body type of the named exhibits moves by the given points (one exhibit for mild, several for strong)."""
    def size(el, n):
        d = next((v for k, v in prm["shapes"].items() if n.startswith(k)), None)
        return re.sub(r' sz="(\d+)"', lambda m: f' sz="{max(500, int(m.group(1)) + round(d * 100))}"', el) if d else el
    return _edit(xml, size)


def seed_colour(xml, sev, prm):
    """One house colour in the named exhibits becomes a stock Office colour (the copy-paste-from-another-deck slip)."""
    hits = []

    def colour(el, n):
        if any(n.startswith(k) for k in prm["shapes"]):
            hits.append(el.count(f'val="{prm["from"]}"'))
            el = el.replace(f'val="{prm["from"]}"', f'val="{prm["to"]}"')
        return el
    out = _edit(xml, colour)
    if not sum(hits):
        raise ValueError(f"colour {prm['from']} not found in {prm['shapes']}")
    return out


SPEC_SEEDS = {"formats": seed_formats, "title": seed_title, "source": seed_source,
              "squeeze": seed_squeeze, "sparse": seed_sparse, "dense": seed_dense}
XML_SEEDS = {"align": seed_align, "band": seed_band, "type": seed_type, "colour": seed_colour}


def patch_pptx(pptx, fn, sev, prm):
    with zipfile.ZipFile(pptx) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    parts["ppt/slides/slide1.xml"] = fn(parts["ppt/slides/slide1.xml"].decode(), sev, prm).encode()
    with zipfile.ZipFile(pptx, "w", zipfile.ZIP_DEFLATED) as z:
        for n, data in parts.items():
            z.writestr(n, data)


# --- rendering ---------------------------------------------------------------------------------------------------------

def pages():
    """Every page on the board but the real ones: (page id, base, defect, severity, parameters)."""
    out = [(b, b, None, None, {}) for b in BASES]
    out += [(f"{b}-{d}-{s}", b, d, s, prm) for b, d, s, prm in SEEDS]
    return out


def _render(job):
    from firm_memory import render_pptx as rp
    pid, base, defect, sev, prm, png_dir = job
    slide, style, size, opts = base_spec(BASES[base])
    slide = copy.deepcopy(slide)
    if defect in SPEC_SEEDS:
        slide = SPEC_SEEDS[defect](slide, sev, prm)
    pptx = Path(png_dir) / f"{pid}.pptx"
    try:
        rp.render({"spec": 2, "deck": DECK, "slides": [slide]}, pptx, size, style=style, **opts)
        if defect in XML_SEEDS:
            patch_pptx(pptx, XML_SEEDS[defect], sev, prm)
        png = rp.to_png(pptx, png_dir, width=1600)[0]
    except (ValueError, RuntimeError) as e:
        return pid, None, str(e)
    return pid, str(png), None


def render(only=None):
    png_dir = WORK / "png"
    png_dir.mkdir(parents=True, exist_ok=True)
    jobs = [(*p, str(png_dir)) for p in pages() if not only or p[0] in only]
    done = {}
    with multiprocessing.Pool(6) as pool:
        for pid, png, err in pool.imap_unordered(_render, jobs):
            done[pid] = png
            print(pid, png or f"FAILED: {err}", flush=True)
    man = WORK / "manifest.json"
    old = json.loads(man.read_text()) if man.exists() else {}
    old.update(done)
    man.write_text(json.dumps(old, indent=1))


def real():
    """Real pages with the bank's name or mark covered and the fictional firm's name in its place."""
    from PIL import Image, ImageDraw, ImageFont
    font_path = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
    out = WORK / "png"
    out.mkdir(parents=True, exist_ok=True)
    man = WORK / "manifest.json"
    done = json.loads(man.read_text()) if man.exists() else {}
    for rid, (src, boxes) in REAL.items():
        im = Image.open(src).convert("RGB")
        w, h = im.size
        d = ImageDraw.Draw(im)
        for k, (x, y, bw, bh) in enumerate(boxes):
            box = (round(x * w), round(y * h), round((x + bw) * w), round((y + bh) * h))
            d.rectangle(box, fill="white")
            if k == 0:
                size = max(8, round((box[3] - box[1]) * 0.55))
                font = ImageFont.truetype(font_path, size)
                text = "KESTREL LANE ADVISORY"
                while d.textlength(text, font=font) > box[2] - box[0] - 4 and size > 6:
                    size -= 1
                    font = ImageFont.truetype(font_path, size)
                d.text((box[0] + 2, (box[1] + box[3]) / 2), text, fill=(40, 40, 40), font=font, anchor="lm")
        dest = out / f"{rid}.png"
        im.save(dest)
        done[rid] = str(dest)
        print(rid, dest)
    man.write_text(json.dumps(done, indent=1))


# --- the board ---------------------------------------------------------------------------------------------------------

REASONS = ["Empty or unbalanced space", "Type sizes / fonts", "Alignment", "Title", "Table squeezed or wrapped",
           "Too sparse", "Too dense / cluttered", "Colours", "Missing source or units", "Number formats",
           "Content or numbers look wrong", "Other"]


def order(items, repeats, rng, min_gap=8, max_gap=14):
    """Shuffle so no base shows twice within 3 places, then re-show `repeats` items from the first half 8 to 14 places
    later. items: dicts with 'pid' and 'base'. Returns the list with repeat entries carrying 'repeat_of' (0-based)."""
    for _ in range(10000):
        rng.shuffle(items)
        if all(items[i]["base"] != items[j]["base"] for i in range(len(items)) for j in range(i + 1, min(i + 4, len(items)))):
            break
    else:
        raise RuntimeError("no order keeps bases apart")
    seq = [dict(x, repeat_of=None) for x in items]
    return seq, repeats


def place_repeats(seq, picks, rng, min_gap=8, max_gap=14):
    """Insert a copy of each picked position at least min_gap and at most max_gap places after the original."""
    for src in sorted(picks, reverse=True):
        at = src + rng.randint(min_gap, max_gap)
        seq.insert(min(at, len(seq)), dict(seq[src], repeat_of=seq[src]["pid"]))
    return seq


def board():
    man = json.loads((WORK / "manifest.json").read_text())
    rng = random.Random(SEED)
    items = [{"pid": pid, "base": base, "defect": d, "severity": s, "kind": "clean" if d is None else "seeded"}
             for pid, base, d, s, _ in pages()]
    items += [{"pid": rid, "base": rid, "defect": None, "severity": None, "kind": "real"} for rid in REAL]
    missing = [x["pid"] for x in items if not man.get(x["pid"])]
    if missing:
        raise SystemExit(f"not rendered: {missing}")
    seq, _ = order(items, 6, rng)
    first = list(range(len(seq) // 2))
    # 6 repeats from the first half: 2 clean, 2 mild, 2 strong (consistency where accept, borderline and reject are
    # all plausible answers)
    want = [("clean", None)] * 2 + [("seeded", "mild")] * 2 + [("seeded", "strong")] * 2
    picks = []
    for kind, sev in want:
        pool = [i for i in first if seq[i]["kind"] == kind and seq[i]["severity"] == sev and i not in picks]
        picks.append(rng.choice(pool))
    seq = place_repeats(seq, picks, rng)
    dest = HUMAN / "board-3"
    if dest.exists():
        shutil.rmtree(dest)
    (dest / "img").mkdir(parents=True)
    names = dict(zip([x["pid"] for x in items], map(str, rng.sample(range(100, 999), len(items)))))
    for x in items:
        shutil.copy(man[x["pid"]], dest / "img" / f"{names[x['pid']]}.png")
    q = [{"q": i, "img": names[x["pid"]]} for i, x in enumerate(seq, 1)]
    pos = {}
    key = []
    for i, x in enumerate(seq, 1):
        if x["repeat_of"] is None:
            pos[x["pid"]] = i
        key.append({"q": i, "page": x["pid"], "kind": x["kind"], "base": x["base"], "defect": x["defect"],
                    "severity": x["severity"], "repeat_of_q": pos[x["pid"]] if x["repeat_of"] else None,
                    "source": BASES.get(x["base"]) or str(REAL[x["base"]][0]) if x["kind"] != "seeded" else BASES[x["base"]]})
    page = Path(__file__).with_name("wave4_s_board3.html").read_text()
    (dest / "index.html").write_text(page.replace("__Q__", json.dumps(q)).replace("__R__", json.dumps(REASONS)))
    (HUMAN / "board-3-key.json").write_text(json.dumps({"seed": SEED, "defects": DEFECTS, "key": key}, indent=1))
    print(len(q), "questions,", len(items), "pages,", len(picks), "hidden repeats ->", dest)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "render":
        render(set(sys.argv[2:]) or None)
    elif cmd == "real":
        real()
    elif cmd == "board":
        board()
