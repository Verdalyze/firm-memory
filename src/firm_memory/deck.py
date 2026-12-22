"""A short board deck for one deal, from its proxy's financial-analysis section and a house pack.
Slide 1 is generated first and becomes the template; the others are generated in parallel with its HTML as the
style reference, so the deck reads as one document. Each slide is timed."""
import json
import os
import re
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

from . import llm
from .generate import CHROME, build_prompt, render
from .harvest import atomic_write
from .proxy import cut_section

SLIDES = [
    "Transaction overview: the offer, its premium to the unaffected share price, and the key terms in the facts",
    "Valuation summary (football field): every analysis's per-share range against the unaffected price and the offer",
    "Comparable companies analysis: the peer set, its multiples, and the implied per-share range",
    "Precedent transactions and premiums paid: the premia applied and the implied per-share range",
    "Discounted cash flow analysis: the projections basis, discount rate, terminal assumptions and implied range",
]
BRAND = ("Prepared by Kestrel Lane Advisory, a fictional advisory firm: put that name in the header or footer. "
         "Do not use the name, logo or visual identity of any real bank. Credit the analyses to their source in a footnote.")
SIZE = (1600, 900)


def print_pdf(html: Path, pdf: Path) -> None:
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run([os.environ.get("CHROME", CHROME), "--headless", f"--user-data-dir={profile}",
                        "--no-pdf-header-footer", f"--print-to-pdf={pdf}", f"file://{Path(html).resolve()}"],
                       check=True, capture_output=True, timeout=120)


def pptx_pdf(pptx: Path, pdf: Path) -> None:
    from .render_pptx import _soffice
    with tempfile.TemporaryDirectory() as profile, tempfile.TemporaryDirectory() as tmp:
        subprocess.run([_soffice(), f"-env:UserInstallation=file://{profile}", "--headless", "--convert-to", "pdf",
                        "--outdir", tmp, str(pptx)], check=True, capture_output=True, timeout=180)
        Path(tmp, Path(pptx).with_suffix(".pdf").name).replace(pdf)


def _native_deck(row, facts, pack, out, gen, native_fn, pdf_fn, workers):
    """H25 route: each slide's content is a checked spec; one renderer draws the whole deck, so it is consistent
    without a template slide, and all slides run in parallel."""
    from .render_pptx import render as draw
    from .spec import make_spec
    timing = [None] * len(SLIDES)

    def one(i):
        t0 = time.monotonic()
        task = {"audience": "board", "company": row["company"], "slide_type": SLIDES[i], "facts": facts}
        for _ in range(2):  # a slide that still fails after its repair round gets one fresh attempt
            spec, probs = make_spec(task, pack, lambda p: gen(p, cwd=out))
            if not probs:
                break
        timing[i] = round(time.monotonic() - t0, 1)
        if probs:
            raise ValueError(f"slide {i + 1} failed its checks after one repair: " + "; ".join(probs[:8]))
        return spec

    t0 = time.monotonic()
    with ThreadPoolExecutor(workers) as ex:
        specs = list(ex.map(one, range(len(SLIDES))))
    deck = {**(specs[0].get("deck") or {}), "firm": "Kestrel Lane Advisory"}
    full = {"spec": 1, "deck": deck, "slides": [s["slides"][0] for s in specs],
            "receipts": [r for s in specs for r in s.get("receipts") or []]}
    atomic_write(out / "deck.spec.json", json.dumps(full, indent=1).encode())
    draw_fn = native_fn or (lambda s, p, size, **o: draw(s, p, size=size, **o))
    opt = {"horizontal_bands": True, "column_fallback": True}
    tries = [("16:9", SIZE, {}), ("16:9, opt-in layouts", SIZE, opt), ("letter landscape, opt-in layouts", LETTER, opt)]
    for n, (layout, size, opts) in enumerate(tries):  # a layout that does not fit is redrawn, never regenerated
        try:
            draw_fn(full, out / "deck.pptx", size, **opts)
            break
        except ValueError:
            if n == len(tries) - 1:
                raise
    (pdf_fn or pptx_pdf)(out / "deck.pptx", out / "deck.pdf")
    total = round(time.monotonic() - t0, 1)
    atomic_write(out / "timing.json", json.dumps({"slides": timing, "total_seconds": total, "route": "native",
                                                  "accession": row["accession"], "layout": layout,
                                                  "page": list(size)}, indent=2).encode())
    return {"pdf": out / "deck.pdf", "pptx": out / "deck.pptx", "slides": timing, "total_seconds": total}


LETTER = (1056, 816)  # US letter landscape at 96 dpi: the page bank board books are drawn on


def deal_terms(proxy: str, limit: int = 2) -> str:
    """The proxy's merger-consideration sentences, so the offer is a stated fact rather than one the model infers."""
    sentences = re.split(r"(?<=[.?!])\s+", " ".join(proxy.split()))  # a decimal point is never followed by a space
    found = [x for x in sentences if re.search(r"right to receive \$\s?\d", x)]
    def clip(x, width=1200 // limit):  # a long sentence keeps a window around its price, never just its start
        i = re.search(r"right to receive \$", x).start()
        a = max(0, min(i - width // 3, len(x) - width))
        return ("…" if a else "") + x[a:a + width] + ("…" if a + width < len(x) else "")
    return " ".join(clip(x) for x in list(dict.fromkeys(found))[:limit])


def build_deck(root: Path, accession: str, start: str, end: str, pack: str | None, out: Path, model: str = "sonnet",
               gen=None, render_fn=render, pdf_fn=None, workers: int = 4, route: str = "html", native_fn=None) -> dict:
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"{out} is not empty; pick a new folder")
    root = Path(root)
    row = next(r for r in map(json.loads, (root / "edgar/manifest.jsonl").read_text().splitlines())
               if r["accession"] == accession)
    proxy = (root / "edgar" / accession / "proxy.txt").read_text()
    facts = cut_section(proxy, start, end)
    if route == "native" and (terms := deal_terms(proxy)):
        facts = f"Deal terms (proxy): {terms}\n\n{facts}"
    out.mkdir(parents=True, exist_ok=True)
    gen = gen or partial(llm.ask, model=model, tools="")
    if route == "native":
        return _native_deck(row, facts, pack, out, gen, native_fn, pdf_fn, max(workers, len(SLIDES)))
    pdf_fn = pdf_fn or print_pdf
    timing = [None] * len(SLIDES)

    def one(i, template=None):
        t0 = time.monotonic()
        task = {"audience": "board", "company": row["company"], "slide_type": SLIDES[i], "facts": facts}
        prompt = build_prompt(task, pack, SIZE) + f"\n\n{BRAND}\nThis is slide {i + 1} of {len(SLIDES)}; put {i + 1} as the page number."
        if template:
            prompt += ("\n\nDeck template (binding): match this slide's colours, fonts, title and subtitle style, header, "
                       f"footer and margins exactly; change only the content.\n{template}")
        html = llm.extract_html(gen(prompt, cwd=out))
        atomic_write(out / f"slide{i + 1}.html", html.encode())
        render_fn(out / f"slide{i + 1}.html", out / f"slide{i + 1}.png", SIZE)
        timing[i] = round(time.monotonic() - t0, 1)
        return html

    t0 = time.monotonic()
    first = one(0)
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(lambda i: one(i, first), range(1, len(SLIDES))))
    pages = "".join(f'<img src="slide{i}.png">' for i in range(1, len(SLIDES) + 1))
    atomic_write(out / "deck.html", (f"<!doctype html><style>@page{{size:{SIZE[0]}px {SIZE[1]}px;margin:0}}"
                                     f"body{{margin:0}}img{{display:block;width:{SIZE[0]}px;height:{SIZE[1]}px;"
                                     f"page-break-after:always}}</style>{pages}").encode())
    pdf_fn(out / "deck.html", out / "deck.pdf")
    total = round(time.monotonic() - t0, 1)
    atomic_write(out / "timing.json", json.dumps({"slides": timing, "total_seconds": total, "model": model,
                                                  "accession": accession}, indent=2).encode())
    return {"pdf": out / "deck.pdf", "slides": timing, "total_seconds": total}


# --- choosing one variant per page for the whole deck (wave 4 R: docs/research/protocols/R-rhythm.md) ------------

FORMS = ("table", "chart", "football_field", "bridge", "text", "mixed")
_CHARTS = {"columns", "line", "ring", "timeline"}
# Fitted on the fit half of 12 real fairness books (docs/research/2026-12-23-wave4-r-rhythm.md): share of consecutive
# analysis pages with the same form, and the 95th percentile run of one form.
TARGET_SAME = 0.511
RUN_CAP = 5
WEIGHTS = {"same": 0.02, "repeat": 0.03, "run": 0.05}
REPEAT = 0.8  # layout IoU at or above which a page repeats the previous page's arrangement


def form_of(slide) -> str:
    """Form class of a slide spec: football_field, bridge, mixed (a chart and a table), chart, table or text."""
    if slide.get("layout") == "football_field":
        return "football_field"
    kinds = {p.get("kind") for p in slide.get("panels", []) + [p for k in ("side", "below")
                                                               for p in (slide.get(k) or {}).get("panels", [])]}
    if "bridge" in kinds:
        return "bridge"
    chart, table = bool(kinds & _CHARTS), bool(kinds & {"table", "labelled", "grid"})
    return "mixed" if chart and table else "chart" if chart else "table" if table else "text"


def _iou(a, b):
    ix = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    iy = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    inter = max(ix, 0) * max(iy, 0)
    return inter / (a[2] * a[3] + b[2] * b[3] - inter or 1)


def layout_iou(A, B) -> float:
    """Area-weighted IoU of best-matched (x, y, w, h) boxes, averaged over both directions (1 = same arrangement)."""
    if not A or not B:
        return float(not A and not B)
    one = lambda X, Y: sum(max(_iou(x, y) for y in Y) * x[2] * x[3] for x in X) / sum(x[2] * x[3] for x in X)
    return (one(A, B) + one(B, A)) / 2


def sig_boxes(sig) -> list:
    """The block boxes of a compose.signature, for layout_iou."""
    return [b[2] for b in sig.get("blocks", [])]


def _step(pages, i, a, b):
    """(same form, repeat penalised) for the transition into page i from candidate a to candidate b."""
    ca, cb = pages[i - 1]["candidates"][a], pages[i]["candidates"][b]
    rep = not pages[i].get("parallel") and layout_iou(ca["boxes"], cb["boxes"]) >= REPEAT
    return ca["form"] == cb["form"], rep


def objective(pages, picks, target=TARGET_SAME, weights=WEIGHTS, cap=RUN_CAP) -> float:
    """Deck score of one pick per page: page scores, less the rhythm terms (same-form transitions away from
    target x (n - 1), non-parallel layout repeats, pages beyond a run of `cap` of one form)."""
    total, same, run = pages[0]["candidates"][picks[0]]["score"], 0, 1
    for i in range(1, len(pages)):
        s, rep = _step(pages, i, picks[i - 1], picks[i])
        same, run = same + s, run + 1 if s else 1
        total += pages[i]["candidates"][picks[i]]["score"] - weights["repeat"] * rep - weights["run"] * (run > cap)
    if target is not None:
        total -= weights["same"] * abs(same - target * (len(pages) - 1))
    return total


def choose(pages, target=TARGET_SAME, weights=WEIGHTS, cap=RUN_CAP) -> list[int]:
    """One candidate index per page maximising `objective`, by dynamic programming over pages with state
    (candidate, same-form transitions so far, current run length). pages: [{"candidates": [{"score", "form",
    "boxes"}], "parallel": bool (same content as the page before: no repeat penalty)}]."""
    states = {(k, 0, 1): (c["score"], None) for k, c in enumerate(pages[0]["candidates"])}
    back = [states]
    for i in range(1, len(pages)):
        nxt = {}
        for (a, same, run), (v, _) in states.items():
            for b, cb in enumerate(pages[i]["candidates"]):
                s, rep = _step(pages, i, a, b)
                key = (b, same + s, min(run + 1, cap + 1) if s else 1)
                val = v + cb["score"] - weights["repeat"] * rep - weights["run"] * (key[2] > cap)
                if key not in nxt or val > nxt[key][0]:
                    nxt[key] = (val, (a, same, run))
        states = nxt
        back.append(states)
    end = lambda k: states[k][0] - (weights["same"] * abs(k[1] - target * (len(pages) - 1)) if target is not None else 0)
    key, picks = max(states, key=end), []
    for i in range(len(pages) - 1, -1, -1):
        picks.append(key[0])
        key = back[i][key][1]
    return picks[::-1]


def greedy(pages) -> list[int]:
    """Each page's best-scoring candidate, chosen alone (the baseline)."""
    return [max(range(len(p["candidates"])), key=lambda k: p["candidates"][k]["score"]) for p in pages]


def rhythm(forms, repeats, parallel) -> dict:
    """Rhythm of one deck: forms per page; repeats and parallel per transition (page i-1 to i)."""
    n = max(len(forms) - 1, 1)
    runs, k = [], 1
    for a, b in zip(forms, forms[1:]):
        if a == b:
            k += 1
        else:
            runs.append(k)
            k = 1
    runs.append(k)
    np_ = [r for r, p in zip(repeats, parallel) if not p]
    return {"same_form_rate": sum(a == b for a, b in zip(forms, forms[1:])) / n, "runs": runs,
            "repeat_nonparallel": [sum(np_), len(np_)],
            "same_form_and_repeat": sum(a == b and r for a, b, r in zip(forms, forms[1:], repeats)) / n}
