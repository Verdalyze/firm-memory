"""Opt-in table grammar per book (research HOR-r3, docs/research/protocols/HOR-r3-table-grammar.md).

A grammar records how one book (one deck: an exhibit folder of the corpus) draws its tables, read by eye (colours
sampled from pixels) from that book's OTHER table pages, never from the page being replicated. Mirrors chart_style:
  grammar_for(page)  the grammar of the book a corpus page belongs to, or None;
  profile(prof, g)   STYLE['table'] keys render_pptx already reads (header fill / colour / weight / rule, row rules,
                     summary fill and weight);
  post(pptx, g)      edits on the written slide's tables (frames named "Table: ..."): one header-rule segment per
                     column, the rule above summary rows removed or the summary block boxed, numbers centred.
Fields absent from a grammar keep the renderer's drawing. With g None both functions return their input unchanged,
so default output stays byte-identical. No cell's text is ever changed."""
import copy
import re
import zipfile
from pathlib import Path

# The 20 wave 4 Q pages (stems): no grammar may be read from them.
TEST_PAGES = ("tm2611660d2_ex99-cxiiiimg005", "tm2611660d2_ex99-cxiiiimg006", "tm2611660d2_ex99-cxiiiimg008",
              "ny20055352x2_ex16-ciislide9", "ny20055352x2_ex16-ciislide19", "ny20055352x2_ex16-ciislide21",
              "g75151ex16cxxvp11g1", "g75151ex16cxxvp14g1", "g75151ex16cxxvp20g1",
              "tm2611054d2_ex99-c3img005", "tm2611054d2_ex99-c3img006", "tm2611054d2_ex99-c3img007",
              "g847314g00g08", "g847314g00g09", "g81410exc6p27g1", "ny20057455x1_exc8img06", "ny20057455x1_exc4img34",
              "ex99c1_020", "ny20083135x2_exc7img35", "ny20083135x2_exc12img07")

# Fields (protocol G1-G7): header_fill (None = no band), header_text {color, bold}, header_rule {form: none |
# continuous | segments, color, pt}, body ("none" | {"rule": [color, pt]} | {"band": color}), summary {fill: color |
# None | "key" (the profile's own tint, where the training pages tie on colour), rule_above, box (outline colour),
# bold}, numbers ("right" | "center"). Each value cites the training page(s) it was read from.
GRAMMARS = {
    "tm2611660d2_ex99-cxiii": {   # Goldman Sachs book (GS-DCF)
        "trained_on": ["tm2611660d2_ex99-cxiiiimg0" + p for p in ("02", "07", "12", "14")],
        "header_fill": None,                                   # img007, img012, img014: no band
        "header_text": {"color": "203058", "bold": True},      # img014 navy bold (sampled 203058), img012 navy bold
        "header_rule": {"form": "continuous", "color": "000000", "pt": 0.75},  # img014, img012, img007: one dark hairline
        "body": {"rule": ["A0A0A0", 0.5]},                     # img014, img007: grey hairlines (img014 sampled 9E9E9E-A3A3A3)
        "summary": {"fill": "key", "rule_above": True, "bold": True},  # img014 yellow F8F898, img002 lavender: tie on colour
        "numbers": "center",                                   # img014, img002 centred; img007 right
    },
    "ny20055352x2_ex16-cii": {    # Morgan Stanley book (MS-DCF, MS-PREC); slides 17, 22, 3 hold no plain table
        "trained_on": ["ny20055352x2_ex16-ciislide" + p for p in ("10", "17", "22", "3")],
        "header_fill": None,                                   # slide 10
        "header_text": {"color": "3A8DB8", "bold": False},     # slide 10: teal-blue regular (the profile's own colour)
        "header_rule": {"form": "continuous", "color": "000000", "pt": 0.75},  # slide 10 (sampled 000000)
        "body": {"rule": ["404040", 0.5]},                     # slide 10: dark hairline on every row
        "numbers": "right",                                    # slide 10
    },                                                         # summary: no total / average row on any training page
    "tm2611054d2_ex99-c3": {      # J.P. Morgan book (JPM-COMPS, JPM-DCF)
        "trained_on": ["tm2611054d2_ex99-c3img0" + p for p in ("02", "08", "10", "11")],
        "header_fill": None,                                   # img002, img008, img010 (img011 teal band: minority)
        "header_text": {"color": "000000", "bold": True},      # img002, img008, img010
        "header_rule": {"form": "continuous", "color": "000000", "pt": 0.75},  # img002, img008, img010: black hairline
        "body": {"rule": ["B0B0B0", 0.5]},                     # img008, img010, img011 grey hairlines (A9A9A9-C0C0C0)
        "summary": {"fill": "D3EADB", "rule_above": False, "bold": True},  # img002, img008: green D0E8D8, bold, no rule
        "numbers": "right",                                    # img002, img008, img010 (img011 centred)
    },
    "d847314dex99c3": {           # Centerview book 1 (CV-COMPS, CV-DCF)
        "trained_on": ["g847314g00g05", "g847314g00g06", "g847314g00g07", "g847314g00g10"],
        "header_fill": None,                                   # g05, g06, g07, g10
        "header_text": {"color": "000000", "bold": True},      # g05, g06, g07, g10: black bold
        "header_rule": {"form": "segments", "color": "4471FE", "pt": 1.5},  # g07 (sampled 4471FE, 2 px at 820), g10, g05, g06
        "body": "none",                                        # g05, g10 (g07 banded F2F2F2: minority)
        "summary": {"fill": "key", "rule_above": True, "bold": True},  # g07 D5E0FF, g10 F0F0F0 boxed: tie on colour; g05 rule
        "numbers": "right",                                    # g05, g07, g10
    },
    "d81410dex99c6": {            # Centerview book 2 (CV-PREC)
        "trained_on": ["g81410exc6p10g1", "g81410exc6p15g1", "g81410exc6p23g1", "g81410exc6p5g1"],
        "header_fill": None,                                   # p10, p15, p23
        "header_text": {"color": "000000", "bold": True},      # p10, p15, p23
        "header_rule": {"form": "segments", "color": "5470C0", "pt": 1.5},  # p15 (5B75C2/526DBE), p23 (5068B8); p10 black
        "body": {"rule": ["C0C0C0", 0.5]},                     # p15, p23 grey hairlines
        "summary": {"fill": "D6E1FF", "box": "3055C7", "bold": True},  # p15, p23: Median D6E1FF in a 3055C7 box, bold
        "numbers": "center",                                   # p15, p23 centred
    },
    "ny20057455x1_exc10": {       # Evercore book exc10 (EV-PREM): 2 table pages, so accession-wide training pages
        "trained_on": ["ny20057455x1_exc8img04", "ny20057455x1_exc4img18", "ny20057455x1_exc6img03",
                       "ny20057455x1_exc10img19"],
        "header_fill": None,                                   # all four
        # header_text: black (img18, img03) vs blue (img04, img19): tie, kept
        "header_rule": {"form": "segments", "color": "000000", "pt": 1.5},  # img18 (646464), img03, img19 segments; colour tie kept
        "body": "none",                                        # img18, img03
        "summary": {"fill": "E8E8E8", "rule_above": True, "bold": True},  # img18 E8E8E8 boxed, img03 rule above; UFCF grey
        "numbers": "right",                                    # img18, img03 (img19 centred)
    },
    "ny20057455x1_exc4": {        # Evercore book exc4 (EV-DCF)
        "trained_on": ["ny20057455x1_exc4img" + p for p in ("06", "17", "24", "33")],
        "header_fill": None,                                   # img17, img24, img33
        "header_text": {"color": "000000", "bold": True},      # img17, img24, img33
        "header_rule": {"form": "segments", "color": "000000", "pt": 1.5},  # img17, img24, img33: black, one per column
        "body": "none",                                        # img17, img24, img33
        "summary": {"fill": None, "rule_above": True, "bold": True},  # img24: Total Revenue, EBITDA bold under a rule
        "numbers": "right",                                    # img17, img24, img33
    },
    "ea026176901ex99-c1_bright": {  # Kroll book (KR-COMPS)
        "trained_on": ["ex99c1_009", "ex99c1_013", "ex99c1_021", "ex99c1_027"],
        "header_fill": None,                                   # 009, 013, 027 (021 grey band: minority)
        "header_text": {"color": "586068", "bold": False},     # 009 (sampled 586068-708898), 013, 021, 027: dark grey regular
        "header_rule": {"form": "continuous", "color": "5D6B74", "pt": 0.75},  # 009 (5D6B74), 013, 027 hairline
        "body": "none",                                        # all four
        "summary": {"fill": None, "rule_above": True},         # 009, 021, 027 rule above; bold 2 vs 2: kept
        "numbers": "right",                                    # all four
    },
    "ny20083135x2_exc7": {        # Moelis book exc7 (MO-PREM)
        "trained_on": ["ny20083135x2_exc7img" + p for p in ("05", "25", "45", "65")],
        "header_fill": None,                                   # img05, img45, img65: column headers unfilled (navy spanners)
        "header_text": {"color": "000000", "bold": True},      # img05, img45, img65
        "header_rule": {"form": "none"},                       # img05, img65 (img45 segments)
        "body": "none",                                        # img05, img45, img65
        "summary": {"fill": None, "rule_above": True, "bold": True},  # img45 operating / equity value rows
        "numbers": "right",                                    # img05, img45, img65
    },
    "ny20083135x2_exc12": {       # Moelis book exc12 (MO-DCF)
        "trained_on": ["ny20083135x2_exc12img0" + p for p in ("4", "5", "6", "8")],
        "header_fill": "182040",                               # img04, img05, img08 navy (sampled 182040); img06 blue-grey
        "header_text": {"color": "FFFFFF", "bold": True},      # img04, img05, img06, img08
        "header_rule": {"form": "none"},                       # img04, img05, img08
        "body": "none",                                        # img04, img05, img08
        "summary": {"fill": "F0F0F0", "rule_above": False, "bold": True},  # img04 F0F0F0, img05, img08 grey bands, bold
        "numbers": "right",                                    # all four
    },
}
for _b, _g in GRAMMARS.items():
    _g["book"] = _b


def grammar_for(page_path):
    """The grammar of the book a corpus page belongs to (None if none was recorded)."""
    return next((GRAMMARS[part] for part in Path(page_path).parts if part in GRAMMARS), None)


def profile(prof, g):
    """`prof` with the table keys grammar `g` sets (a copy), or `prof` itself when g is None."""
    if not g:
        return prof
    out = copy.deepcopy(prof)
    t = out.setdefault("table", {})
    if "header_fill" in g:
        t["header_fill"] = g["header_fill"]
    if g.get("header_text"):
        t["header_color"], t["header_bold"] = g["header_text"]["color"], g["header_text"]["bold"]
    hr = g.get("header_rule")
    if hr and hr.get("color"):  # segments / none: post clears the header border; the renderer also rules subtotals in it
        t["header_rule"] = [hr["color"], hr["pt"]]
    body = g.get("body")
    if body == "none":
        t["row_rule"] = None
    elif body:
        if "rule" in body:
            t["row_rule"] = list(body["rule"])
        if "band" in body:
            t["band_fill"] = body["band"]
    sm = g.get("summary") or {}
    if "fill" in sm:
        fill = (out.get("palette") or {}).get("tint") if sm["fill"] == "key" else sm["fill"]
        t["subtotal_fill"] = t["key_fill"] = fill
    if "bold" in sm:
        t["subtotal_bold"] = sm["bold"]
    return out


# --- post-pass on the written slide ------------------------------------------------------------------------------
_FRAME = re.compile(r'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="\d+" name="(Table: [^"]*)"/>.*?</p:graphicFrame>', re.S)
_TR = re.compile(r"<a:tr h=\"(\d+)\">(.*?)</a:tr>", re.S)
_TC = re.compile(r"<a:tc(?: [^>]*)?>.*?</a:tc>", re.S)
_INSET = 27432  # 0.03 in: a segment stops short of its column's edges, leaving the white gap banks draw
_NONE = lambda tag: f'<a:{tag} w="0"><a:noFill/></a:{tag}>'


def _ln(tag, color, pt):
    return f'<a:{tag} w="{round(pt * 12700)}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:prstDash val="solid"/></a:{tag}>'


def _set(tc, tag, xml):
    return re.sub(rf"<a:{tag} w=\"\d+\">.*?</a:{tag}>", xml, tc, count=1, flags=re.S)


def _summary(tcs):
    """A body row every run of which is bold, and not a section row (spanning cell)."""
    if any("gridSpan" in c or "hMerge" in c for c in tcs):
        return False
    runs = re.findall(r"<a:rPr [^>]*>", "".join(tcs))
    return bool(runs) and all('b="1"' in r for r in runs)


def _table(frame, g):
    """(new frame xml, extra line shapes xml) for one table frame."""
    name = re.search(r'name="(Table: [^"]*)"', frame).group(1)
    ox, oy = (int(v) for v in re.search(r'<p:xfrm><a:off x="(\d+)" y="(\d+)"/>', frame).groups())
    cols = [int(w) for w in re.findall(r'<a:gridCol w="(\d+)"/>', frame)]
    rows = [(int(h), _TC.findall(body)) for h, body in _TR.findall(frame)]
    hr, sm = g.get("header_rule") or {}, g.get("summary") or {}
    extra = ""
    if hr.get("form") in ("segments", "none"):
        rows[0] = (rows[0][0], [_set(c, "lnB", _NONE("lnB")) for c in rows[0][1]])
    if hr.get("form") == "segments" and f'name="Header rule: {name}' not in frame:
        x, y = ox, oy + rows[0][0]
        for j, (c, w) in enumerate(zip(rows[0][1], cols)):
            if "".join(re.findall(r"<a:t>([^<]*)</a:t>", c)).strip():
                extra += (f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="0" name="Header rule: {name} {j}"/><p:cNvCxnSpPr/><p:nvPr/>'
                          f'</p:nvCxnSpPr><p:spPr><a:xfrm><a:off x="{x + _INSET}" y="{y}"/><a:ext cx="{w - 2 * _INSET}" cy="0"/>'
                          f'</a:xfrm><a:prstGeom prst="line"><a:avLst/></a:prstGeom><a:ln w="{round(hr["pt"] * 12700)}">'
                          f'<a:solidFill><a:srgbClr val="{hr["color"]}"/></a:solidFill></a:ln></p:spPr></p:cxnSp>')
            x += w
    if g.get("numbers") == "center":  # numeric cells only: the renderer right-aligns numbers, labels are left
        rows = [(h, [c if j == 0 else c.replace('<a:pPr algn="r"', '<a:pPr algn="ctr"') for j, c in enumerate(tcs)])
                for h, tcs in rows]
    flags = [i > 0 and _summary(tcs) for i, (_, tcs) in enumerate(rows)]
    for i, (h, tcs) in enumerate(rows):
        if not flags[i]:
            continue
        if sm.get("rule_above") is False or sm.get("box"):
            tcs = [_set(c, "lnT", _NONE("lnT")) for c in tcs]
        if sm.get("box"):
            first, last = not flags[i - 1], i + 1 == len(rows) or not flags[i + 1]
            box = lambda tag: _ln(tag, sm["box"], 1.5)
            tcs = [_set(c, "lnT", box("lnT")) if first else c for c in tcs]
            tcs = [_set(c, "lnB", box("lnB")) if last else c for c in tcs]
            tcs[0], tcs[-1] = _set(tcs[0], "lnL", box("lnL")), _set(tcs[-1], "lnR", box("lnR"))
        rows[i] = (h, tcs)
    if sm.get("box"):  # the row above a box must not draw its own rule over the box's top edge
        for i in range(1, len(rows)):
            if flags[i] and not flags[i - 1]:
                rows[i - 1] = (rows[i - 1][0], [_set(c, "lnB", _NONE("lnB")) for c in rows[i - 1][1]])
    head, tail = frame[:frame.index("<a:tr ")], frame[frame.rindex("</a:tr>") + len("</a:tr>"):]
    return head + "".join(f'<a:tr h="{h}">{"".join(tcs)}</a:tr>' for h, tcs in rows) + tail, extra


def post(pptx, g):
    """Edits every table of slide 1 of `pptx` in place for grammar `g`. No-op when g is None."""
    if not g:
        return
    pptx = Path(pptx)
    with zipfile.ZipFile(pptx) as z:
        files = {n: z.read(n) for n in z.namelist()}
    xml = files["ppt/slides/slide1.xml"].decode()
    out, extra, pos = [], "", 0
    for m in _FRAME.finditer(xml):
        new, more = _table(m.group(0), g)
        out += [xml[pos:m.start()], new]
        extra += more
        pos = m.end()
    xml = "".join(out) + xml[pos:]
    if extra:
        nid = max(int(v) for v in re.findall(r'<p:cNvPr id="(\d+)"', xml)) + 1
        parts = extra.split('id="0"')
        extra = parts[0] + "".join(f'id="{nid + k}"' + p for k, p in enumerate(parts[1:]))
        xml = xml.replace("</p:spTree>", extra + "</p:spTree>", 1)
    files["ppt/slides/slide1.xml"] = xml.encode()
    with zipfile.ZipFile(pptx, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in files.items():
            z.writestr(n, b)
