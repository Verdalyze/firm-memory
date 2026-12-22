"""Wave 4 Q: reconstruction teardown (docs/research/protocols/Q-teardown.md). Real pages are transcribed into spec
v2, rendered in the bank's house profile and diffed against the original, measure by measure.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
      uv run python scripts/wave4_q_teardown.py transcribe [KEY ...]   # <= 40 Sonnet calls; a spec on disk is kept
    ... render before|after [KEY ...]     # draws each spec; `after` switches every wave 4 Q fix on
    ... diff before|after                 # structured diff, defect counts, style %
    ... sheet [KEY ...]                   # real | before | after contact sheets
    ... holdout                           # wave 2 G / 3 L survivors, fixes off and on (no calls)
"""
import copy
import json
import random
import re
import shutil
import struct
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median

import wave2_g_pipeline as g
from firm_memory import fidelity as fd
from firm_memory import house, llm
from firm_memory import render_pptx as rp
from firm_memory import spec as sm
from firm_memory import style_extract as se

OUT = Path("<workspace>/firm-memory-wave4-q")
MODEL, BUDGET = "claude-sonnet-5-5", 40
A, B, C, D = "0001104659-26-043531/tm2611660d2_ex99-cxiii/tm2611660d2_ex99-cxiiiimg0", \
    "0001140361-25-035726/ny20055352x2_ex16-cii/ny20055352x2_ex16-ciislide", \
    "0001193125-26-362085/d75151dex9916cxxv/g75151ex16cxxvp", \
    "0001104659-26-063825/tm2611054d2_ex99-c3/tm2611054d2_ex99-c3img00"
PAGES = {  # key: (page under corpus/edgar, bundled profile slug or None for an auto profile)
    "GS-FF": (A + "05", "goldman-sachs"), "GS-DCF": (A + "06", "goldman-sachs"), "GS-PREC": (A + "08", "goldman-sachs"),
    "MS-FF": (B + "9", "morgan-stanley"), "MS-DCF": (B + "21", "morgan-stanley"), "MS-PREC": (B + "19", "morgan-stanley"),
    "CITI-FF": (C + "11g1", "citi"), "CITI-DCF": (C + "14g1", "citi"), "CITI-PREM": (C + "20g1", "citi"),
    "JPM-FF": (D + "5", "jp-morgan"), "JPM-COMPS": (D + "6", "jp-morgan"), "JPM-DCF": (D + "7", "jp-morgan"),
    "CV-COMPS": ("0001193125-26-142359/d847314dex99c3/g847314g00g08", None),
    "CV-DCF": ("0001193125-26-142359/d847314dex99c3/g847314g00g09", None),
    "CV-PREC": ("0001193125-26-377066/d81410dex99c6/g81410exc6p27g1", None),
    "EV-PREM": ("0001140361-25-040576/ny20057455x1_exc10/ny20057455x1_exc8img06", None),
    "EV-DCF": ("0001140361-25-040576/ny20057455x1_exc4/ny20057455x1_exc4img34", None),
    "KR-COMPS": ("0001213900-25-102147/ea026176901ex99-c1_bright/ex99c1_020", None),
    "MO-PREM": ("0001140361-26-045394/ny20083135x2_exc7/ny20083135x2_exc7img35", None),
    "MO-DCF": ("0001140361-26-045394/ny20083135x2_exc12/ny20083135x2_exc12img07", None),
}
_keys = sorted(PAGES)
random.Random(20261225).shuffle(_keys)
DEV, TEST = sorted(_keys[:12]), sorted(_keys[12:])
_lock = threading.Lock()


def real(key):
    return g.CORPUS / "edgar" / (PAGES[key][0] + ".jpg")


def task_of(key):
    meta = g.page_meta(real(key))
    return {"slide": str(real(key).relative_to(g.CORPUS)), "bank": meta.get("bank") or "",
            "accession": PAGES[key][0].split("/")[0], "slide_type": meta.get("slide_type") or ""}


# --- transcription --------------------------------------------------------------------------------------------
PROMPT = """Read the image file real.jpg in the current directory. It is one page of an investment bank's board
book. Transcribe its content into ONE slide spec v2 JSON object so that our renderer can redraw the same page.

Copy, do not write: every label, number, unit, header and footnote exactly as printed; the same panels in the same
order; panels that sit side by side on the page get the same "row"; a narrow column of panels beside the main body
is a slide "side". Keep row labels as single strings even where the page wraps them. Do not add, drop, round or
recompute anything. Replace the bank's own name wherever it appears with "Kestrel Lane Advisory". Leave "receipts"
empty. Set deck.firm to "Kestrel Lane Advisory".

{schema}

Also allowed in spec v2 (use them where the page has that form):
- a table row "style": "ratio" (italic indented % rows); "subtotal" (bold, ruled); "highlight" (tinted).
- slide "side": {{"at": "left"|"right", "width": share of the content width, "panels": [...], "from"?: N}}.
- chart panels inside a tables slide (beside other panels a chart needs a "row"); every number a string:
  {{"kind": "bridge", "title", "steps": [{{"label","value","total"?: true}}], "format"?: "0"}}
  {{"kind": "columns", "title", "categories": [..], "series": [{{"name","values": [..]}}], "stacked"?: true, "format"?: "0.0x"}}
  {{"kind": "line", "title", "x": [..], "series": [{{"name","values": [..]}}], "format"?: "$0.00"}}
- {{"layout": "bars", "title", "subtitle", "format": "0.0x", "bars": [{{"value","group"}}],
   "lines": [{{"label","value","from","to"}}], "rows": [{{"label","cells": [one per bar]}}], "footnotes", "source"}}
  for a page that is one column chart of deals or peers with facts under each column.
- a football-field row may carry "comments": [str] with slide "columns": {{"method": "Methodology", "chart":
  "Implied value per share", "comments": "Comments"}} when the page has a comments column beside the bars.

Add three more top-level keys, next to "slides":
  "omitted": [one short phrase per element of the page that this spec could not express, e.g. "tornado chart",
              "logo row", "second header row"; [] if nothing was left out],
  "wrapped_labels": how many table row labels (first column) run onto two or more lines on the page (integer),
  "page_rows": how many table body rows the page shows in total (integer).
Reply with ONLY the JSON object."""


def _ask(key, prompt):
    with _lock:
        n = int((OUT / "calls.txt").read_text()) if (OUT / "calls.txt").exists() else 0
        if n >= BUDGET:
            raise RuntimeError("call budget spent")
        (OUT / "calls.txt").write_text(str(n + 1))
    return llm.ask(prompt, cwd=OUT / key, model=MODEL, tools="Read", timeout=900)


def shape_problems(spec):
    """spec.check with the spec's own numbers as facts: only the shape and ban rules can fire."""
    own = " ".join(sm._strings(spec.get("slides", [])))
    probs = [p for p in sm.check(dict(spec, receipts=[]), own) if "title longer" not in p]
    if spec.get("spec") != 2 or len(spec.get("slides") or []) != 1:
        probs.append('reply with "spec": 2 and exactly one slide')
    return probs


def transcribe(key):
    out = OUT / key
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy(real(key), out / "real.jpg")
    if (out / "spec.json").exists():
        return
    prompt = PROMPT.format(schema=sm.SCHEMA_V2)
    log = []
    for attempt in range(2):
        try:
            spec = llm.extract_json(_ask(key, prompt))
            probs = shape_problems(spec)
        except ValueError as e:
            spec, probs = {}, [f"not valid JSON: {e}"]
        log.append(probs)
        if not probs:
            break
        prompt = (PROMPT.format(schema=sm.SCHEMA_V2) + "\n\nYour previous reply broke these schema rules; fix them "
                  "without cutting content and reply with the full JSON:\n- " + "\n- ".join(probs[:20])
                  + "\n\nPrevious reply:\n" + json.dumps(spec)[:20000])
    (out / "transcribe.json").write_text(json.dumps({"attempts": log}, indent=1))
    if spec:
        (out / "spec.json").write_text(json.dumps(spec, indent=1))
    print(key, "attempts", len(log), "problems", log[-1][:3], flush=True)


def unverified(key):
    """Numbers in the spec that the page's stored text does not contain (to check by eye)."""
    spec = json.loads((OUT / key / "spec.json").read_text())
    known = sm._all_numbers(g.page_meta(real(key)).get("text") or "")
    seen = {}
    for t in sm._strings(spec.get("slides", [])):
        for v in sm.numbers_in(t):
            if v not in known:
                seen.setdefault(v, t)
    total = sum(len(sm.numbers_in(t)) for t in sm._strings(spec.get("slides", [])))
    return total, seen


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "transcribe":
        with ThreadPoolExecutor(5) as ex:
            list(ex.map(transcribe, args or list(PAGES)))
    elif cmd == "verify":
        for k in args or list(PAGES):
            if (OUT / k / "spec.json").exists():
                total, miss = unverified(k)
                print(k, f"{total} numbers, {len(miss)} not in the stored text:", list(miss.items())[:12])
