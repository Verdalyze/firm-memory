"""Slide spec v1 (docs/design/slide-spec.md): the model writes content as JSON, never layout. `check` enforces a
receipt for every number and the checkable bans; `make_spec` asks the model, checks, and allows one repair."""
import ast
import json
import operator
import re

from . import llm

LAYOUTS = {"football_field", "tables"}
_NUM = re.compile(r"(\$\s?)?\(?(-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)\)?\s?(%|x\b|×)?")
_EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
_TAKEAWAY = re.compile(r"\b(key\s+)?take-?aways?\b|\bsummary box\b|\bkey messages?\b", re.I)
_SKIP_KEYS = {"layout", "kind", "style", "align", "format", "axis", "emphasis", "reference", "spec"}


def _value(s: str) -> float:
    return float(s.replace(",", ""))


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
        if lay not in LAYOUTS:
            probs.append(f"slide {i}: layout {lay!r} is not one of {sorted(LAYOUTS)}")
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
        for r in st.get("rows", []):
            if len(r.get("cells", [])) != len(st.get("values", [])):
                probs.append(f"strip row {r.get('label')!r} needs one cell per value")
    for p in s.get("panels", []) if s.get("layout") == "tables" else []:
        kind, name, cols = p.get("kind"), p.get("title") or p.get("kind"), p.get("columns") or []
        if kind not in ("table", "labelled", "grid", "bullets"):
            probs.append(f"panel {name!r}: kind {kind!r} is not table, labelled, grid or bullets")
            continue
        if not isinstance(p.get("row", 1), int) or p.get("row", 1) < 1:
            probs.append(f"panel {name!r}: row must be a positive integer")
        rows = p.get("rows") or []
        if kind in ("table", "grid") and cols:
            width = len(cols) + (1 if kind == "grid" else 0)
            for r in rows:
                if len(r.get("cells", [])) + (1 if kind == "grid" else 0) != width:
                    probs.append(f"panel {name!r}: row {(r.get('label') or (r.get('cells') or [''])[0])!r} "
                                 f"has {len(r.get('cells', []))} cells for {len(cols)} columns")
                    break
            for sp in p.get("spanners") or []:
                if not (0 <= sp.get("from", -1) <= sp.get("to", -1) < len(cols)):
                    probs.append(f"panel {name!r}: spanner {sp.get('label')!r} is outside its columns")
        if kind == "grid":
            cells = [c for r in rows for c in r.get("cells", [])]
            if not rows or not cols:
                probs.append(f"grid {name!r}: needs columns and rows")
            elif sum(bool(_NA.match(str(c))) for c in cells) * 2 > len(cells):
                probs.append(f"grid {name!r}: most cells are n.a.; leave out a grid the facts do not give")
            base = p.get("base")
            if base is not None and not (len(base) == 2 and 0 <= base[0] < len(rows) and 0 <= base[1] < len(cols)):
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
                "row's basis states the multiple or rate range; offer and unaffected/current price as lines; markers or "
                "alt ranges where the facts give a second case (street vs management, with/without synergies). Add a "
                "strip of implied metrics at 4-8 share prices on the axis (premium to unaffected, equity value, "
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


def spec_prompt_v2(task: dict, pack: str | None, firm: str = "Kestrel Lane Advisory") -> str:
    """Opt-in v2 prompt: v2 schema plus the page anatomy for the slide type. `task['facts']` should already carry
    the projections (v2_facts)."""
    parts = [f"Write the content of one board-book slide for {task['audience']} members about {task['company']}.",
             f"Slide type: {task['slide_type']}. Prepared by {firm} (fictional).",
             "What a bank's page of this type carries (reproduce this structure wherever the facts support it; a "
             f"half-empty page is a failure):\n{anatomy(task['slide_type'])}"]
    if pack:
        parts.append(f"House standard (binding for content, wording, footnotes and sourcing):\n{pack}")
    parts += [f"Facts to use (use only these):\n{task['facts']}", SCHEMA_V2]
    return "\n\n".join(parts)


def make_spec(task: dict, pack: str | None, ask, firm: str = "Kestrel Lane Advisory", version: int = 1,
              proxy_text: str | None = None) -> tuple[dict, list[str]]:
    """Ask, check, and allow one repair round. Returns the spec and its remaining problems (empty = valid).
    version=2 (opt-in) adds the proxy's management projections to the facts and asks for spec v2."""
    if version == 2:
        task = dict(task, facts=v2_facts(task, proxy_text))
    build = spec_prompt_v2 if version == 2 else spec_prompt
    prompt = build(task, pack, firm)
    spec, probs = {}, ["no reply"]
    for attempt in range(2):
        try:
            spec = llm.extract_json(ask(prompt))
            probs = check(spec, task["facts"])
        except (ValueError, TypeError, AttributeError) as e:
            spec, probs = {}, [f"not a valid spec: {e}"]
        if not probs:
            break
        prompt = (build(task, pack, firm) + "\n\nYour previous spec failed these checks; fix every one and "
                  "reply with the full corrected JSON:\n- " + "\n- ".join(probs[:30]) + "\n\nPrevious spec:\n" + json.dumps(spec)[:20000])
    return spec, probs
