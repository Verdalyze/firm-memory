"""Opt-in chart grammar per filing (research HOR-r1, docs/research/protocols/HOR-r1-bank-chart.md).

A grammar records how one filing draws its charts, read by eye (colours and widths from pixels) from that filing's
OTHER chart pages, never from the page being replicated. It is applied in three places, none of them render_pptx.py:
  restyle(slide, g)  spec edits that change no number: number formats built from the data's own decimals, a value
                     dropped from a label only where the renderer prints the same value beside it, one-bar "groups"
                     turned into a category row, and line roles (group / emphasis) for colour;
  profile(prof, g)   keys the renderer already reads (bar_height);
  post(pptx, g)      edits on the written slide: bottom reference-line labels set side by side (Citi: as dashed
                     tags), value labels knocked out over the reference lines (and set regular where the filing does).
With g None every function returns its input unchanged, so default output stays byte-identical."""
import copy
import re
import zipfile
from pathlib import Path

# The six held-out test pages (wave 4 Q stems): no grammar may be read from them.
TEST_PAGES = ("tm2611660d2_ex99-cxiiiimg005", "tm2611660d2_ex99-cxiiiimg008", "ny20055352x2_ex16-ciislide9",
              "g75151ex16cxxvp11g1", "g75151ex16cxxvp20g1", "tm2611054d2_ex99-c3img005")

# Field values cite the training page they were read from. "range": grammar of range bars (football fields) and
# "columns": of column charts, each None where the filing has no training chart of that kind (protocol deviation D1).
GRAMMARS = {
    "gs": {
        "filing": "0001104659-26-043531",
        "trained_on": ["tm2611660d2_ex99-cxiiiimg0" + p for p in ("04", "07", "09", "11", "12", "13", "15", "18")],
        "number": {"currency": "$", "space": True},          # img013 "$ 20.00", img011 "$ 14.97", img012 "35.0 x"
        "range": None,                                        # no other range-bar page
        "columns": {"scheme": "group", "width": 0.66,         # img009 48/72, img013 87/131; img013 Buy/Hold by group
                    "lines": "coloured", "dash": "solid",     # img013 orange / green, img018 pale median: solid
                    "line_label": "end", "values": "bold"},   # img018 "Median: 5.7 x" at the line's end; img013 bold
    },
    "ms": {
        "filing": "0001140361-25-035726",
        "trained_on": ["ny20055352x2_ex16-ciislide" + p for p in ("4", "8", "10", "11", "12", "16", "17", "24")],
        "number": {"currency": "$", "space": False},         # slide 11 "$9.00", "Mean: $7.17"; slide 10 "$6.33"
        "range": None,                                        # slide 10 is a line chart, not range bars
        "columns": {"scheme": "single", "width": 0.56,        # slide 11 78/142, slide 12 85/150
                    "lines": "coloured", "dash": "dash",      # slide 11 teal dashed mean
                    "line_label": "end", "values": "regular"},
    },
    "citi": {
        "filing": "0001193125-26-362085",
        "trained_on": ["g75151ex16cxxvp%dg1" % p for p in (8, 9, 10, 12, 16, 17, 18, 19, 21)],
        "number": {"currency": "$", "space": False},         # p12 "$11.10", p10 "$1,438"
        "range": {"bar_height": 0.59,                         # p12: 38 px bars on a 64 px pitch
                  "line_label": "tag", "dash": "dash",        # p12: dashed lines, labels in dashed tags
                  "label_pos": "above",                       # p12 (re-read in HOR-r2): tags above the plot
                  "values": "regular"},                       # p12 "$10.60" regular, outside both ends
        "columns": {"scheme": "single", "width": 0.65,        # p18 82/124, p19 ~0.61, p10 ~0.69; p19 one colour
                    "lines": "coloured", "dash": "solid",     # p19 red, p18 light blue: solid
                    "line_label": "end", "values": "regular"},
    },
    "jpm": {
        "filing": "0001104659-26-063825",
        "trained_on": ["tm2611054d2_ex99-c3img0" + p for p in ("03", "04", "10")],
        "number": {"currency": "$", "space": False},         # img004 "$1.7", img010 "$22.00"
        "range": None,
        "columns": {"scheme": "single", "width": 0.35,        # img004: paired columns, legend top right
                    "lines": None, "dash": None, "line_label": None, "values": "regular"},
    },
}
FILINGS = {g["filing"]: k for k, g in GRAMMARS.items()}

# HOR-r2 cross-filing prior for football fields (protocols/HOR-r2-vertical-ff.md, "Prior, as read"): 61 football-field
# pages of other filings, classified by eye. Used only where a filing has no range-bar page of its own.
PRIOR = {"orient": "horizontal", "label_pos": "above", "n": 61,
         "counts": {"orient": {"horizontal": 55, "vertical": 6},
                    "label_pos": {"above": 43, "below": 8, "end": 1, "none": 9}}}


def select(g, oracle=None):
    """A copy of grammar `g` with the HOR-r2 football-field forms chosen (`ff`: orient, label_pos, source): the
    filing's own range-bar page first, else PRIOR. `oracle` ({"ff": {...}, "columns": {...}}) overrides fields with
    values read off the test page itself (the ceiling arm; its source is "oracle")."""
    if not g:
        return g
    out = copy.deepcopy(g)
    rng = g.get("range") or {}
    out["ff"] = {"orient": rng.get("orient", PRIOR["orient"]) if rng else PRIOR["orient"],
                 "label_pos": rng.get("label_pos") or PRIOR["label_pos"], "source": "filing" if rng else "prior"}
    if oracle:
        out["ff"].update(oracle.get("ff") or {})
        out["ff"]["source"] = "oracle" if oracle.get("ff") else out["ff"]["source"]
        if oracle.get("columns"):
            out["columns"] = {**(out.get("columns") or {}), **oracle["columns"]}
    return out


def _split(comment):
    k, sep, v = comment.partition(": ")
    return (k, v) if sep else None


def vertical_ff(sl):
    """Football-field slide `sl` (spec v2) as a `tables` slide: a range `columns` panel (one floating column per method)
    over a table with the methods as columns. Each comment "metric: value" becomes a row of the table when every
    method has the same metrics in the same order; otherwise the comments are set whole, one row per position.
    Every string is carried over verbatim (the axis is kept on the panel for provenance; it is not drawn)."""
    rows = [r for gr in sl.get("groups") or [] for r in gr["rows"]]
    ax = sl.get("axis") or {}
    chart = {"kind": "columns", "range": True, "title": "", "row": 1, "format": ax.get("format") or "0.00", "axis": ax,
             "categories": [r["label"] for r in rows], "basis": [r.get("basis") or "" for r in rows],
             "series": [{"name": "Low", "values": [r["low"] for r in rows]},
                        {"name": "High", "values": [r["high"] for r in rows]}],
             "markers": [list(r.get("markers") or []) for r in rows], "lines": list(sl.get("lines") or [])}
    if not any(chart["basis"]):
        del chart["basis"]
    coms = [r.get("comments") or [] for r in rows]
    pairs = [[_split(c) for c in cs_] for cs_ in coms]
    keys = [[p[0] if p else None for p in ps] for ps in pairs]
    if coms and all(k == keys[0] and None not in k for k in keys) and keys[0]:
        body = [{"cells": [k] + [ps[i][1] for ps in pairs]} for i, k in enumerate(keys[0])]
    else:
        n = max((len(c) for c in coms), default=0)
        body = [{"cells": [""] + [c[i] if i < len(c) else "" for c in coms]} for i in range(n)]
    out = {k: v for k, v in sl.items() if k not in ("layout", "axis", "columns", "lines", "groups")}
    out["layout"] = "tables"
    out["panels"] = [chart] + ([{"kind": "table", "title": "", "row": 2, "columns": [""] * (len(rows) + 1),
                                 "rows": body}] if body else [])
    return out

_NUM = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def grammar_for(page_path):
    """The grammar of the filing a corpus page belongs to (None if no grammar was recorded for it)."""
    acc = next((part for part in Path(page_path).parts if part in FILINGS), None)
    return GRAMMARS[FILINGS[acc]] if acc else None


def _f(s):
    return float(s.replace(",", ""))


def strip_value(label, value):
    """`label` without a closing copy of `value` ("Offer: $ 16.50" -> "Offer"), so a renderer that prints the value
    beside the label prints it once. Anything else, including a different number, is returned unchanged."""
    m = re.search(r"(?:\s*:\s*\(?[$€£]?|\s+\(?[$€£])\s?(-?\d[\d,]*(?:\.\d+)?)\s?[x%]?\)?\s*$", label)
    try:
        same = m and abs(_f(m.group(1)) - _f(str(value).replace("$", "").replace("%", "").replace("x", ""))) < 1e-9
    except ValueError:
        return label
    return label[:m.start()].rstrip(" :") if same and label[:m.start()].strip() else label


def number_format(values, currency, space, suffix=""):
    """A renderer format string ("$0.00") with the data's own decimals; the profile's numbers.space adds spacing."""
    dec = max((len(v.split(".")[1]) for v in values if "." in v), default=0)
    return f"{currency}0{'.' + '0' * dec if dec else ''}{suffix}"


def numbers(slide):
    """The set of numeric values printed anywhere in a slide's strings (exactness: restyle must keep it)."""
    out = set()

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k != "format":  # a format string is not printed
                    walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, str):
            out.update(_f(t) for t in _NUM.findall(o))
    walk(slide)
    return out


def restyle(slide, g):
    """`slide` (spec v2) redrawn in grammar `g`: a copy; no number is added, dropped or changed."""
    if not g:
        return slide
    sl = copy.deepcopy(slide)
    cur = (g.get("number") or {}).get("currency", "")
    if sl.get("layout") == "football_field":
        lines = sl.get("lines") or []
        money = any("$" in ln.get("label", "") for ln in lines)
        vals = [v for gr in sl.get("groups") or [] for r in gr["rows"] for v in (r.get("low"), r.get("high"))
                if isinstance(v, str) and _NUM.fullmatch(v)]
        if money and vals and not (sl.get("axis") or {}).get("format"):
            sl["axis"]["format"] = number_format(vals + [ln["value"] for ln in lines], cur, g["number"]["space"])
        for ln in lines:
            ln["label"] = strip_value(ln["label"], ln["value"])
        for gr in sl.get("groups") or []:
            for r in gr["rows"]:
                for m in r.get("markers") or []:
                    m["label"] = strip_value(m["label"], m["value"])
        if (g.get("ff") or {}).get("orient") == "vertical":
            return vertical_ff(sl)
    elif sl.get("layout") == "bars" and g.get("columns"):
        c = g["columns"]
        bars = sl.get("bars") or []
        groups = [b.get("group") for b in bars]
        if c["scheme"] == "single" and all(groups) and len(set(groups)) == len(bars):  # one bar per "group": categories
            sl["rows"] = [{"label": "", "cells": groups}] + list(sl.get("rows") or [])
            sl["bars"] = [{k: v for k, v in b.items() if k != "group"} for b in bars]
        for ln in sl.get("lines") or []:
            ln["label"] = strip_value(ln["label"], ln["value"])
            if c.get("lines") == "coloured" and not ln.get("emphasis") and not ln.get("group"):
                i0, i1 = ln.get("from", 0), ln.get("to", len(bars) - 1)
                span = {sl["bars"][i].get("group") for i in range(i0, i1 + 1)}
                rest = {b.get("group") for j, b in enumerate(sl["bars"]) if not i0 <= j <= i1}
                if i0 == 0 and i1 == len(bars) - 1:
                    ln["emphasis"] = True                      # a line over every bar: the page's key line
                elif len(span) == 1 and None not in span and not span & rest:
                    ln["group"] = span.pop()                   # a line over exactly one group: that group's colour
    return sl


def profile(prof, g):
    """`prof` with the renderer keys grammar `g` sets (a copy), or `prof` itself when there is nothing to set."""
    if not g or not g.get("range"):
        return prof
    out = copy.deepcopy(prof)
    out["bar_height"] = g["range"]["bar_height"]
    return out


# --- post-pass on the written slide ------------------------------------------------------------------------------
_SHAPE = re.compile(r"<p:(sp|cxnSp)>.*?</p:\1>", re.S)
_GAP = 27432  # 0.03 in


def _name(x):
    return re.search(r'name="([^"]*)"', x).group(1)


def _box(x):
    (ox, oy), (cx, cy) = (tuple(map(int, re.search(r'<a:off x="(-?\d+)" y="(-?\d+)"/>', x).groups())),
                          tuple(map(int, re.search(r'<a:ext cx="(\d+)" cy="(\d+)"/>', x).groups())))
    return ox, oy, cx, cy


def _move(x, ox, oy):
    return re.sub(r'<a:off x="-?\d+" y="-?\d+"/>', f'<a:off x="{ox}" y="{oy}"/>', x, count=1)


def post(pptx, g, slide_w=12192000):
    """Edits slide 1 of `pptx` in place for grammar `g` (see the module notes). No-op when g is None."""
    if not g:
        return
    pptx = Path(pptx)
    with zipfile.ZipFile(pptx) as z:
        files = {n: z.read(n) for n in z.namelist()}
    xml = files["ppt/slides/slide1.xml"].decode()
    shapes = [m.group(0) for m in _SHAPE.finditer(xml)]
    lines = {_name(s)[len("Line: "):]: _box(s) for s in shapes if _name(s).startswith("Line: ")}
    rng = g.get("range") or {}
    above = (g.get("ff") or {}).get("label_pos") == "above"
    new = {}
    # bottom labels (spec v2 `columns` football fields print them under the rows): side by side, left one leftwards
    bottom = [s for s in shapes if _name(s).startswith("Line label: ") and _name(s)[len("Line label: "):] in lines
              and _box(s)[1] >= sum(lines[_name(s)[len("Line label: "):]][1::2]) - _GAP]
    bottom.sort(key=lambda s: lines[_name(s)[len("Line label: "):]][0])
    placed = []
    ltop = min((lines[_name(s)[len("Line label: "):]][1] for s in bottom), default=0) + _GAP // 3
    for i, s in enumerate(bottom):
        lx = lines[_name(s)[len("Line label: "):]][0]
        _, y, w, h = _box(s)
        if len(bottom) == 1:  # one label: where the renderer put it (right of its line, as GS prints it)
            cands = [_box(s)[0]]
        else:
            cands = [lx + _GAP, lx - _GAP - w] if i else [lx - _GAP - w, lx + _GAP]
        cands = [c for c in cands if 0 <= c <= slide_w - w] or [min(max(lx - w // 2, 0), slide_w - w)]
        tier = 0
        while True:
            ok = [c for c in cands if not any(c < px1 and px0 < c + w and t == tier for px0, px1, t in placed)]
            if ok:
                break
            tier += 1
        x = ok[0]
        placed.append((x, x + w, tier))
        if above:  # HOR-r2 F3: over the plot, and the line starts under its label
            y = ltop
            ln = next(c for c in shapes if _name(c) == "Line: " + _name(s)[len("Line label: "):])
            lx0, ly0, lw0, lh0 = _box(ln)
            ny = y + (tier + 1) * h + _GAP // 3
            new[ln] = re.sub(r'<a:ext cx="\d+" cy="\d+"/>', f'<a:ext cx="{lw0}" cy="{max(ly0 + lh0 - ny, 0)}"/>',
                             _move(ln, lx0, ny), count=1)
        t = _move(s, x, y + tier * h)
        t = re.sub(r'algn="(?:l|r|ctr)"', 'algn="ctr"', t, count=1)
        if rng.get("line_label") == "tag":
            colour = re.search(r'<a:rPr[^>]*>\s*<a:solidFill><a:srgbClr val="([0-9A-Fa-f]{6})"', t).group(1)
            t = t.replace("<a:noFill/><a:ln><a:noFill/></a:ln></p:spPr>",
                          f'<a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:ln w="6350"><a:solidFill>'
                          f'<a:srgbClr val="{colour}"/></a:solidFill><a:prstDash val="dash"/></a:ln></p:spPr>', 1)
        new[s] = t
    # value labels knock out the reference lines under them: white ground, painted after every line
    values = [s for s in shapes if _name(s).startswith("Value: ")]
    for s in values:
        t = new.get(s, s).replace("<a:noFill/><a:ln><a:noFill/></a:ln></p:spPr>",
                                  '<a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr>', 1)
        if rng.get("values") == "regular":
            t = t.replace(' b="1"', ' b="0"')
        new[s] = t
    # HOR-r2 F2 on a `bars` slide: columns narrowed about their centre to the grammar's share of the slot (the
    # renderer draws 0.65), medians dashed and/or black where the grammar says so
    c = g.get("columns") or {}
    if c:
        for sh in shapes:
            n = _name(sh)
            if re.fullmatch(r"Column \d+", n) and c.get("width") and abs(c["width"] - 0.65) > 0.05:
                x, y, w, h = _box(sh)
                nw = round(w * c["width"] / 0.65)
                new[sh] = re.sub(r'<a:ext cx="\d+"', f'<a:ext cx="{nw}"', _move(sh, x + (w - nw) // 2, y), count=1)
            elif n.startswith("Bars line: ") and (c.get("dash") == "dash" or c.get("lines") == "black"):
                t = sh
                if c.get("lines") == "black":
                    t = re.sub(r'<a:srgbClr val="[0-9A-Fa-f]{6}"/>', '<a:srgbClr val="000000"/>', t)
                    t = re.sub(r'<a:ln w="\d+"', f'<a:ln w="{round(0.75 * 12700)}"', t, count=1)
                if c.get("dash") == "dash" and "prstDash" not in t:
                    t = t.replace("</a:ln>", '<a:prstDash val="dash"/></a:ln>', 1)
                new[sh] = t
            elif n.startswith("Bars line label: ") and c.get("lines") == "black":
                new[sh] = re.sub(r'<a:srgbClr val="[0-9A-Fa-f]{6}"/>', '<a:srgbClr val="000000"/>', sh)
    if not new:
        return
    for s, t in new.items():
        xml = xml.replace(s, "" if s in values else t, 1)
    xml = xml.replace("</p:spTree>", "".join(new[s] for s in values) + "</p:spTree>", 1)
    files["ppt/slides/slide1.xml"] = xml.encode()
    with zipfile.ZipFile(pptx, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in files.items():
            z.writestr(n, b)
