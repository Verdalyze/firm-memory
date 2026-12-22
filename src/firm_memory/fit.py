"""Content that fits the house (wave 3 L, docs/research/2026-12-23-wave3-l-fit.md). Opt-in, house path only.

- `budget` turns a measured house profile and page size into hard content limits (rows, columns, bullet lines,
  characters per title, subtitle and notes); `limits_text` states them in the prompt.
- `over` checks a slide against those limits; `trial` composes it and, when no arrangement survives, says what was
  measured ("table has 31 rows, slot holds 22") so the repair round knows what to cut or add.
- `tidy` fixes, without the model, a duplicate source line and a subtitle the house has no slot for.
- `thin` flags a peer or deal table with fewer than 3 entries; `date_warnings` a price labelled with the wrong date.
"""
import math
import re

from . import compose as cp
from . import render_pptx as rp
from . import spec as sm

NOTE_LINES = 6   # notes reserved under the content; the notes limit is the same 6 lines
EM = 0.55        # average advance of mixed text, in em (Arial, a little bold headroom)


def _pt(frac, size):
    """Profile sizes are fractions of page height; the renderer's page is rp.W wide."""
    return frac * rp.W * size[1] / size[0] / rp.PT


def budget(profile, size) -> dict:
    """Hard limits for one slide in this house: rows of a full-width table at the house row pitch (panel title and
    header included in the height), columns, bullet lines, and characters per title, subtitle and notes."""
    w_pt = rp.W / rp.PT
    body = _pt(profile["body"]["size"], size)
    # the renderer never sets a row tighter than one line plus 0.01 in of padding, whatever pitch was measured
    pitch = max(body * profile["body"]["row_pitch"], body * rp.LINE + 0.01 * 72)
    note = _pt(profile["notes"]["size"], size)
    h_pt = rp.W * size[1] / size[0] / rp.PT
    top, bottom = profile.get("content_top", 0.15) * h_pt, profile["notes"]["bottom"] * h_pt
    avail = bottom - NOTE_LINES * note * rp.LINE - top
    cw = w_pt * (1 - 2 * profile.get("margin", 0.057))
    num = (rp.text_w("1,234.5", body) + 2 * rp.CELL_MX) / rp.PT  # a typical figure, cell padding included
    hd, sub = profile["title"], profile.get("subtitle")
    title_w = w_pt * (hd.get("x1", 1 - profile.get("margin", 0.057)) - hd.get("x", profile.get("margin", 0.057)))
    tpt = _pt(hd["size"], size)
    n = profile["notes"]
    notes_w = w_pt * (n.get("x1", 1 - profile.get("margin", 0.057)) - n.get("x0", profile.get("margin", 0.057)))
    return {
        "rows": max(int(avail / pitch) - 2, 1),
        # compose rejects an empty band over 15% of the content height: a lone table needs about this many rows
        "fill_rows": max(int(avail / pitch) - 2 - int(0.15 * avail / pitch) + 1, 1),
        "columns": max(1 + int(0.75 * cw / num), 2),
        "bullet_lines": int(avail / (body * rp.LINE)),
        "line_chars": int(cw / (EM * body)),
        "title_chars": min(int(title_w / (EM * tpt)) * hd.get("max_lines", 2), 90),  # spec.check caps titles at 90
        "subtitle_chars": int(title_w / (EM * _pt(sub["size"], size))) * sub.get("max_lines", 1) if sub else 0,
        "notes_chars": int(notes_w / (EM * note)) * n.get("columns", 1) * NOTE_LINES,
        "body_pt": round(body, 1), "pitch_pt": pitch, "avail_pt": avail,
    }


def limits_text(b) -> str:
    sub = (f"subtitle ≤ {b['subtitle_chars']} characters" if b["subtitle_chars"]
           else "no subtitle (this house has no subtitle slot: leave it empty)")
    return (f"Hard limits for this house's page, measured from its type size and row pitch (over-filled pages are "
            f"rejected, and so are pages that leave a tall empty band, so fill to these limits, not past them):\n"
            f"- a full-width table holds at most {b['rows']} rows (panels stacked in rows share those {b['rows']} "
            f"rows; each extra panel costs 2 rows for its title and header); a page whose panels stack to fewer than "
            f"{b['fill_rows']} rows leaves an empty band, so then add a disclosed panel or more disclosed rows\n"
            f"- at most {b['columns']} columns in one full-width table, label column included; panels side by side "
            f"share that width\n"
            f"- bullets: at most {b['bullet_lines']} lines in total; a line holds about {b['line_chars']} characters "
            f"at full width, half that in a half-width column\n"
            f"- title ≤ {b['title_chars']} characters; {sub}\n"
            f"- source plus footnotes ≤ {b['notes_chars']} characters in total; one source line only (never a "
            f"footnote that starts \"Source:\")\n"
            f"- football field: bar rows plus strip rows ≤ {b['rows']}\n"
            f"If the facts give fewer than 3 peers or transactions, do not draw a peer or deal table: show each one's "
            f"disclosed metrics in a labelled panel beside the applied range and the implied value per share, as "
            f"one combined page.")


def _table_rows(p):
    return len(p.get("rows") or [])


def _texts(r, p):
    return ([str(r.get("label", ""))] if p.get("kind") == "grid" else []) + [str(c) for c in r.get("cells") or []]


def _body_lines(p, chars):
    """Body lines of a panel `chars` characters wide once long cells wrap: each column gets a share of the width in
    proportion to its longest cell (at least 8 characters), and a row is as tall as its most wrapped cell."""
    rows = p.get("rows") or []
    if p.get("kind") == "bullets":
        return sum(math.ceil(len(" ".join(_texts(r, p))) / max(chars, 1)) or 1 for r in rows)
    texts = [_texts(r, p) for r in rows]
    width = max((len(t) for t in texts), default=0)
    want = [max([len(t[j]) for t in texts if j < len(t)] + [4]) for j in range(width)]
    if sum(want) <= chars:
        return len(rows)
    share = [max(w * chars / sum(want), min(w, 8)) for w in want]
    return sum(max((math.ceil(len(c) / share[j]) for j, c in enumerate(t)), default=1) for t in texts)


def over(slide, b) -> list[str]:
    """Static checks of `slide` against budget `b`; each message says what was measured and what to do."""
    out = []
    t, s = slide.get("title") or "", slide.get("subtitle") or ""
    if len(t) > b["title_chars"]:
        out.append(f"title has {len(t)} characters; this house's title holds {b['title_chars']}: shorten it")
    if b["subtitle_chars"] and len(s) > b["subtitle_chars"]:
        out.append(f"subtitle has {len(s)} characters; the slot holds {b['subtitle_chars']}: shorten it")
    notes = len(slide.get("source") or "") + sum(len(f) for f in slide.get("footnotes") or [])
    if notes > b["notes_chars"]:
        out.append(f"source and footnotes have {notes} characters; the notes area holds {b['notes_chars']}: "
                   f"cut {notes - b['notes_chars']} characters (drop methodology prose, keep definitions)")
    for p in slide.get("panels") or []:
        name = p.get("title") or p.get("kind")
        n, cols = _table_rows(p), len(p.get("columns") or []) + (p.get("kind") == "grid")
        lines = _body_lines(p, b["line_chars"]) if p.get("kind") in ("table", "grid", "labelled") else 0
        if p.get("kind") in ("table", "grid", "labelled") and n > b["rows"]:
            out.append(f"table {name!r} has {n} rows; a full-width table in this house holds {b['rows']}: drop or "
                       f"merge {n - b['rows']} rows")
        elif lines > b["rows"]:
            out.append(f"table {name!r} has {n} rows, but its long cells wrap to about {lines} lines at full width; "
                       f"this house holds {b['rows']}: cut the longest column to a few words per row or drop "
                       f"{math.ceil((lines - b['rows']) * n / lines)} rows")
        if p.get("kind") in ("table", "grid") and cols > b["columns"]:
            out.append(f"table {name!r} has {cols} columns; a full-width table holds {b['columns']}: drop or merge "
                       f"{cols - b['columns']} columns")
        if p.get("kind") == "bullets":
            lines = sum(math.ceil(len((r.get("cells") or [""])[0]) / max(b["line_chars"] // 2, 1)) for r in p.get("rows") or [])
            if lines > b["bullet_lines"]:
                out.append(f"bullets {name!r} need about {lines} half-width lines; the page holds "
                           f"{b['bullet_lines']}: cut {lines - b['bullet_lines']} lines")
    if slide.get("layout") == "football_field":
        n = sum(len(g.get("rows") or []) for g in slide.get("groups") or []) + len((slide.get("strip") or {}).get("rows") or [])
        if n > b["rows"]:
            out.append(f"the football field has {n} bar and strip rows; this house holds {b['rows']}: drop "
                       f"{n - b['rows']} rows (a strip row or a reference row first)")
    return out


def _by_row(slide, chars=10 ** 6):
    """Lines each row of panels needs as written: the tallest panel in the row, wrapped at its share of `chars`
    characters (the row's panels split the width evenly), plus its title and header."""
    panels = slide.get("panels") or []
    count = {}
    for p in panels:
        count[p.get("row", 1)] = count.get(p.get("row", 1), 0) + 1
    by_row = {}
    for p in panels:
        r = p.get("row", 1)
        need = _body_lines(p, chars // count[r]) + (2 if p.get("kind") in ("table", "grid") else 1)
        by_row[r] = max(by_row.get(r, 0), need)
    return dict(sorted(by_row.items()))


def _stacked_lines(slide, chars=10 ** 6):
    return sum(_by_row(slide, chars).values())


def explain(slide, b, err):
    """A renderer error made precise: the lines each row of panels needs against what the page holds."""
    if slide.get("layout") != "tables":
        return err
    rows, cap = _by_row(slide, b["line_chars"]), b["rows"] + 2
    need = sum(rows.values())
    each = ", ".join(f"row {r}: {n}" for r, n in rows.items())
    tail = (f"remove about {need - cap} rows (drop or merge rows) or put a small panel beside another" if need > cap
            else "the lines fit, so a row of panels is too wide: put the widest table alone in its row, drop columns "
                 "or shorten long cells")
    return (f"{err.split(';')[0]}; measured: the panels need {need} lines stacked as written ({each}, panel title, "
            f"header and wrapped cells included) and this page holds {cap}: {tail}")


def trial(slide, profile, size, b, k=3):
    """(compose result, problems): compose the slide in the house; when nothing survives, the measured reasons."""
    picked = cp.compose(slide, style=profile, size=size, k=k, min_diff=cp.DISTINCT)
    if picked["picked"]:
        return picked, []
    m = cp.measure(slide, profile, size)
    total, why = cp.score(m, None, 7.0, slide, **cp.STRICT)
    if total is not None:  # compose's rearrangements fail but the model's own passes the same hard rules: keep it
        own = {"slide": slide, "family": "own", "score": round(total, 4), "terms": why,
               "desc": cp.descriptor("own", m), "opts": m["opts"]}
        return dict(picked, picked=[own], pool=1), []
    rej = ", ".join(f"{k}: {v}" for k, v in sorted(picked["rejected"].items(), key=lambda kv: -kv[1]))
    probs = [f"trial layout: none of the arrangements of this content passes the house's layout rules ({rej})"]
    lines = _stacked_lines(slide, b["line_chars"])
    cap = b["rows"] + 2
    if why.startswith("does not fit"):
        msg = f"your arrangement does not fit: {why[len('does not fit: '):]}"
        if slide.get("layout") == "tables":
            msg += (f"; its panels need about {lines} lines stacked as written and this page holds about {cap}: "
                    + (f"remove about {lines - cap} rows (drop or merge rows) or put a small panel beside another"
                       if lines > cap else "put the widest table alone in its row, shorten long cells or notes"))
        probs.append(msg)
    elif why.startswith("orphan band"):
        pct = float(re.search(r"(\d+)%", why).group(1)) / 100
        add = max(1, math.ceil((pct - cp.STRICT["max_band"]) * b["avail_pt"] / b["pitch_pt"]))
        probs.append(f"your arrangement leaves {pct:.0%} of the content height empty (the house allows "
                     f"{cp.STRICT['max_band']:.0%}): add at least {add} rows of disclosed content (more peers, transactions or metric columns from the "
                     f"facts) or a further panel; never pad with n.a.")
    elif why.startswith("orphan whitespace"):
        probs.append(f"your arrangement: {why}; widen that row's panels with more disclosed columns, or stack them")
    elif why.startswith("stretched"):
        probs.append(f"your arrangement: {why}; add disclosed columns to that table or put a panel beside it")
    elif why.startswith("ragged"):
        probs.append(f"your arrangement: {why}; panels side by side should have about the same number of rows")
    else:
        probs.append(f"your arrangement: {why}")
    return picked, probs


_SRC = re.compile(r"^\s*sources?\s*:\s*", re.I)


def _norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def tidy(slide, profile, b=None) -> dict:
    """One source line (a footnote that starts "Source:" is merged into it, repeats dropped), and a subtitle the house
    has no slot for moved into the title when it fits, else into the first note. Returns a new slide."""
    sl = dict(slide)
    srcs = [_SRC.sub("", sl.get("source") or "")] + [_SRC.sub("", f) for f in sl.get("footnotes") or [] if _SRC.match(f)]
    srcs = sorted((x.strip() for x in srcs if x.strip()), key=len, reverse=True)
    merged = []
    for x in srcs:
        n = _norm(x)
        if any(n in _norm(m) or n.split()[:3] == _norm(m).split()[:3] for m in merged):
            continue
        merged.append(x.rstrip(". "))
    sl["source"] = "; ".join(merged) + ("." if merged else "")
    sl["footnotes"] = [f for f in sl.get("footnotes") or [] if not _SRC.match(f)]
    sub = (sl.get("subtitle") or "").strip()
    if sub and not profile.get("subtitle"):
        room = (b or {}).get("title_chars", 90)
        joined = f"{sl.get('title', '').rstrip()}: {sub}"
        if len(joined) <= min(room, 90):
            sl["title"] = joined
        else:
            sl["footnotes"] = [f"Note: {sub.rstrip('.')}."] + sl["footnotes"]
        sl["subtitle"] = ""
    return sl


_PEER_TYPES = re.compile(r"comp|trading|precedent|transaction", re.I)  # not premiums: quartile tables are the page
_SUMMARY_ROW = re.compile(r"\b(mean|median|average|high|low|quartile|max|min)\b", re.I)


def thin(slide, slide_type) -> list[str]:
    """A peer or deal table with fewer than 3 entries is not analysis (wave 2 G, EV-COMPS: 2 peers, 2 thin tables)."""
    if not _PEER_TYPES.search(slide_type or "") or slide.get("layout") != "tables":
        return []
    tables = [p for p in slide.get("panels") or [] if p.get("kind") == "table"]
    if not tables or any(p.get("kind") == "labelled" for p in slide.get("panels") or []):  # the combined page
        return []
    main = max(tables, key=_table_rows)
    na = lambda r: sum(bool(sm._NA.match(str(c))) for c in (r.get("cells") or [])[1:]) * 2 > len(r.get("cells") or [])
    entries = [r for r in main.get("rows") or [] if r.get("style") not in ("subtotal", "highlight")
               and not _SUMMARY_ROW.search(str((r.get("cells") or [""])[0])) and not na(r)]  # the target is not a peer
    if len(entries) >= 3:
        return []
    return [f"table {main.get('title')!r} has only {len(entries)} peers or transactions, which reads as a thin page: "
            "show each one's disclosed metrics in a labelled panel beside the applied range and the implied value "
            "per share, as one combined page"]


_MONTHS = {m: i for i, m in enumerate(("january february march april may june july august september october "
                                       "november december").split(), 1)}
_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b|\b(" + "|".join(_MONTHS) + r")\.?\s+(\d{1,2}),?\s+(\d{4})", re.I)


def _dates(text):
    out = set()
    for m in _DATE.finditer(text):
        if m.group(1):
            y = int(m.group(3))
            out.add((y % 100, int(m.group(1)), int(m.group(2))))
        else:
            out.add((int(m.group(6)) % 100, _MONTHS[m.group(4).lower()], int(m.group(5))))
    return out


def date_warnings(spec, facts) -> list[str]:
    """A labelled price that names a date the facts never put next to that number (the facts give it with other
    dates only). Same matching as spec.role_warnings."""
    out = []
    for label, value in sm._labelled_prices(spec):
        mine = _dates(label)
        if not mine:
            continue
        for v in sm.numbers_in(value)[:1]:
            shown = f"{v:,.2f}".rstrip("0").rstrip(".")
            pat = re.compile(r"(?<![\d.,])\$?" + re.escape(shown).replace(",", ",?") + r"(\.0+)?(?![\d,]|\.\d)")
            found = set().union(*([_dates(sm._sentence(facts, m.start(), m.end())) for m in pat.finditer(facts)] or [set()]))
            if found and not mine & found:
                fmt = lambda d: f"{d[1]}/{d[2]}/{d[0]:02d}"
                out.append(f"date: {label!r} shows {value!r}, but the facts give {v:g} as of "
                           f"{', '.join(sorted(map(fmt, found)))}")
    return out
