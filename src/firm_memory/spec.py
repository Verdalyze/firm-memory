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
_SKIP_KEYS = {"layout", "kind", "style", "align", "format", "axis", "emphasis", "reference", "spec", "badge"}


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


def spec_prompt(task: dict, pack: str | None, firm: str = "Kestrel Lane Advisory") -> str:
    parts = [f"Write the content of one board-book slide for {task['audience']} members about {task['company']}.",
             f"Slide type: {task['slide_type']}. Prepared by {firm} (fictional)."]
    if pack:
        parts.append(f"House standard (binding for content, wording, footnotes and sourcing):\n{pack}")
    parts += [f"Facts to use (use only these):\n{task['facts']}", SCHEMA]
    return "\n\n".join(parts)


def make_spec(task: dict, pack: str | None, ask, firm: str = "Kestrel Lane Advisory") -> tuple[dict, list[str]]:
    """Ask, check, and allow one repair round. Returns the spec and its remaining problems (empty = valid)."""
    prompt = spec_prompt(task, pack, firm)
    spec, probs = {}, ["no reply"]
    for attempt in range(2):
        try:
            spec = llm.extract_json(ask(prompt))
            probs = check(spec, task["facts"])
        except (ValueError, TypeError, AttributeError) as e:
            spec, probs = {}, [f"not a valid spec: {e}"]
        if not probs:
            break
        prompt = (spec_prompt(task, pack, firm) + "\n\nYour previous spec failed these checks; fix every one and "
                  "reply with the full corrected JSON:\n- " + "\n- ".join(probs[:30]) + "\n\nPrevious spec:\n" + json.dumps(spec)[:20000])
    return spec, probs
