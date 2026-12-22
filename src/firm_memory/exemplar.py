"""Exemplar-grid generation (wave 4 P, docs/research/protocols/P-exemplar.md): draw new content in the measured grid
of one real page of the same filing, instead of composing blocks in an averaged house profile.

1. `retrieve` ranks the allowed pages of the filing by role kinship and block inventory (corpus metadata only).
2. `frame` measures that page (style_extract.measure_layout) and returns its boxes plus a renderable profile: the
   filing's averaged profile, overridden by what this one page shows (heading, margins, rules, type, row pitch,
   table header band, row rules, a block for the firm's name where the page carries a mark).
3. `describe` states the grid as limits for the model; `assign` puts a slide's panels into the boxes
   (render_pptx's opt-in `frame`).
4. `pour` renders, and handles content that does not fit the way a book does: the body gives way to the notes,
   rows beyond a box go to a "(cont'd)" page, and only when no further page is allowed are rows dropped, with a note.
   `paginate` is the same ladder for a hand style with no boxes.
"""
import re
import tempfile
from pathlib import Path

from . import compose as cp
from . import fit as ft
from . import render_pptx as rp
from . import style_extract as se

FIRM = "Kestrel Lane Advisory"
KIN = {  # nearest role family when the target's own slide type is barred (leakage rule)
    "precedent": ["trading comps", "premiums", "valuation summary"],
    "comps": ["precedent transactions", "premiums", "valuation summary"],
    "premiums": ["precedent transactions", "trading comps", "valuation summary"],
    "football": ["valuation summary", "analyst price targets"],
    "summary": ["football field", "trading comps", "precedent transactions"],
    "dcf": ["financial projections", "financial summary", "wacc"],
}
CLASS = {"football": "football field bar chart table", "summary": "football field bar chart table"}
_WORD = re.compile(r"[a-z]+")
_SUMMARY = re.compile(r"\b(mean|median|average|high|low|quartile|percentile|max|min|total)\b", re.I)


def role(slide_type: str) -> str:
    t = slide_type.lower()
    for key, words in (("precedent", ("precedent", "transaction")), ("premiums", ("premium",)),
                       ("football", ("football",)), ("summary", ("summary",)), ("dcf", ("dcf", "discounted")),
                       ("comps", ("comp", "trading"))):
        if any(w in t for w in words):
            return key
    return "comps"


def _page_no(path):
    m = re.findall(r"\d+", Path(path).stem)
    return int(m[-1]) if m else 0


def retrieve(slide_type: str, candidates, target) -> list:
    """Candidates [(path, {"slide_type", "chart_types"})] ranked best first: 2 / (1 + kin rank) for a kin slide
    type, plus the Jaccard overlap of chart-type words with the task's block class; ties to the page nearest the
    target, then the lower page."""
    r = role(slide_type)
    want = set(_WORD.findall(CLASS.get(r, "table")))
    out = []
    for path, meta in candidates:
        typ = (meta.get("slide_type") or "").lower()
        kin = next((i for i, k in enumerate(KIN[r]) if k in typ or typ in k and typ), None)
        have = set(_WORD.findall(" ".join(meta.get("chart_types") or []).lower()))
        jac = len(want & have) / len(want | have) if want | have else 0.0
        score = (2 / (1 + kin) if kin is not None else 0.0) + jac
        out.append((-score, abs(_page_no(path) - _page_no(target)), _page_no(path), str(path)))
    return [p for *_, p in sorted(out)]


def _mark(page, m):
    """Where the page carries the bank's mark: an ink block in the bottom-right corner (beside the page number),
    a tall one in the bottom-left, else the top-right corner. Returned as a one-line block for the firm's name;
    the mark itself is never drawn."""
    W, H = page.w, page.h
    pn = m.get("page_x1")
    for side, x0, x1, y0, y1, tall in (("r", 0.6, 0.985, 0.9, 0.985, 0.008), ("l", 0.015, 0.4, 0.9, 0.985, 0.028),
                                       ("r", 0.7, 0.985, 0.015, 0.1, 0.008)):
        X0, X1 = int(x0 * W), int(x1 * W)
        if pn and y0 > 0.5 and side == "r" and pn > x0 + 0.1:   # the page number is not the mark
            X1 = min(X1, int((pn - 0.035) * W))
        runs = [r for r in page.runs(int(y0 * H), int(y1 * H), X0, X1) if r[1] - r[0] >= tall * H]
        if not runs:
            continue
        a, b = min(r[0] for r in runs), max(r[1] for r in runs)
        cols = [x for x in range(X0, X1) if any(page.ink[y][x] for y in range(a, b))]
        blocks = []   # ink blocks split at gaps of 2% of the width
        for x in cols:
            if blocks and x - blocks[-1][1] <= 0.02 * W:
                blocks[-1][1] = x
            else:
                blocks.append([x, x])
        blocks = [q for q in blocks if q[1] - q[0] >= 0.06 * W]
        if not blocks:
            continue
        h = min((b - a) / H, 0.024)
        y = (a + b) / 2 / H - h / 2
        if side == "l":
            q = blocks[0]
            return {"x": q[0] / W, "y": y, "w": 0.2, "h": h, "align": "l", "left": q[0] / W, "right": q[1] / W}
        q = blocks[-1]
        if q[0] <= X0 + 2:   # ink that runs in from the left is a footer line, not a mark
            continue
        return {"x": max(q[1] / W - 0.2, 0.5), "y": y, "w": min(0.2, q[1] / W - 0.5), "h": h, "align": "r",
                "left": q[0] / W, "right": q[1] / W}
    return None


def frame(page_path, refs=()) -> dict:
    """{"profile", "boxes", "body" [x, y, w, h], "size", "exemplar"} of one real page. `refs`: other pages of the
    filing, for the fields a single page does not show (palette families, notes type)."""
    page = se.Page(page_path)
    m = se.measure_page(page)
    lay = se.measure_layout(page, m)
    base = se.renderable(se.extract(list(refs) or [m], slug="auto"), base="neutral")
    one = se.extract([m], slug="exemplar")
    for k in ("palette", "families"):   # colour needs more than one page to be the house's
        if refs and base.get(k):
            one.pop(k, None)
    if refs:   # one page proposes, the filing vetoes: a type size far from the filing's own is a misread
        for sec, key, tol in (("body", "size", 0.4), ("notes", "size", 0.4), ("title", "size", 0.4)):
            v, w = (one.get(sec) or {}).get(key), base[sec].get(key)
            if v and w and abs(v - w) > tol * w:
                one[sec].pop(key)
                if sec == "body":
                    one[sec].pop("row_pitch", None)
        nb = (one.get("notes") or {}).get("bottom")
        if nb and abs(nb - base["notes"]["bottom"]) > 0.08:
            one["notes"].pop("bottom")
    prof = se.renderable(one, base=base)
    boxes = [b for b in lay["boxes"] if b["kind"] != "figure" or b["w"] * b["h"] >= 0.02]
    main = max((b for b in boxes if b["pitch"] and b["kind"] == "table" and b["lines"] >= 6),
               key=lambda b: b["lines"], default=None)   # chart labels are not table rows
    size = prof["body"]["size"]
    if main:   # the row pitch of the page's own main table, in em of its body type
        prof["body"] = dict(prof["body"], row_pitch=round(min(max(main["pitch"] / size, 1.2), 2.6), 3))
    tb = dict(prof.get("table") or {})
    head = next((b["header"] for b in boxes if b["header"]), None)
    if head:
        tb.update(header_fill=head["fill"], header_color="FFFFFF", header_rule=[head["fill"], 0.75])
    rule = next((b["row_rule"] for b in boxes if b["row_rule"]), None)
    if rule:
        tb.update(row_rule=rule, last_rule=rule)
    prof["table"] = tb
    mx = prof.get("margin", 0.05)
    # a rule that runs most of the width runs margin to margin; a notes block is as wide as the page allows
    prof["rules"] = [dict(r, x0=min(r["x0"], mx), x1=max(r["x1"], 1 - mx))
                     for r in prof.get("rules") or [] if r["x1"] - r["x0"] >= 0.5]   # shorter ones are content
    notes = dict(prof["notes"], x0=min(prof["notes"].get("x0", mx), mx + 0.01), x1=1 - mx, max_h=0.2,
                 size=round(min(prof["notes"]["size"], 0.85 * size), 4))   # notes are never set larger than the body
    mark = _mark(page, m)
    ftr = dict(prof["footer"])
    if mark:   # the bank's mark is never drawn: its block carries the fictional firm's name
        left, right = mark.pop("left"), mark.pop("right")
        prof["logo"] = dict({k: round(v, 4) if isinstance(v, float) else v for k, v in mark.items()},
                            color=prof["palette"].get("primary", "202020"))
        if mark["y"] > 0.5 and mark["align"] == "r":
            edge = min(left, mark["x"])
            if not ftr.get("page_x1") or ftr["page_x1"] > edge - 0.01:   # the page number sits left of the block
                ftr["page_x1"] = round(edge - 0.02, 4)
            if ftr.get("rule"):
                ftr["rule"] = dict(ftr["rule"], x1=round(left - 0.015, 4))
        elif mark["y"] > 0.5:   # a mark on the left: the notes start beside it, as measured
            notes["x0"] = round(max(prof["notes"].get("x0", mx), max(right, mark["x"] + mark["w"]) + 0.02), 4)
    else:
        ftr["text"] = "firm"
    notes["x1"] = round(min(notes["x1"], ftr.get("page_x1", 1 - mx) - 0.06), 4)   # clear of the page number
    prof["footer"] = ftr
    prof["notes"] = notes
    if not prof.get("panel_title"):   # never the bright accent: the house's dark colour, a step over the body
        prof["panel_title"] = {"size": round(size * 1.1, 4), "color": prof["palette"].get("primary", "202020")}
    out = [{k: b[k] for k in ("x", "y", "w", "h", "kind", "lines", "pitch")} for b in boxes]
    return {"profile": prof, "boxes": out, "body": _union(out), "size": lay["size"], "exemplar": str(page_path)}


def _union(boxes):
    if not boxes:
        return None
    x0, y0 = min(b["x"] for b in boxes), min(b["y"] for b in boxes)
    x1, y1 = max(b["x"] + b["w"] for b in boxes), max(b["y"] + b["h"] for b in boxes)
    return [round(x0, 4), round(y0, 4), round(x1 - x0, 4), round(y1 - y0, 4)]


def capacity(box, profile, size) -> dict:
    """Rows (panel title and header already taken off), numeric columns and characters a line that a box holds."""
    body = ft._pt(profile["body"]["size"], size)
    pitch = max(body * profile["body"]["row_pitch"], body * rp.LINE + 0.01 * 72)
    h_pt = rp.W * size[1] / size[0] / rp.PT * box["h"]
    w_pt = rp.W / rp.PT * box["w"]
    num = (rp.text_w("1,234.5", body) + 2 * rp.CELL_MX) / rp.PT
    return {"rows": max(int(h_pt / pitch) - 2, 1), "columns": max(1 + int(0.75 * w_pt / num), 2),
            "line_chars": int(w_pt / (ft.EM * body))}


def describe(fr) -> str:
    """The grid as hard limits for the spec prompt."""
    boxes, prof, size = fr["boxes"], fr["profile"], fr["size"]
    lines = ["PAGE GRID (binding). The slide is drawn in the grid of one of this firm's own pages: fixed boxes, "
             "fixed type size and row pitch. Content that exceeds a box is cut to a continuation page; content that "
             "leaves a box under two thirds full reads as a half-empty page."]
    for i, b in enumerate(boxes, 1):
        c = capacity(b, prof, size)
        where = ("full width" if b["w"] >= 0.8 else f"{'left' if b['x'] < 0.35 else 'right' if b['x'] + b['w'] > 0.7 else 'middle'} "
                 f"{b['w']:.0%} of the width")
        lines.append(f"- Box {i} ({where}, {b['h']:.0%} of the page height): up to {c['rows']} table rows in total "
                     f"(each panel in it also costs 2 rows for its title and header; a cell that wraps costs a row "
                     f"per line), up to {c['columns']} columns, about {c['line_chars']} characters a line.")
    n = len(boxes)
    lines.append(f"Write the panels in box order. Use {n} to {max(n + 2, 3)} panels: panels that share a box must "
                 "have consecutive `row` numbers or the same `row`. Aim for 70-100% of each box's rows, with rows of "
                 "the kind this page type carries (more peers or deals, their statistics rows, further disclosed "
                 "metric columns); never pad with a projections table on a comps or precedents page, and never with "
                 "n.a. rows." if n else "")
    lines.append("For a football_field layout the chart takes the whole grid; the limits above then apply to its "
                 "bars plus strip rows.")
    return "\n".join(l for l in lines if l)


def _weight(p):
    if p.get("kind") == "bullets":
        return sum(1 + len(str(r["cells"][0])) // 60 for r in p.get("rows") or []) + 1
    return len(p.get("rows") or []) + 2


def assign(slide, fr) -> dict:
    """The slide with `frame`: each panel-row group goes to a box, in order, so that the groups' row weights follow
    the boxes' areas; boxes left over are merged into their neighbours first."""
    sl = dict(slide)
    boxes = [dict(b) for b in fr["boxes"]]
    body = fr["body"]
    if sl.get("layout") != "tables" or sl.get("side") or not sl.get("panels") or not boxes:
        sl["frame"] = {"body": body}
        return sl
    panels = [dict(p) for p in sl["panels"]]
    if not any("row" in p for p in panels):
        for i, p in enumerate(panels, 1):
            p["row"] = i
    keys = sorted({p.get("row", 1) for p in panels})
    groups = [[i for i, p in enumerate(panels) if p.get("row", 1) == k] for k in keys]
    while len(boxes) > len(groups):   # merge the pair whose union wastes the least area
        best = None
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                u = _union([boxes[i], boxes[j]])
                waste = u[2] * u[3] - boxes[i]["w"] * boxes[i]["h"] - boxes[j]["w"] * boxes[j]["h"]
                if best is None or waste < best[0]:
                    best = (waste, i, j, u)
        _, i, j, u = best
        boxes[i] = dict(boxes[i], x=u[0], y=u[1], w=u[2], h=u[3])
        del boxes[j]
    boxes.sort(key=lambda b: (round(b["y"] / 0.04), b["x"]))
    # contiguous partition of the groups over the boxes: weights follow areas
    w = [sum(_weight(panels[i]) for i in g) for g in groups]
    area = [b["w"] * b["h"] for b in boxes]
    n, k = len(groups), len(boxes)
    best = {}

    def cost(a, b, j):
        return abs(sum(w[a:b]) / sum(w) - area[j] / sum(area))

    def solve(a, j):
        if j == k - 1:
            return cost(a, n, j), [n]
        if (a, j) not in best:
            best[(a, j)] = min(((cost(a, b, j) + solve(b, j + 1)[0], [b] + solve(b, j + 1)[1])
                                for b in range(a + 1, n - (k - j - 1) + 1)), key=lambda t: t[0])
        return best[(a, j)]

    cuts, a, out = solve(0, 0)[1], 0, []
    for b, bx in zip(cuts, boxes):
        out.append({"x": bx["x"], "y": bx["y"], "w": bx["w"], "h": bx["h"],
                    "panels": [i for g in groups[a:b] for i in g]})
        a = b
    sl["panels"] = panels
    sl["frame"] = {"body": body, "boxes": out}
    return sl


# ---------- overflow: what a book does when content does not fit ----------

def _renders(slide, style, size, deck=None):
    """(geometry, None) or (None, error) for one slide; football fields get the horizontal-bands retry."""
    m = cp.measure(slide, style, size, deck or {"firm": FIRM})
    return (None, m["error"]) if "error" in m else (m, None)


def valid(slide, style, size, limits=cp.STRICT):
    """(True, "") when the slide renders and passes compose's hard rules as drawn; else (False, reason)."""
    total, why = cp.score(cp.measure(slide, style, size, {"firm": FIRM}), None, 7.0, slide, **limits)
    return (True, "") if total is not None else (False, why)


def _notes_floor(slide, style, size):
    """Top of the notes block as drawn (page fraction), or None when the slide has no notes."""
    bare = {"layout": "tables", "title": slide.get("title", ""), "subtitle": slide.get("subtitle", ""),
            "panels": [], "footnotes": slide.get("footnotes") or [], "source": slide.get("source") or ""}
    m, _ = _renders(bare, style, size)
    if not m:
        return None
    ys = [e[3] for e in cp.elements(m["xml"]) if e[1].startswith("Notes")]
    return min(ys) / m["H"] if ys else None


def _clip(slide, floor, gap=0.012):
    """The body and its boxes end above the notes: notes grow upward on a bank page and the body gives way."""
    fr = slide.get("frame")
    if not fr or floor is None:
        return slide
    lim = floor - gap
    cut = lambda b: dict(b, h=round(max(min(b["y"] + b["h"], lim) - b["y"], 0.02), 4))
    body = fr["body"]
    new = {"body": [body[0], body[1], body[2], round(max(min(body[1] + body[3], lim) - body[1], 0.05), 4)]}
    if fr.get("boxes"):
        new["boxes"] = [cut(b) for b in fr["boxes"]]
    return dict(slide, frame=new)


def _cont(title):
    return title if title.rstrip().endswith("(cont'd)") else f"{title.rstrip()} (cont'd)"


def _split_rows(slide, fits):
    """(first page, continuation) with the longest table cut at the most rows that still fit, or None."""
    panels = slide.get("panels") or []
    tabs = [i for i, p in enumerate(panels) if p.get("kind") == "table" and len(p.get("rows") or []) >= 4]
    for i in sorted(tabs, key=lambda i: -len(panels[i]["rows"])):
        rows = panels[i]["rows"]
        with_n = lambda n: dict(slide, panels=[dict(p, rows=rows[:n]) if j == i else p for j, p in enumerate(panels)])
        if not fits(with_n(2)):
            continue
        lo, hi = 2, len(rows) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            lo, hi = (mid, hi) if fits(with_n(mid)) else (lo, mid - 1)
        rest = dict(panels[i], rows=rows[lo:], row=1)
        rest.pop("marks", None)
        fr = slide.get("frame")
        nxt = {"layout": "tables", "title": _cont(slide.get("title", "")), "subtitle": slide.get("subtitle", ""),
               "panels": [rest], "footnotes": [], "source": slide.get("source") or ""}
        if fr:
            b = fr["body"]
            nxt["frame"] = {"body": b, "boxes": [{"x": b[0], "y": b[1], "w": b[2], "h": b[3], "panels": [0]}]}
        return with_n(lo), nxt
    return None


def _split_panels(slide, fr, fits):
    """(first page, continuation) with the last panels moved to the next page, or None."""
    panels = slide.get("panels") or []
    old = slide.get("frame")
    floor = old["body"][1] + old["body"][3] if old else None

    def page(ps, title):
        sl = {**{k: v for k, v in slide.items() if k != "frame"}, "panels": [dict(p) for p in ps], "title": title}
        return _clip(assign(sl, fr), floor, gap=0) if fr else sl

    for keep in range(len(panels) - 1, 0, -1):
        a = page(panels[:keep], slide.get("title", ""))
        if fits(a):
            return a, dict(page(panels[keep:], _cont(slide.get("title", ""))), footnotes=[])
    return None


def _drop_rows(slide, fits):
    """Last resort on a final page: rows that are not subtotal, highlight or summary rows are dropped from the
    bottom of the longest table until it fits, and a note says how many."""
    panels = slide.get("panels") or []
    tabs = sorted((i for i, p in enumerate(panels) if p.get("kind") == "table"), key=lambda i: -len(panels[i]["rows"]))
    for i in tabs:
        rows = list(panels[i]["rows"])
        dropped = 0
        while True:
            idx = next((k for k in range(len(rows) - 1, -1, -1) if not rows[k].get("style")
                        and not _SUMMARY.search(str(rows[k]["cells"][0]))), None)
            if idx is None or len(rows) <= 2:
                break
            del rows[idx]
            dropped += 1
            note = f"Note: {dropped} further row{'s' if dropped > 1 else ''} of {panels[i].get('title') or 'the table'} not shown."
            cand = dict(slide, panels=[dict(p, rows=rows) if j == i else p for j, p in enumerate(panels)],
                        footnotes=(slide.get("footnotes") or []) + [note])
            if fits(cand):
                return cand, dropped
    return None


def _heading(slide, err):
    """A heading the house cannot draw: a title is split at its last dash or colon into title and subtitle; a
    subtitle that still does not fit becomes the first note. None when the error is not about the heading."""
    m = re.search(r"text does not fit [^:]*: '(.{12,})", err or "")
    if not m:
        return None
    frag = m.group(1).rstrip("'")[:40].lower()
    title, sub = slide.get("title") or "", slide.get("subtitle") or ""
    if title.lower().startswith(frag[:25]) or frag[:25] in title.lower():
        parts = re.split(r"\s+[–—-]\s+|:\s+", title)
        if len(parts) < 2:
            return None
        head, tail = parts[0], title[len(parts[0]):].lstrip(" –—-:")
        return dict(slide, title=head, subtitle=f"{tail}; {sub}" if sub else tail)
    if sub and (sub.lower().startswith(frag[:25]) or frag[:25] in sub.lower()):
        return dict(slide, subtitle="", footnotes=[f"Note: {sub.rstrip('.')}."] + (slide.get("footnotes") or []))
    return None


def _ladder(slide, fits, error, fr=None, max_pages=4):
    """Pages [slide, ...] and a log of what was done. `fits(slide) -> bool`; `error(slide) -> str | None`."""
    pages, log, todo = [], [], slide
    while todo is not None:
        for _ in range(3):   # heading first: it fails before anything else is drawn
            if fits(todo):
                break
            fixed = _heading(todo, error(todo))
            if not fixed:
                break
            todo = fixed
            log.append("heading split")
        carried = []
        while not fits(todo) and re.search(r"notes .*do not fit|footnotes and source", error(todo) or "") \
                and todo.get("footnotes"):   # notes the page cannot hold move to a notes page
            carried.insert(0, todo["footnotes"][-1])
            todo = dict(todo, footnotes=todo["footnotes"][:-1])
        if carried:
            log.append(f"{len(carried)} notes moved")
            notes_page = {"layout": "tables", "title": _cont(todo.get("title", "")), "subtitle": "", "footnotes": [],
                          "source": todo.get("source") or "",
                          "panels": [{"kind": "bullets", "title": "Notes", "row": 1,
                                      "rows": [{"cells": [c]} for c in carried]}]}
            if todo.get("frame"):
                b = todo["frame"]["body"]
                notes_page["frame"] = {"body": b, "boxes": [{"x": b[0], "y": b[1], "w": b[2], "h": b[3], "panels": [0]}]}
        if fits(todo) and not carried:
            pages.append(todo)
            break
        if fits(todo):
            pages += [todo, notes_page]
            break
        last = len(pages) + 1 >= max_pages
        step = None if last else (_split_rows(todo, fits) or _split_panels(todo, fr, fits))
        if step:
            pages.append(step[0])
            log.append("continuation")
            todo = step[1]
            continue
        d = _drop_rows(todo, fits)
        if d:
            pages.append(d[0])
            log.append(f"dropped {d[1]} rows")
        else:
            log.append("failed: " + str(error(todo))[:120])
            pages.append(todo)
        break
    return pages, log


def pour(slide, fr, max_pages=4) -> dict:
    """The slide drawn in the exemplar's frame: {"pages": [slide with `frame`], "log", "ok": every page renders}."""
    if slide.get("strip") and fr["profile"]["table"].get("header_fill"):
        # shortcut: the football-field strip draws header text without the header band, so white-on-band headers
        # would vanish; the strip keeps the house's dark colour. Upgrade: draw the band in render_pptx._strip.
        tb = {k: v for k, v in fr["profile"]["table"].items() if k not in ("header_fill", "header_color")}
        fr = dict(fr, profile=dict(fr["profile"], table=tb))
    style, size = fr["profile"], fr["size"]
    sl = ft.tidy(slide, style)
    for _ in range(3):   # the heading is settled first: the notes floor is measured on a page that draws
        bare = dict(sl, layout="tables", panels=[], footnotes=[], source="")
        bare.pop("frame", None)
        fixed = _heading(sl, _renders(bare, style, size)[1])
        if not fixed:
            break
        sl = fixed
    sl = _clip(assign(sl, fr), _notes_floor(sl, style, size))
    fits = lambda s: _renders(s, style, size)[1] is None
    pages, log = _ladder(sl, fits, lambda s: _renders(s, style, size)[1], fr, max_pages)
    return {"pages": pages, "log": log, "ok": all(fits(p) for p in pages), "frame": fr}


def paginate(slide, style, size, max_pages=4, check=None) -> dict:
    """The same ladder in a hand style with no exemplar boxes. A page "fits" when `check(slide) -> (ok, why)`
    passes (default: renders and passes compose's STRICT hard rules as written)."""
    check = check or (lambda s: valid(s, style, size))
    cache = {}

    def run(s):
        k = repr(s)
        if k not in cache:
            cache[k] = check(s)
        return cache[k]

    pages, log = _ladder(slide, lambda s: run(s)[0], lambda s: _renders(s, style, size)[1] or run(s)[1], None, max_pages)
    return {"pages": pages, "log": log, "ok": all(run(p)[0] for p in pages)}


def render(pages, fr, out: Path, deck=None, receipts=None, png_width=None) -> list:
    """Writes the pages as one .pptx (and PNGs when png_width is given); returns the PNG paths."""
    out = Path(out)
    spec = {"spec": 2, "deck": dict(deck or {}, firm=FIRM), "slides": pages, "receipts": receipts or []}
    opts = {}
    try:
        rp.render(spec, out, fr["size"], style=fr["profile"])
    except ValueError:
        opts = {"horizontal_bands": True}
        rp.render(spec, out, fr["size"], style=fr["profile"], **opts)
    if not png_width:
        return []
    with tempfile.TemporaryDirectory() as td:
        pngs = rp.to_png(out, Path(td), width=png_width)
        kept = []
        for i, p in enumerate(pngs, 1):
            dst = out.with_name(f"{out.stem}-p{i}.png")
            dst.write_bytes(p.read_bytes())
            kept.append(dst)
    return kept
