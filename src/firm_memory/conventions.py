"""Advisory convention checks a reader sees first and compose's hard rules do not (wave 5 AA,
docs/research/protocols/AA-gap-position.md): number formats, source and units lines, off-palette colour, number-column
alignment. Each check returns a list of findings (empty = clean). Opt-in: nothing in the pipeline calls them unless
asked (`check`, or `compose.compose(..., conventions=True)`)."""
import json
import re

_CELL_NOTE = re.compile(r"\s*\(\d{1,2}\)$")        # a footnote marker after a value: "$4.91 (3)"
_RANGE = re.compile(r"\s+[–—-]\s+")
_NEG_MINUS = re.compile(r"^\$?\s?[-–−]\s?\$?\s?\d")
_UNITS = re.compile(r"\$|€|£|US\$|in (millions|thousands|billions)|\bmm\b|\bbn\b|%|\(x\)|per share", re.I)
_SRGB = re.compile(r'srgbClr val="([0-9A-Fa-f]{6})"')


def number(cell):
    """Format features of one numeric value, or None if the cell is not a number (text, dates, n.a.)."""
    c = _CELL_NOTE.sub("", cell.strip()) if len(cell.strip()) > 4 else cell.strip()
    if not re.sub(r"[\s$€£()%xX,.\-–−]", "", c).isdigit():
        return None
    whole, _, dec = re.sub(r"[^\d.,]", "", c).partition(".")
    if not (whole.replace(",", "").isdigit() or dec.isdigit()) or "." in dec:
        return None
    val = int(whole.replace(",", "") or 0)
    tail = c.rstrip(")").rstrip()
    kind = "%" if tail.endswith("%") else "x" if tail[-1:] in "xX" else "plain"
    return {"neg_paren": c.startswith(("(", "$(")) and c.endswith(")"), "neg_minus": bool(_NEG_MINUS.match(c)),
            "sep": None if val < 1000 or (1900 <= val <= 2100 and "," not in whole and not dec) else "," in whole,
            "kind": kind, "dec": len(dec),
            "dollar": "$(" if "$(" in c else "($" if "($" in c else None,
            "dollar_space": None if "$" not in c else bool(re.search(r"\$\s", c)),
            "pct_space": None if kind != "%" else bool(re.search(r"\s%", c)),
            "mult_space": None if kind != "x" else bool(re.search(r"\s[xX]\)?$", c))}


def _numbers(cells):
    out = []
    for cell in cells:
        for part in _RANGE.split(cell.strip()):
            n = number(part)
            if n:
                out.append(n)
    return out


def formats(tables):
    """C1: mixed conventions within one table. `tables` is a list of tables, each a list of rows of cell strings
    (first column = labels, skipped). Findings: (table index, sub-check, the two forms seen)."""
    out = []
    for ti, rows in enumerate(tables):
        nums = _numbers(c for r in rows for c in r[1:])
        mixed = lambda key: {n[key] for n in nums if n[key] is not None}
        if any(n["neg_paren"] for n in nums) and any(n["neg_minus"] for n in nums):
            out.append((ti, "neg", "(1) and -1"))
        for key, name in (("sep", "sep"), ("dollar", "dollar"), ("dollar_space", "dollar"), ("pct_space", "pct"),
                          ("mult_space", "mult")):
            if len(mixed(key)) > 1:
                out.append((ti, name, sorted(map(str, mixed(key)))))
        for kind in ("%", "x"):
            d = {n["dec"] for n in nums if n["kind"] == kind}
            if len(d) > 1:
                out.append((ti, "dec", f"{kind} with {sorted(d)} decimals"))
    return out


def _panels(slide):
    return list(slide.get("panels") or []) + [p for k in ("side", "below") for p in (slide.get(k) or {}).get("panels", [])]


def spec_tables(slide):
    """Rows of cell strings of every table panel of a slide spec."""
    return [[list(r.get("cells", [])) for r in p.get("rows", [])] for p in _panels(slide) if p.get("kind") == "table"]


def _xml_tables(xml):
    """[[[(text, algn)] per cell] per row] per table of a slide's XML."""
    out = []
    for tbl in re.findall(r"<a:tbl>.*?</a:tbl>", xml, re.S):
        rows = []
        for tr in re.findall(r"<a:tr\b.*?</a:tr>", tbl, re.S):
            cells = []
            for tc in re.findall(r"<a:tc\b.*?</a:tc>", tr, re.S):
                txt = "".join(re.findall(r"<a:t>([^<]*)</a:t>", tc))
                al = re.search(r'<a:pPr[^>]*algn="(\w+)"', tc)
                cells.append((txt.replace("&amp;", "&"), al.group(1) if al else "l"))
            rows.append(cells)
        out.append(rows)
    return out


def xml_tables(xml):
    return [[[t for t, _ in r] for r in rows] for rows in _xml_tables(xml)]


def source_units(slide):
    """C2: findings "source" (numbers shown, no source line) and "units" (a numeric table, no units statement)."""
    out = []
    panels = _panels(slide)
    numeric = lambda p: any(_numbers(r.get("cells", [])[1:]) for r in p.get("rows", []))
    notes = [str(f) for f in slide.get("footnotes") or []]
    if any(p.get("kind") in ("table", "labelled") and numeric(p) for p in panels) and not (
            str(slide.get("source") or "").strip() or any(f.strip().lower().startswith("source") for f in notes)):
        out.append("source")
    texts = [slide.get("subtitle") or ""] + notes + [str(slide.get("source") or "")]
    texts += [str(p.get(k) or "") for p in panels for k in ("title", "units")]
    texts += [str((p.get("columns") or [""])[0]) for p in panels]
    if any(p.get("kind") == "table" and numeric(p) for p in panels) and not any(_UNITS.search(t) for t in texts):
        out.append("units")
    return out


def palette(style=None):
    """The colours a style may draw: the renderer's THEME, every 6-hex colour in the profile."""
    from . import render_pptx as rp
    st = rp.load_style(style) if style is not None else {}
    hexes = set(re.findall(r'"#?([0-9A-Fa-f]{6})"', json.dumps(st)))
    return {h.upper() for h in hexes} | {v.upper() for v in rp.THEME.values() if re.fullmatch(r"[0-9A-Fa-f]{6}", v)}


def off_palette(xml, style=None, tol=6):
    """C3: colours in the slide XML further than `tol` on some channel from every palette colour, neutrals allowed."""
    pal = [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in palette(style)]
    out = []
    for h in sorted({c.upper() for c in _SRGB.findall(xml)}):
        c = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
        if max(c) - min(c) <= 12:
            continue
        if all(max(abs(a - b) for a, b in zip(c, p)) > tol for p in pal):
            out.append(h)
    return out


def alignment(xml):
    """C4: number columns (below the header row) whose numeric cells are not all right-aligned.
    Findings: (table index, column, alignments seen)."""
    out = []
    for ti, rows in enumerate(_xml_tables(xml)):
        cols = {}
        for r in rows[1:]:
            for j, (t, al) in enumerate(r[1:], 1):
                if _numbers([t]):
                    cols.setdefault(j, set()).add(al)
        out += [(ti, j, sorted(a)) for j, a in sorted(cols.items()) if a != {"r"}]
    return out


def alignment_spec(slide):
    """C4 on a spec that declares alignment (wave 4 Q's transcriptions): a numeric column declared other than right."""
    out = []
    for ti, p in enumerate(q for q in _panels(slide) if q.get("kind") == "table"):
        al = p.get("align") or []
        for j in range(1, len(al)):
            if al[j] != "right" and any(_numbers([r.get("cells", [])[j]]) for r in p.get("rows", [])
                                        if len(r.get("cells", [])) > j):
                out.append((ti, j, al[j]))
    return out


def check(slide=None, xml=None, style=None):
    """Every convention check that the inputs allow: {"formats", "source_units", "palette", "alignment"}."""
    out = {}
    if slide is not None or xml is not None:
        out["formats"] = formats(xml_tables(xml) if xml is not None else spec_tables(slide))
    if slide is not None:
        out["source_units"] = source_units(slide)
    if xml is not None:
        out["palette"] = off_palette(xml, style)
        out["alignment"] = alignment(xml)
    return out
