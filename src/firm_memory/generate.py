import json
import re
from html import escape
import os
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import partial
from pathlib import Path

from . import llm
from .harvest import atomic_write

TEMPLATE = (
    "Style: investment-banking board-book slide. White page, dark navy text and headings, one accent colour, "
    "a source footnote line at the bottom, a page number, a 'Confidential' footer, no logo. "
    "Fixed size {w}x{h} pixels."
)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
_log_lock = threading.Lock()


def build_prompt(task: dict, pack: str | None, size: tuple[int, int] = (1600, 900)) -> str:
    # Only these task fields may enter the prompt: the model must never see the answer slide.
    parts = [
        f"Design one board-book slide for {task['audience']} members about {task['company']}.",
        f"Slide type: {task['slide_type']}.",
    ]
    if pack:  # before the facts: the house standard binds, and overrides default habits
        parts.append(f"House standard (binding; follow it over any habit of your own):\n{pack}")
    parts += [f"Facts to use (use only these):\n{task['facts']}", TEMPLATE.format(w=size[0], h=size[1])]
    parts.append("Reply with one self-contained HTML file: inline CSS, no external assets, no images or fonts to download.")
    return "\n\n".join(parts)


def render(html_path: Path, png_path: Path, size: tuple[int, int] = (1600, 900)) -> None:
    chrome = os.environ.get("CHROME", CHROME)
    # Own profile per call: parallel headless runs sharing one profile hand off and exit without a screenshot.
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(
            [chrome, "--headless", f"--user-data-dir={profile}", f"--screenshot={png_path}",
             f"--window-size={size[0]},{size[1]}", "--hide-scrollbars", f"file://{Path(html_path).resolve()}"],
            check=True, capture_output=True, timeout=120,
        )
    if not Path(png_path).exists() or Path(png_path).stat().st_size == 0:
        raise RuntimeError(f"Chrome wrote no screenshot for {html_path}")


def parse_sips_size(out: str) -> tuple[int, int]:
    """(width, height) from `sips -g pixelWidth -g pixelHeight` output."""
    d = dict(l.strip().split(": ", 1) for l in out.splitlines() if ": " in l)
    return int(d["pixelWidth"]), int(d["pixelHeight"])


def real_size(real: Path) -> tuple[int, int]:
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(real)],
                         check=True, capture_output=True, text=True).stdout
    return parse_sips_size(out)


def match_real(png: Path, real: Path, out_jpg: Path) -> None:
    w, h = real_size(real)
    subprocess.run(["sips", "-z", str(h), str(w), "-s", "format", "jpeg",
                    "-s", "formatOptions", "80", str(png), "--out", str(out_jpg)],
                   check=True, capture_output=True)


def _render_native(spec, pptx, size):
    from . import render_pptx
    render_pptx.render(spec, pptx, size=size)


def _pptx_png(pptx: Path, png: Path) -> None:
    import shutil
    import tempfile
    from . import render_pptx
    with tempfile.TemporaryDirectory() as tmp:
        shutil.move(render_pptx.to_png(pptx, Path(tmp))[0], png)


def run_bench(root: Path, model: str, pack: Path | None, limit: int | None = None, workers: int = 3,
              gen=None, render_fn=render, match_fn=match_real, load=None, size_fn=real_size,
              task_ids: Path | None = None, route: str = "html", native_fn=None, png_fn=None,
              resume: str | None = None) -> str:
    if load is None:
        from .tasks import load_tasks as load  # built in parallel (Task 3)
    root = Path(root)
    if resume:  # continue a stopped run under its own recorded conditions
        meta = json.loads((root / "bench" / "runs" / resume / "run.json").read_text())
        model, route = meta["model"], meta.get("route", "html")
        pack = Path(meta["pack"]) if meta.get("pack") else None
    pack_text = Path(pack).read_text() if pack else None  # before mkdir: a bad path leaves no empty run
    tasks = load(root)
    if task_ids:  # a frozen task set (one id per line), e.g. the held-out set R
        want = [l.strip() for l in Path(task_ids).read_text().splitlines() if l.strip()]
        missing = set(want) - {t["id"] for t in tasks}
        if missing:
            raise ValueError(f"task set lists unknown tasks: {sorted(missing)}")
        tasks = [t for t in tasks if t["id"] in set(want)]
    tasks = tasks[:limit]
    if resume:
        run, run_dir = resume, root / "bench" / "runs" / resume
        by_id = {t["id"]: t for t in load(root)}
        failed = {json.loads(l)["task"] for l in (run_dir / "failures.jsonl").read_text().splitlines()
                  if l.strip()} if (run_dir / "failures.jsonl").exists() else set()
        # candidate failures stay final; only tasks never attempted to completion are tried again
        tasks = [by_id[t] for t in meta["tasks"] if not (run_dir / f"{t}.jpg").exists() and t not in failed]
    else:
        now = datetime.now()
        tag = "-native" if route == "native" else ""
        run = f"{model}-{pack.stem if pack else 'nopack'}{tag}-{now:%Y%m%d%H%M%S}"
        run_dir = root / "bench" / "runs" / run
        run_dir.mkdir(parents=True)
        atomic_write(run_dir / "run.json", json.dumps(
            {"run": run, "model": model, "pack": str(pack) if pack else None, "date": now.isoformat(),
             "route": route, "tasks": [t["id"] for t in tasks]}, indent=2).encode())
    gen = gen or partial(llm.ask, model=model, tools="")

    def _native(task, size):  # H25: the model writes a spec; our renderer draws native PowerPoint
        from . import spec as spec_mod
        tid = task["id"]
        spec, probs = spec_mod.make_spec(task, pack_text, lambda p: gen(p, cwd=run_dir))
        atomic_write(run_dir / f"{tid}.spec.json", json.dumps(spec, indent=1).encode())
        if probs:
            raise ValueError("spec failed its checks after one repair: " + "; ".join(probs[:10]))
        words = " ".join(escape(t) for t in spec_mod._strings(spec.get("slides", [])))
        atomic_write(run_dir / f"{tid}.html", f"<html><body><p>{words}</p></body></html>".encode())  # words for flaws/100
        (native_fn or _render_native)(spec, run_dir / f"{tid}.pptx", size)
        (png_fn or _pptx_png)(run_dir / f"{tid}.pptx", run_dir / f"{tid}.png")

    stopped = threading.Event()

    def one(task):
        if stopped.is_set():
            return
        tid = task["id"]
        try:
            rw, rh = size_fn(root / task["slide"])  # candidate keeps the real slide's aspect ratio
            size = (1600, round(1600 * rh / rw))
            if route == "native":
                _native(task, size)
            else:
                html = llm.extract_html(gen(build_prompt(task, pack_text, size), cwd=run_dir))
                atomic_write(run_dir / f"{tid}.html", html.encode())
                render_fn(run_dir / f"{tid}.html", run_dir / f"{tid}.png", size)
            match_fn(run_dir / f"{tid}.png", root / task["slide"], run_dir / f"{tid}.jpg")
        except llm.ModelCallError:
            stopped.set()
            raise
        except Exception as e:  # one bad task must not sink the batch
            with _log_lock, open(run_dir / "failures.jsonl", "a") as f:
                f.write(json.dumps({"task": tid, "error": f"{type(e).__name__}: {e}"}) + "\n")

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, tasks))
    return run


# --- fill for short pages (HOR-r1, docs/research/protocols/HOR-r1-fill-density.md) --------------------------------
# What banks put on short pages, as spec fields the renderer already draws: a commentary column (bullets panel), an
# assumption box (labelled panel) and methodology footnotes. Every item quotes the source facts, and every number in
# an item must be in its own quote.
FILL_LIMITS = {"commentary": (5, 160), "assumptions": (6, 40), "footnotes": (3, 220)}
_WORD = re.compile(r"[a-z0-9$%.]+")


def _norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", s).strip().lower()


def _words(s: str) -> set:
    return set(_WORD.findall(_norm(s)))


def _overlap(a: str, b: str) -> float:
    x, y = _words(a), _words(b)
    return len(x & y) / len(x | y) if x and y else 0.0


def _item_text(kind: str, it: dict) -> str:
    return f"{it.get('label', '')}: {it.get('value', '')}" if kind == "assumptions" else str(it.get("text", ""))


def fill_prompt(slide: dict, facts: str) -> str:
    shown = json.dumps(slide, ensure_ascii=False)[:12000]
    return (
        "You add the supporting material an investment bank prints on a board-book page whose exhibit leaves "
        "space unused. Banks fill such space with source-backed elements, never with decoration:\n"
        "- commentary: 2 to 5 short points on method, basis or assumptions (a 'Methodology' or 'Assumptions' "
        "column), each at most 160 characters;\n"
        "- assumptions: up to 6 label/value rows (selection criteria, discount rate, valuation date, share basis), "
        "label and value each at most 40 characters;\n"
        "- footnotes: up to 3 methodology footnotes, each at most 220 characters.\n"
        "Rules: use ONLY facts in the source text below. Every item carries \"quote\": a verbatim excerpt of the "
        "source (at most 300 characters) that states it, and every number in the item must appear in that quote. "
        "Every item must be about THIS page's exhibit: its method, its data set or selection, its basis, or the "
        "inputs behind its figures; facts about other analyses or the deal process do not belong on this page. "
        "Do not repeat anything the page already shows; each item states a different fact. No takeaway or summary "
        "callouts, no bank or adviser names (say 'the Advisor'), no new tables of figures. Leave out a part rather "
        "than pad it.\n\n"
        f"The page (slide spec JSON):\n{shown}\n\nSource text (the filing):\n{facts}\n\n"
        'Reply with JSON only: {"commentary_title": str, "commentary": [{"text", "quote"}], '
        '"assumptions_title": str, "assumptions": [{"label", "value", "quote"}], "footnotes": [{"text", "quote"}]}')


def check_fill(fill: dict, facts: str, slide: dict) -> list[str]:
    """Problems with a fill (empty = valid): quotes verbatim in the facts, numbers only from the item's own quote,
    no repeats among items or of the page, no takeaway titles, length caps (HOR-r1 protocol)."""
    from . import spec as sm
    probs, src = [], _norm(facts)
    on_page = [t for t in sm._strings(slide) if len(t) > 12]
    seen = []
    for t in ("commentary_title", "assumptions_title"):
        if sm._TAKEAWAY.search(str(fill.get(t) or "")):
            probs.append(f"{t} {fill[t]!r}: takeaway or summary panels are banned")
    for kind, (most, chars) in FILL_LIMITS.items():
        items = fill.get(kind) or []
        if len(items) > most:
            probs.append(f"{kind}: more than {most} items")
        for it in items:
            text, quote = _item_text(kind, it), str(it.get("quote", ""))
            parts = [it.get("label", ""), it.get("value", "")] if kind == "assumptions" else [text]
            if any(len(str(p)) > chars for p in parts):
                probs.append(f"{kind} {text!r}: longer than {chars} characters")
            if not quote or _norm(quote) not in src:
                probs.append(f"{kind} {text!r}: quote {quote[:80]!r} is not in the source")
            have = sm._all_numbers(quote)
            for v in sorted(sm._all_numbers(text) - have):
                probs.append(f"{kind} {text!r}: number {v:g} is not in its quote")
            if sm._EMOJI.search(text):
                probs.append(f"{kind} {text!r}: emoji are banned")
            if any(_overlap(text, s) > 0.6 for s in seen):
                probs.append(f"{kind} {text!r}: repeats another item")
            if any(_overlap(text, s) > 0.6 or _norm(text) in _norm(s) for s in on_page):
                probs.append(f"{kind} {text!r}: already on the slide")
            seen.append(text)
    return probs


def add_fill(slide: dict, fill: dict, side: bool = False) -> dict:
    """`slide` with the fill drawn in fields the renderer already has; the input is not changed. With `side` (opt-in,
    HOR-r3), a football field takes the commentary and the assumption box in a right column even beside a strip or
    a reference group, stacked under any column of its own (compose(dense=True) keeps that column)."""
    import copy
    out = copy.deepcopy(slide)
    com = [{"cells": [c["text"]]} for c in fill.get("commentary") or []]
    asm = [{"cells": [a["label"], a["value"]]} for a in fill.get("assumptions") or []]
    if out.get("layout") == "football_field" and side:
        add = ([{"title": fill.get("commentary_title") or "Methodology", "kind": "bullets", "rows": com}] if com else []) + (
            [{"title": fill.get("assumptions_title") or "Key assumptions", "kind": "labelled", "rows": asm}] if asm else [])
        if add:
            col = out.setdefault("side", {"at": "right", "width": 0.28, "panels": []})
            col["panels"] = [dict(p, row=i) for i, p in enumerate(col["panels"] + add, 1)]
    elif out.get("layout") == "football_field":
        free = not out.get("strip") and not out.get("side") and not any(g.get("reference") for g in out.get("groups", []))
        if com and free:
            out["side"] = {"at": "right", "width": 0.28, "panels": [
                {"title": fill.get("commentary_title") or "Methodology", "kind": "bullets", "rows": com, "row": 1}]}
    else:
        panels = out.setdefault("panels", [])
        if asm:
            panels.append({"title": fill.get("assumptions_title") or "Key assumptions", "kind": "labelled", "rows": asm})
        if com and not any(p["kind"] == "bullets" for p in panels) and not out.get("side"):
            panels.append({"title": fill.get("commentary_title") or "Methodology", "kind": "bullets", "rows": com})
    notes = [f["text"] for f in fill.get("footnotes") or []]
    if notes:
        old = out.get("footnotes") or []
        src = [n for n in old if n.lower().startswith("source:")]
        out["footnotes"] = [n for n in old if n not in src] + notes + src
    return out


def short_firm(slide: dict, firm: str = "Kestrel Lane Advisory", short: str = "Kestrel Lane") -> dict:
    """`slide` with the firm's short name in its source line and footnotes, where the long name can break fit
    (HOR-r2: 21 characters against 11 for 'the Advisor'); the input is not changed."""
    out = dict(slide)
    if isinstance(out.get("source"), str):
        out["source"] = out["source"].replace(firm, short)
    if out.get("footnotes"):
        out["footnotes"] = [n.replace(firm, short) if isinstance(n, str) else n for n in out["footnotes"]]
    return out


def replan(options, compose, need: int = 2):
    """Re-plan after a copy removal (HOR-r3): compose each (tag, slide) option in order and stop at the first with at
    least `need` picks; else the option with the most picks (the earliest on ties). Returns (tag, compose result)."""
    best = None
    for tag, sl in options:
        res = compose(sl)
        if len(res["picked"]) >= need:
            return tag, res
        if best is None or len(res["picked"]) > len(best[1]["picked"]):
            best = (tag, res)
    return best


def make_fill(slide: dict, facts: str, ask, tries: int = 2) -> tuple[dict, list[str]]:
    """Ask for a fill, check it, and allow one repair. Returns the fill and its remaining problems."""
    prompt = fill_prompt(slide, facts)
    fill, probs = {}, ["no reply"]
    for _ in range(tries):
        try:
            fill = llm.extract_json(ask(prompt))
            probs = check_fill(fill, facts, slide)
        except (ValueError, TypeError, AttributeError, KeyError) as e:
            fill, probs = {}, [f"not a valid fill: {e}"]
        if not probs:
            break
        prompt = (fill_prompt(slide, facts) + "\n\nYour previous reply failed these checks; fix every one (drop an "
                  "item rather than guess) and reply with the full corrected JSON:\n- " + "\n- ".join(probs[:30])
                  + "\n\nPrevious reply:\n" + json.dumps(fill)[:8000])
    return fill, probs


# --- clean copy (HOR-r2, docs/research/protocols/HOR-r2-clean-copy.md) ------------------------------------------
# Machine-copy tells a reader or a judge spots: n.a. values, anonymisation placeholders, text that admits missing data,
# boilerplate padding and one-row boxes. copy_check lists them; copy_repair removes the ones a rule can; clean_copy
# asks the model once for the rest and keeps its reply only if it adds no number and loses no panel. All opt-in.
COPY_NA = re.compile(r"(?i)^\s*(?:n\.?\s?[am]\.?|n/[am]|not (?:stated|disclosed|provided|available|given|meaningful))\s*$")
COPY_PLACEHOLDER = re.compile(r"\b[Tt]he Advisor\b|\b(?:Party|Bidder|Company|Sponsor|Buyer|Acquiror|Target) [A-H]\b")
COPY_ADMITS = re.compile(r"(?i)\bnot (?:separately |publicly )?(?:stated|disclosed|provided|available|given|specified)\b"
                         r"|\b(?:in|from|by) the (?:source|facts)\b|\bsource (?:materials? )?(?:does|do) not\b"
                         r"|\bthe facts\b|\bn\.[am]\.|\bn/[am]\b")
COPY_BOILERPLATE = ("professional judgment", "inherently uncertain", "inherently subject", "not been audited",
                    "no company is identical", "no company or transaction", "not necessarily indicative",
                    "does not purport", "do not purport", "reasonably prepared", "best currently available",
                    "for illustrative purposes", "should not be relied", "subject to significant uncertaint")
_GRIDS = ("table", "grid")


def _panels(slide):
    yield from slide.get("panels") or []
    yield from (slide.get("side") or {}).get("panels") or []


def _na_lines(p):
    """(columns, rows) of a table or grid panel whose every value is n.a. A table's first column is its labels."""
    rows = p.get("rows") or []
    first = 1 if p.get("kind") == "table" else 0
    vals = [[bool(COPY_NA.match(str(c))) for c in r.get("cells", [])[first:]] for r in rows]
    width = max((len(v) for v in vals), default=0)
    cols = {j + first for j in range(width) if rows and all(j < len(v) and v[j] for v in vals)}
    lines = {i for i, v in enumerate(vals) if v and all(v)}
    return cols, lines


def _boiler(text):
    t = text.lower()
    return any(k in t for k in COPY_BOILERPLATE)


def copy_check(spec: dict) -> list[dict]:
    """Copy tells on a slide (or on every slide of a spec): [{"tell", "where", "text"}]. "na-cell" (a lone n.a. inside
    a filled table) is secondary: bank pages print NA and NM in dense tables too."""
    if "slides" in spec:
        return [t for s in spec["slides"] for t in copy_check(s)]
    from . import spec as sm
    out = []
    add = lambda tell, where, text: out.append({"tell": tell, "where": where, "text": str(text)[:200]})
    for i, p in enumerate(_panels(spec)):
        name, kind = p.get("title") or p.get("kind"), p.get("kind")
        if kind in _GRIDS:
            cols, lines = _na_lines(p)
            heads = p.get("columns") or []
            for j in sorted(cols):
                add("na-line", f"{name}: column {heads[j] if j < len(heads) else j}", "n.a.")
            first = 1 if kind == "table" else 0
            for ri, r in enumerate(p.get("rows") or []):
                if ri in lines:
                    add("na-line", f"{name}: row {r.get('label') or (r.get('cells') or [''])[0]}", "n.a.")
                    continue
                for j, c in enumerate(r.get("cells", [])):
                    if j >= first and j not in cols and COPY_NA.match(str(c)):
                        add("na-cell", f"{name}: row {r.get('label') or r['cells'][0]}", c)
        if kind == "labelled":
            for r in p.get("rows") or []:
                if len(r.get("cells", [])) == 2 and COPY_NA.match(str(r["cells"][1])):
                    add("na-field", f"{name}: {r['cells'][0]}", r["cells"][1])
            if len(p.get("rows") or []) == 1:
                add("one-row box", name, json.dumps(p["rows"][0].get("cells")))
    for text in sm._strings(spec):
        if COPY_NA.match(text):
            continue  # counted above as a value
        if COPY_PLACEHOLDER.search(text):
            add("placeholder", "text", text)
        if COPY_ADMITS.search(text):
            add("admits", "text", text)
    grid_text = {str(c) for p in _panels(spec) if p.get("kind") in _GRIDS
                 for r in p.get("rows") or [] for c in r.get("cells", [])}
    for text in sm._strings(spec):
        if text not in grid_text and _boiler(text):
            add("boilerplate", "text", text)
    for ln in spec.get("lines") or []:
        if COPY_NA.match(str(ln.get("value", ""))):
            add("na-field", f"line {ln.get('label')}", ln.get("value"))
    return out


def _drop_lines(p):
    cols, lines = _na_lines(p)
    if p.get("marks"):  # shortcut: panels with cell marks keep their shape, as the marks index cells
        return p
    p["rows"] = [r for i, r in enumerate(p.get("rows") or []) if i not in lines]
    if cols:
        keep = [j for j in range(len(p.get("columns") or [])) if j not in cols]
        new = {j: n for n, j in enumerate(keep)}
        p["columns"] = [p["columns"][j] for j in keep]
        if p.get("align"):
            p["align"] = [a for j, a in enumerate(p["align"]) if j not in cols]
        for r in p["rows"]:
            r["cells"] = [c for j, c in enumerate(r.get("cells", [])) if j not in cols]
        sps = []
        for sp in p.get("spanners") or []:
            inside = [new[j] for j in range(sp["from"], sp["to"] + 1) if j in new]
            if inside:
                sps.append(dict(sp, **{"from": inside[0], "to": inside[-1]}))
        if "spanners" in p:
            p["spanners"] = sps
    if p.get("base") is not None:
        b0, b1 = p["base"]
        if b0 in lines or b1 in cols:
            del p["base"]
        else:
            p["base"] = [b0 - sum(i < b0 for i in lines), b1 - sum(j < b1 for j in cols)]
    return p


def copy_repair(slide: dict, firm: str = "Kestrel Lane Advisory") -> dict:
    """The rule-based part of the copy pass, on a copy: the firm's name for 'the Advisor'; all-n.a. columns and rows,
    n.a. card fields, one-row boxes, and number-free notes that admit missing data or are boilerplate, dropped. A
    slide never loses its last panel. Nothing is added, so no number can be."""
    import copy
    from . import spec as sm

    def name(o):
        if isinstance(o, str):
            return re.sub(r"\b[Tt]he Advisor\b", firm, o)
        if isinstance(o, list):
            return [name(v) for v in o]
        if isinstance(o, dict):
            return {k: name(v) for k, v in o.items()}
        return o
    out = name(copy.deepcopy(slide))
    for holder in (out, out.get("side") or {}):
        panels = holder.get("panels")
        if not panels:
            continue
        for p in panels:
            if p.get("kind") in _GRIDS:
                _drop_lines(p)
            if p.get("kind") == "labelled":
                p["rows"] = [r for r in p.get("rows") or []
                             if not (len(r.get("cells", [])) == 2 and COPY_NA.match(str(r["cells"][1])))]
        kept = [p for p in panels if (p.get("rows") or p.get("kind") not in _GRIDS + ("labelled", "bullets"))
                and not (p.get("kind") == "labelled" and len(p.get("rows") or []) <= 1)]
        holder["panels"] = kept if kept or holder is not out else panels[:1]
    if "lines" in out:
        out["lines"] = [ln for ln in out["lines"] if not COPY_NA.match(str(ln.get("value", "")))]
    if out.get("footnotes"):
        out["footnotes"] = [n for n in out["footnotes"]
                            if sm.numbers_in(n) or not (COPY_ADMITS.search(n) or _boiler(n))]
    return out


def copy_guard(before: dict, after: dict) -> list[str]:
    """Problems with a model's copy edit (empty = keep it): no number that `before` does not show, the same layout,
    every panel kept, no new shape problem, and no more tells."""
    from . import spec as sm
    probs = []
    if not isinstance(after, dict) or after.get("layout") != before.get("layout"):
        return ["the reply must be the same slide (same layout)"]
    have = {v for t in sm._strings(before) for v in sm._all_numbers(t)}
    for t in sm._strings(after):
        for v in sm.numbers_in(t):
            if v not in have:
                probs.append(f"number {v:g} in {t[:80]!r} is not on the slide before")
    titles = {p.get("title") for p in _panels(after)}
    probs += [f"panel {p.get('title')!r} was removed" for p in _panels(before) if p.get("title") not in titles]
    try:
        old, new = set(sm._check_v2(before)), sm._check_v2(after)
    except (TypeError, KeyError, ValueError, AttributeError) as e:
        old, new = set(), [f"not a valid slide: {e}"]
    probs += [p for p in new if p not in old]
    if len(copy_check(after)) > len(copy_check(before)):
        probs.append("more copy tells than before")
    return probs


def copy_prompt(slide: dict, tells: list[dict], firm: str = "Kestrel Lane Advisory") -> str:
    found = "\n".join(f"- {t['tell']} ({t['where']}): {t['text']}" for t in tells)
    return (
        f"This board-book slide spec was prepared by {firm}. A reviewer found machine-written copy on it that a bank "
        "would never print:\n" + found + "\n\n"
        "Rewrite ONLY the flagged text so the page reads like the bank's own book:\n"
        "- never print n.a. or n.m. as a headline value, and never say a value is missing, 'not stated', 'not "
        "disclosed' or 'not in the source': drop that cell's row or column, the card field, the clause or the "
        "note instead;\n"
        f"- name parties as the bank would: the preparer is {firm}; no placeholders such as 'the Advisor' or "
        "'Party A';\n"
        "- footnotes in bank register: terse 'Source: ...' and 'Note: ...' lines on definitions, basis and dates; "
        "no disclaimers or padding about judgment, uncertainty or audits (delete such a bullet or note, or keep "
        "only its factual part);\n"
        "- a box with a single trivial row: delete it.\n"
        "Hard rules, checked by code: do not add, change or move any number; every number you keep must already be "
        "on the slide. Keep the layout and every panel (same titles); change nothing that is not flagged.\n\n"
        f"The slide (spec JSON):\n{json.dumps(slide, ensure_ascii=False)[:16000]}\n\n"
        "Reply with the full corrected slide as JSON only.")


def clean_copy(slide: dict, ask, firm: str = "Kestrel Lane Advisory") -> tuple[dict, dict]:
    """copy_repair, then at most one model call on the primary tells left (a lone n.a. cell is not sent). The reply is
    kept only if copy_guard finds nothing; otherwise the rule-based repair stands. Returns (slide, log)."""
    base = copy_repair(slide, firm)
    tells = [t for t in copy_check(base) if t["tell"] != "na-cell"]
    log = {"asked": False, "tells": tells, "guard": []}
    if not tells:
        return base, log
    log["asked"] = True
    try:
        cand = llm.extract_json(ask(copy_prompt(base, tells, firm)))
    except (ValueError, TypeError, AttributeError) as e:
        log["guard"] = [f"not JSON: {e}"]
        return base, log
    log["guard"] = copy_guard(base, cand)
    return (base, log) if log["guard"] else (copy_repair(cand, firm), log)


def clean_fill(fill: dict) -> dict:
    """A fill (HOR-r1) without items that admit missing data or are boilerplate, n.a. rows, or a one-row box."""
    bad = lambda t: bool(COPY_ADMITS.search(t) or _boiler(t))
    out = dict(fill)
    for kind in ("commentary", "footnotes"):
        out[kind] = [it for it in fill.get(kind) or [] if not bad(str(it.get("text", "")))]
    asm = [it for it in fill.get("assumptions") or []
           if not COPY_NA.match(str(it.get("value", ""))) and not bad(_item_text("assumptions", it))]
    out["assumptions"] = asm if len(asm) > 1 else []
    return out
