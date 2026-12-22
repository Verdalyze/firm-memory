"""Slide spec v1 (docs/design/slide-spec.md): the model writes content as JSON, never layout. `check` enforces a
receipt for every number and the checkable bans; `make_spec` asks the model, checks, and allows one repair."""
import ast
import json
import operator
import re

from . import llm, render_charts
from .render_charts import KINDS as CHARTS

LAYOUTS = {"football_field", "tables"}
_NUM = re.compile(r"(\$\s?)?\(?(-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)\)?\s?(%|x\b|×)?")
_EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
_TAKEAWAY = re.compile(r"\b(key\s+)?take-?aways?\b|\bsummary box\b|\bkey messages?\b", re.I)
_SKIP_KEYS = {"layout", "kind", "style", "align", "format", "axis", "emphasis", "reference", "spec", "badge"}


def _value(s: str) -> float:
    return float(s.replace(",", "").replace("−", "-"))


def numbers_in(text: str) -> list[float]:
    """Numbers a reader would check: money, percentages, multiples, decimals, thousands, or ≥ 100 (not a year).
    Plain small counts ("16 deals") and years are left out."""
    out = []
    for m in _NUM.finditer(text):
        raw, dollar, unit = m.group(2), m.group(1), m.group(3)
        v = _value(raw)
        year = raw.isdigit() and 1900 <= v <= 2100
        if dollar or unit or "." in raw or "," in raw or (v >= 100 and not year):
            out.append(abs(v))
    return out


def _all_numbers(text: str) -> set[float]:
    return {abs(_value(m.group(2))) for m in _NUM.finditer(text)}


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def evaluate(formula: str) -> float:
    """+ − × ÷, parentheses and numbers only."""
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -ev(n.operand)
        raise ValueError(f"not allowed in a formula: {ast.dump(n)[:40]}")
    try:
        return ev(ast.parse(formula.replace(",", ""), mode="eval"))
    except (SyntaxError, ZeroDivisionError) as e:
        raise ValueError(str(e)) from e


def _strings(node, key=None):
    if key in _SKIP_KEYS:
        return
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for k, v in node.items():
            yield from _strings(v, k)
    elif isinstance(node, list):
        for v in node:
            yield from _strings(v, key)


def _decimals(shown: str) -> int:
    m = re.search(r"\.(\d+)", shown)
    return len(m.group(1)) if m else 0


def _is_constant(v: float) -> bool:  # scale factors and small divisors (midpoints, halves) need no receipt
    return v in (10, 100, 1000, 1e6, 1e9) or (v == int(v) and 1 <= v <= 12)


def check(spec: dict, facts: str) -> list[str]:
    probs = []
    known = _all_numbers(facts)
    receipts = spec.get("receipts") or []
    for r in receipts:
        shown, formula = str(r.get("value", "")), str(r.get("formula", ""))
        try:
            got = evaluate(formula)
        except ValueError:
            probs.append(f"receipt {shown!r}: formula {formula!r} is not arithmetic")
            continue
        for v in (abs(_value(m.group(2))) for m in _NUM.finditer(formula)):
            if v not in known and not _is_constant(v):
                probs.append(f"receipt {shown!r}: input {v:g} of {formula!r} is not in the facts")
        want = numbers_in(shown) or [abs(_value(shown))] if re.search(r"\d", shown) else []
        if not want or abs(round(abs(got), _decimals(shown)) - want[0]) > 1e-9:
            probs.append(f"receipt {shown!r}: {formula!r} gives {got:g}, which does not match")
    receipted = {abs(_value(m.group(2))) for r in receipts for m in _NUM.finditer(str(r.get("value", "")))}
    for text in _strings(spec.get("slides", [])):
        for v in numbers_in(text):
            if v not in known and v not in receipted:
                probs.append(f"number {text!r}: not in the facts and no receipt")
    for i, s in enumerate(spec.get("slides", []), 1):
        lay = s.get("layout")
        layouts = LAYOUTS | ({"bars"} if spec.get("spec") == 2 else set())
        if lay not in layouts:
            probs.append(f"slide {i}: layout {lay!r} is not one of {sorted(layouts)}")
        titles = [s.get("title", "")] + [p.get("title", "") for p in s.get("panels", [])]
        if len(s.get("title", "")) > 90:
            probs.append(f"slide {i}: title longer than 90 characters")
        if any(_TAKEAWAY.search(t or "") for t in titles):
            probs.append(f"slide {i}: takeaway or summary panels are banned")
        if any(_EMOJI.search(t) for t in _strings(s)):
            probs.append(f"slide {i}: emoji are banned")
        if lay == "tables":
            most = 6 if spec.get("spec") == 2 else 3  # v2 (grids, panel rows) allows more, smaller panels
            if len(s.get("panels", [])) > most:
                probs.append(f"slide {i}: more than {most} panels")
            if any(len(p.get("rows", [])) > 18 for p in s.get("panels", [])):
                probs.append(f"slide {i}: a panel has more than 18 rows")
        if lay == "football_field" and sum(len(g.get("rows", [])) for g in s.get("groups", [])) > 14:
            probs.append(f"slide {i}: more than 14 football-field rows")
        if spec.get("spec") == 2:
            probs += [f"slide {i}: {p}" for p in _check_v2(s)]
    return probs


_NA = re.compile(r"(?i)^\s*(n\.?a\.?|n/a|nm|—|–|-)?\s*$")


def _check_v2(s: dict) -> list[str]:
    """Shapes the v2 renderer needs, and no empty templates: a grid or strip of mostly n.a. is not analysis."""
    probs = []
    if s.get("layout") == "football_field" and s.get("strip"):
        st, ax = s["strip"], s.get("axis") or {}
        vals = [float(v) for v in st.get("values", []) if re.fullmatch(r"-?\d+(\.\d+)?", str(v))]
        if not vals or len(vals) != len(st.get("values", [])) or vals != sorted(set(vals)):
            probs.append("strip values must be bare increasing numbers")
        elif not (float(ax.get("min", vals[0])) <= vals[0] and vals[-1] <= float(ax.get("max", vals[-1]))):
            probs.append("strip values must lie on the axis")
        elif ax.get("step") and min((b - a for a, b in zip(vals, vals[1:])), default=1e9) < 0.4 * float(ax["step"]):
            probs.append("strip values closer than 0.4 axis steps overprint each other; drop one")
        if not st.get("rows") or any(not r.get("label") for r in st["rows"]):
            probs.append("strip needs rows, each with a label")
        for r in st.get("rows", []):
            if len(r.get("cells", [])) != len(st.get("values", [])):
                probs.append(f"strip row {r.get('label')!r} needs one cell per value")
        cells = [c for r in st.get("rows", []) for c in r.get("cells", [])]
        if cells and sum(bool(_NA.match(str(c))) for c in cells) * 2 > len(cells):
            probs.append("strip: most cells are n.a.; leave out a strip the facts do not give")
    panels = s.get("panels", []) if s.get("layout") == "tables" else []
    if s.get("layout") == "tables" and not panels:
        probs.append("a tables slide needs at least one panel")
    if len(panels) > 3 and not any("row" in p for p in panels):
        probs.append("more than 3 panels need explicit rows")
    for p in panels:
        kind, name, cols = p.get("kind"), p.get("title") or p.get("kind"), p.get("columns") or []
        if kind in CHARTS:  # bridge, line, columns, ring, timeline: render_charts.check
            probs += render_charts.check(p)
            if len(panels) > 1 and "row" not in p:
                probs.append(f"{kind} {name!r}: a chart beside other panels needs a row")
            continue
        if kind not in ("table", "labelled", "grid", "bullets"):
            probs.append(f"panel {name!r}: kind {kind!r} is not table, labelled, grid, bullets or a chart "
                         f"({', '.join(CHARTS)})")
            continue
        if not isinstance(p.get("row", 1), int) or p.get("row", 1) < 1:
            probs.append(f"panel {name!r}: row must be a positive integer")
        rows = p.get("rows") or []
        if kind in ("table", "grid") and not cols:
            probs.append(f"panel {name!r}: needs columns")
        if kind == "grid" and any(not r.get("label") for r in rows):
            probs.append(f"grid {name!r}: every row needs a label")
        if kind == "labelled" and any(len(r.get("cells", [])) != 2 for r in rows):
            probs.append(f"panel {name!r}: labelled rows have two cells")
        if kind in ("table", "grid") and cols:
            width = len(cols) + (1 if kind == "grid" else 0)
            for r in rows:
                if len(r.get("cells", [])) + (1 if kind == "grid" else 0) != width:
                    probs.append(f"panel {name!r}: row {(r.get('label') or (r.get('cells') or [''])[0])!r} "
                                 f"has {len(r.get('cells', []))} cells for {len(cols)} columns")
                    break
            for sp in p.get("spanners") or []:
                ok = all(type(sp.get(k)) is int for k in ("from", "to")) and sp.get("label")
                if not ok or not (0 <= sp["from"] <= sp["to"] < len(cols)):
                    probs.append(f"panel {name!r}: spanner {sp.get('label')!r} is outside its columns")
        if kind == "grid":
            cells = [c for r in rows for c in r.get("cells", [])]
            if not rows or not cols:
                probs.append(f"grid {name!r}: needs columns and rows")
            elif sum(bool(_NA.match(str(c))) for c in cells) * 2 > len(cells):
                probs.append(f"grid {name!r}: most cells are n.a.; leave out a grid the facts do not give")
            base = p.get("base")
            if base is not None and not (isinstance(base, list) and len(base) == 2 and all(type(b) is int for b in base)
                                         and 0 <= base[0] < len(rows) and 0 <= base[1] < len(cols)):
                probs.append(f"grid {name!r}: base {base} is outside the grid")
        if kind == "bullets" and any(len(r.get("cells", [])) != 1 for r in rows):
            probs.append(f"bullets {name!r}: one text cell per bullet")
    return probs


SCHEMA = """Reply with ONLY one JSON object, slide spec v1. You write content; the firm's renderer draws every shape.
{"spec": 1, "deck": {"company": str, "firm": str, "date": str},
 "slides": [ one slide, either
   {"layout": "football_field", "title", "subtitle", "axis": {"min","max","step"},
    "lines": [{"label","value","emphasis"?}],
    "groups": [{"name","reference"?: bool,"rows": [{"label","basis","low","high",
                "markers"?: [{"label","value"}], "alt"?: {"label","low","high"}}]}],
    "footnotes": [str], "source": str}
   or {"layout": "tables", "title", "subtitle",
    "panels": [{"title","kind": "table"|"labelled","columns"?: [str],"align"?: ["left"|"right"],
                "rows": [{"cells": [str], "style"?: "subtotal"|"highlight"}]}],   (1 to 3 panels, ≤ 18 rows each)
    "footnotes": [str], "source": str} ],
 "receipts": [{"value": "as shown", "formula": "arithmetic on numbers from the facts", "note": str}]}
Rules, checked by code: every number you show must appear in the facts, or have a receipt whose formula uses only
numbers from the facts (plus 10/100/1000/1e6/1e9 and small divisors) and reproduces it to the shown precision.
Use "n.a." when the facts do not give a value. Titles ≤ 90 characters; no takeaway or summary boxes; no emoji;
≤ 14 football-field rows. Values in low/high/markers/lines are bare numbers as strings, e.g. "8.64"."""


ROLES = {  # what a labelled price is; checked against the words the facts put next to the same number
    "offer": r"offer|consideration|merger price|per share price|transaction price|proposal|purchase price|deal price",
    "unaffected": r"unaffected|undisturbed|pre-?leak",
    "current": r"\bcurrent\b|closing (share )?price|\bclose\b",
    "52-week high": r"52-?week high",
    "52-week low": r"52-?week low",
    "vwap": r"vwap|volume[- ]weighted",
    "bid": r"\bbid\b|indication of interest",
    "ask": r"\bask(ing)?\b",
    "target": r"price target|analyst",
}


def _labelled_prices(spec):
    for sl in spec.get("slides", []):
        for ln in sl.get("lines", []) or []:
            yield ln.get("label", ""), str(ln.get("value", ""))
        for g in sl.get("groups", []) or []:
            for r in g.get("rows", []):
                for m in r.get("markers", []) or []:
                    yield m.get("label", ""), str(m.get("value", ""))
        for p in sl.get("panels", []) or []:
            if p.get("kind") == "labelled":
                for r in p.get("rows", []):
                    if len(r.get("cells", [])) == 2:
                        yield r["cells"][0], r["cells"][1]


def _sentence(text, a, b):  # the clause around a match, at most 250 characters back
    start = max(text.rfind(". ", max(0, a - 250), a), text.rfind("\n", max(0, a - 250), a), a - 250, 0)
    ends = [e for e in (text.find(". ", b), text.find("\n", b)) if e != -1]
    return text[start: min(ends + [b + 150])]


def role_warnings(spec: dict, facts: str) -> list[str]:
    """Warnings, not failures: a labelled price (offer, unaffected, current, 52-week high/low, VWAP, bid, ask, target)
    whose number the facts give only next to the words of a different role. Unknown roles pass."""
    out = []
    for label, value in _labelled_prices(spec):
        mine = {r for r, pat in ROLES.items() if re.search(pat, label, re.I)}
        if not mine:
            continue
        if len(mine) > 1:  # "Unaffected close": the specific role is the claim, "close" is just the price type
            mine -= {"current"}
        for v in numbers_in(value)[:2]:
            shown = f"{v:,.2f}".rstrip("0").rstrip(".")
            pat = re.compile(r"(?<![\d.,])\$?" + re.escape(shown).replace(",", ",?") + r"(\.0+)?(?![\d,]|\.\d)")
            ctx = [_sentence(facts, m.start(), m.end()) for m in pat.finditer(facts)]
            found = {r for c in ctx for r, p in ROLES.items() if re.search(p, c, re.I)}
            if ctx and found and not mine & found:
                out.append(f"role: {label!r} shows {value!r}, but the facts give {v:g} as {', '.join(sorted(found))}")
    return out


SCHEMA_V2 = """Reply with ONLY one JSON object, slide spec v2. You write content; the firm's renderer draws every shape.
{"spec": 2, "deck": {"company": str, "firm": str, "date": str},
 "slides": [ one slide, either
   {"layout": "football_field", "title", "subtitle", "axis": {"min","max","step"},
    "lines": [{"label","value","emphasis"?}],
    "groups": [{"name","reference"?: bool,"rows": [{"label","basis","low","high",
                "markers"?: [{"label","value"}], "alt"?: {"label","low","high"}}]}],
    "strip"?: {"header": "Share price", "values": [bare numbers on the axis, increasing],
               "rows": [{"label", "cells": [one per value], "style"?: "highlight"}]},   (implied metrics per price)
    "footnotes": [str], "source": str}
   or {"layout": "tables", "title", "subtitle",
    "panels": [ 1 to 6 panels; panels with the same "row" (1, 2, ...) sit side by side, rows stack top to bottom
      {"kind": "table", "title", "row"?, "columns": [str], "align"?: ["left"|"right"],
       "spanners"?: [{"label","from","to"}],   (a label over columns from..to, 0-based, e.g. years or "Premium paid")
       "rows": [{"cells": [one per column], "style"?: "subtotal"|"highlight"}]}      (≤ 18 rows)
      | {"kind": "labelled", "title", "row"?, "rows": [{"cells": [label, value]}]}
      | {"kind": "grid", "title", "row"?, "row_header": "WACC", "col_header": "Perpetuity growth rate",
         "columns": [column values], "rows": [{"label": row value, "cells": [one per column]}], "base"?: [r, c]}
      | {"kind": "bullets", "title", "row"?, "rows": [{"cells": [one sentence]}]} ],
    "footnotes": [str], "source": str} ],
 "receipts": [{"value": "as shown", "formula": "arithmetic on numbers from the facts", "note": str}]}
Rules, checked by code: every number you show must appear in the facts (the management projections included), or
have a receipt whose formula uses only numbers from the facts (plus 10/100/1000/1e6/1e9 and small divisors) and
reproduces it to the shown precision. Copy disclosed figures; do not chain receipts. Use "n.a." for a single missing
value, but never draw a grid or strip that is mostly "n.a.": leave it out. Never interpolate grid cells or invent
increments. Titles ≤ 90 characters; no takeaway or summary boxes; no emoji; ≤ 14 football-field rows; every table
row has one cell per column. Values in low/high/markers/lines/strip values are bare numbers as strings, e.g. "8.64"."""

# HOR-r2 clean copy (opt-in): what a bank prints instead of machine copy. The checks are generate.copy_check.
COPY_NA = ('Where the facts do not give a value, never print "n.a." or say it is missing: leave out that cell\'s row or '
           'column, the field, or the grid or strip.')
COPY_RULES = """Copy rules (checked by code): write as the bank's own book. The preparer is {firm}; never write "the Advisor",
"Party A" or another placeholder. No text may say a value is "not stated", "not disclosed", "not provided" or not in
the source or facts. Footnotes are terse bank notes ("Source: ...", "Note: ..." on definitions, basis and dates), with
no disclaimers or padding about professional judgment, uncertainty or audits. No box with a single row."""
_V2_NA = '''Use "n.a." for a single missing
value, but never draw a grid or strip that is mostly "n.a.": leave it out.'''


def schema_v2(copy: bool = False, firm: str = "Kestrel Lane Advisory") -> str:
    if not copy:
        return SCHEMA_V2
    return SCHEMA_V2.replace(_V2_NA, COPY_NA) + "\n" + COPY_RULES.format(firm=firm)


# What a bank page of each type carries (docs/research/2026-12-22-page-anatomy.md); bankers fill the page with working.
ANATOMY = {
    "dcf": "DCF page: (1) a projections build table across the forecast years, years under a spanner such as "
           "\"Fiscal year ending December 31,\": revenue, growth, EBITDA, margin, D&A, EBIT, taxes, capex, change in NWC, "
           "unlevered free cash flow, each from the management projections; (2) beside or below it, row 2: one grid "
           "per disclosed sensitivity (WACC x perpetuity growth or exit multiple: implied value per share, enterprise "
           "value, implied multiple or growth) when the facts give its cells, else a labelled panel of the WACC, "
           "terminal assumptions and the resulting range; (3) a short EV-to-equity bridge (EV, net debt, equity value, "
           "shares, value per share) if the facts give it. Dense, full page; no methodology prose.",
    "football": "Football field: methodology groups first, \"For reference only\" group (reference: true) last; each "
                "row's basis states the multiple or rate range; the offer and the current price as lines, and the "
                "unaffected price only where the facts name one: label each price with the role and date the facts give "
                "it (a recent closing price is \"current\", not \"unaffected\"; an opening bid is a bid); markers or "
                "alt ranges where the facts give a second case (street vs management, with/without synergies). Add a "
                "strip of implied metrics at 4-8 share prices on the axis (premium to the current and the unaffected price, equity value, "
                "enterprise value, implied multiples) when the facts give the share count, net debt or metric needed; "
                "each strip cell is then a receipt.",
    "precedent": "Precedent transactions: a deal table (date, target, acquirer, value, multiples or premiums), related "
                 "columns grouped under spanners, mean/median as subtotal rows; a bullets panel with the selection "
                 "criteria and the range applied; a small table of the applied range and the implied value per share.",
    "comps": "Trading comps: one wide peer table with as many disclosed metric columns as the facts give (value, "
             "multiples for two years, growth, margin), periods grouped under spanners, mean/median subtotal rows, "
             "the target as a highlight row; then the selected range and implied value per share.",
    "premium": "Premiums paid: premiums by lookback (1-day, unaffected, 30-day) under spanners, quartile/median subtotal "
               "rows, selection bullets, and a table mapping the reference price and applied premium range to implied "
               "prices.",
    "summary": "Valuation summary: methodology, key assumption, implied low and high per share; reference analyses "
               "separate; offer price highlighted with its date.",
}


def anatomy(slide_type: str) -> str:
    t = slide_type.lower()
    if t == "forecast revisions":
        return (
            'Compare estimates for the same fiscal year across observation dates. State the basis and any later '
            'start dates. Preserve each metric, units and published changes. If useful, calculate the largest '
            'dollar revision and show how implied margins changed. Label calculations based on rounded inputs. '
            'When the first and last estimates differ and each endpoint can carry a distinct label, use a paired '
            'slope chart for each applicable dollar metric, side by side. Show changes, margins and tied growth '
            'estimates in one table below. Keep the title to a short topic without tags or vertical bars. '
            'A tables slide also accepts {"kind":"line", "title":str, "row":1, "direct": true, '
            '"x":["First","Latest"], "format":"$0", "series":[{"name":"forecast year", "values":["120","115"]}]}. '
            'Replace the illustrative values. Use this only for two observations per named series. Do not interpolate '
            'the path. Use a table for ties, missing observations or values indistinguishable at published precision. '
            'Group related columns under spanners. Leave subtitle empty if the profile lacks a subtitle slot.'
        )
    key = ("dcf" if "dcf" in t or "discounted" in t or "dividend" in t else "football" if "football" in t
           else "precedent" if "precedent" in t else "comps" if "comp" in t or "trading" in t
           else "premium" if "premium" in t else "summary")
    return ANATOMY[key]


def v2_facts(task: dict, proxy_text: str | None) -> str:
    """The task facts plus the proxy's management projections section (spec v2 only)."""
    from .proxy import projections
    block = projections(proxy_text) if proxy_text else ""
    return task["facts"] + (f"\n\nManagement projections, from the proxy statement section of that name (tables "
                            f"rebuilt as label | values; units and periods as stated there):\n{block}" if block else "")


def spec_prompt(task: dict, pack: str | None, firm: str = "Kestrel Lane Advisory") -> str:
    parts = [f"Write the content of one board-book slide for {task['audience']} members about {task['company']}.",
             f"Slide type: {task['slide_type']}. Prepared by {firm} (fictional)."]
    if pack:
        parts.append(f"House standard (binding for content, wording, footnotes and sourcing):\n{pack}")
    parts += [f"Facts to use (use only these):\n{task['facts']}", SCHEMA]
    return "\n\n".join(parts)


def spec_prompt_v2(task: dict, pack: str | None, firm: str = "Kestrel Lane Advisory", copy: bool = False) -> str:
    """Opt-in v2 prompt: v2 schema plus the page anatomy for the slide type. `task['facts']` should already carry
    the projections (v2_facts). copy (opt-in, HOR-r2): the clean-copy rules in place of the n.a. rule."""
    parts = [f"Write the content of one board-book slide for {task['audience']} members about {task['company']}.",
             f"Slide type: {task['slide_type']}. Prepared by {firm} (fictional).",
             "What a bank's page of this type carries (reproduce this structure wherever the facts support it; a "
             f"half-empty page is a failure):\n{anatomy(task['slide_type'])}"]
    if pack:
        parts.append(f"House standard (binding for content, wording, footnotes and sourcing):\n{pack}")
    parts += [f"Facts to use (use only these):\n{task['facts']}", schema_v2(copy, firm)]
    return "\n\n".join(parts)


def make_spec(task: dict, pack: str | None, ask, firm: str = "Kestrel Lane Advisory", version: int = 1,
              proxy_text: str | None = None, probe=None, tries: int = 2, history: list | None = None,
              copy: bool = False) -> tuple[dict, list[str]]:
    """Ask, check, and allow one repair round. Returns the spec and its remaining problems (empty = valid).
    version=2 (opt-in) adds the proxy's management projections to the facts and asks for spec v2.
    probe (opt-in): a function spec -> list of problems, e.g. a trial render, so the repair round also sees layouts
    the renderer cannot draw. tries (opt-in): attempts including the first (default one repair); history (opt-in):
    gets each attempt's problems appended, [] for the one that passed. copy (opt-in, v2 only, HOR-r2): the
    clean-copy prompt rules, and generate.copy_check's tells (a lone n.a. table cell aside) count as problems."""
    if version == 2:
        task = dict(task, facts=v2_facts(task, proxy_text))
    build = spec_prompt_v2 if version == 2 else spec_prompt
    if copy:
        from functools import partial
        from .generate import copy_check
        build = partial(spec_prompt_v2, copy=True)
    prompt = build(task, pack, firm)
    spec, probs = {}, ["no reply"]
    for attempt in range(tries):
        try:
            spec = llm.extract_json(ask(prompt))
            probs = check(spec, task["facts"])
            if version == 2 and spec.get("spec") != 2:
                probs.append('the reply must be slide spec v2 ("spec": 2)')
            if copy:
                probs += [f"copy {t['tell']} ({t['where']}): {t['text']}" for t in copy_check(spec)
                          if t["tell"] != "na-cell"]
            if probe and not probs:
                probs = probe(spec)
        except (ValueError, TypeError, AttributeError) as e:
            spec, probs = {}, [f"not a valid spec: {e}"]
        if history is not None:
            history.append(list(probs))
        if not probs:
            break
        prompt = (build(task, pack, firm) + "\n\nYour previous spec failed these checks; fix every one and "
                  "reply with the full corrected JSON:\n- " + "\n- ".join(probs[:30]) + "\n\nPrevious spec:\n" + json.dumps(spec)[:20000])
    return spec, probs
