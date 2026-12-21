"""Stress test for the native renderer (docs/research/2026-12-22-soho-native.md).

  uv run python scripts/render_stress.py run [N]           # failure rates, default vs opt-in settings
  uv run python scripts/render_stress.py golden [N] > F     # sha256 of each successful default render
  uv run python scripts/render_stress.py real CORPUS         # the same rates on every saved *spec*.json under CORPUS

Specs are synthetic but shaped like the H25 drafts: 1-14 football-field rows in 1-4 groups (one-row groups common),
long method names, n.a. endpoints, markers, alternative ranges, 0-4 reference lines, 0-6 notes; tables slides with
1-3 panels of up to 18 rows and 2-8 columns. Seeds are deterministic, so a spec is named by (kind, seed).
No model calls.
"""
import hashlib
import json
import random
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

from firm_memory import render_pptx

ASPECTS = [(1600, 900), (1024, 768)]
GROUPS = ["Valuation methodologies", "Reference only", "Trading", "Intrinsic", "Precedent premia",
          "Selected Precedent Transactions", "Discounted Cash Flow Analysis", "For reference only: trading range",
          "Comparable companies analysis (management case)", "LBO"]
LABELS = ["Comparable companies", "Precedent transactions", "Discounted cash flow", "Sum of the parts",
          "52-week trading range", "Analyst price targets", "Levered cash buyer analysis",
          "Premiums paid – all-cash take-privates", "DCF (perpetuity growth)", "LBO",
          "Selected public companies – 2026E EV / EBITDA", "Recent unaffected range"]
BASES = ["", "10.25x–11.25x 2025F EBITDA", "12.2%–13.5% WACC; 9.75x–10.75x exit multiple",
         "30%–60% premium to unaffected price of $4.91", "Low 6 Jul 2024; high 26 Aug 2024",
         "30%–60% premium informed by 16 precedent all-cash transactions and 10 take-privates",
         "20%–25% target IRR", "2.0%–3.0% perpetuity growth rate; 9.5%–10.5% discount rate"]
NOTES = ["(1) Market data as of 8 August 2025.",
         "(2) Bridge from equity value to aggregate value includes $887mm of net debt and non-controlling interest per the Q2 2025 balance sheet.",
         "(3) Share count as of 8 August 2025 including 19.5mm common shares, 0.7mm RSUs and 2.4mm SARs, diluted under the treasury stock method.",
         "Note: Applied range reflects professional judgment and experience.",
         "(4) Unaffected date of 18 December 2024, the last trading day before announcement of the Consortium proposal."]
COMPANIES = ["Vail Resorts", "Marriott", "Hilton", "Life Time", "Planet Fitness", "Extended Stay America",
             "Millennium & Copthorne Hotels", "Blackstone / Starwood", "KSL / Aspen Skiing Company", "Accor",
             "Kingdom Hotels / Colony Capital", "Wyndham International", "SBE Entertainment", "Playa Hotels"]
HEADS = ["Company", "Announced", "Target", "Acquiror", "Agg. Value ($mm)", "1-Day Prior", "Unaffected",
         "2025E AV / EBITDA", "2026E AV / EBITDA", "Implied Value per Share", "Premium Applied", "Statistic"]


def _v(x, dec=2):
    return f"{x:.{dec}f}"


def football_spec(seed: int) -> tuple[dict, tuple]:
    r = random.Random(seed)
    lo = r.choice([0, 2, 3, 5, 10, 20])
    span = r.choice([4, 6, 8, 10, 12, 20, 40])
    step = span / r.choice([4, 5, 8, 10])
    hi = lo + span
    n = r.randint(1, 14)
    sizes, left = [], n
    while left:
        k = min(left, r.choice([1, 1, 1, 1, 1, 1, 2, 2, 2, 3, 4, 5]))  # real H25 specs: 52 of 87 groups have one row
        sizes.append(k)
        left -= k
    sizes = sizes[:4] if len(sizes) <= 4 else sizes[:3] + [sum(sizes[3:])]

    def val():
        return lo + r.uniform(0.05, 0.95) * span

    groups = []
    for gi, k in enumerate(sizes):
        rows = []
        for _ in range(k):
            a, b = sorted((val(), val()))
            row = {"label": r.choice(LABELS), "basis": r.choice(BASES), "low": _v(a), "high": _v(b)}
            if r.random() < 0.015:  # real H25 specs: 2 of 147 rows
                row[r.choice(["low", "high"])] = "n.a."
            if r.random() < 0.25:
                row["markers"] = [{"label": r.choice(["Midpoint", "Average", "1M VWAP"]), "value": _v((a + b) / 2)}]
            if r.random() < 0.2:
                c, d = sorted((val(), val()))
                row["alt"] = {"label": r.choice(["Street case", "Adj. unaffected", "17.5% margin"]), "low": _v(c), "high": _v(d)}
            rows.append(row)
        groups.append({"name": r.choice(GROUPS), "reference": gi == len(sizes) - 1 and r.random() < 0.4, "rows": rows})
    lines = [{"label": lab, "value": _v(val()), **({"emphasis": True} if lab == "Offer price" else {})}
             for lab in r.sample(["Unaffected price", "Offer price", "1M VWAP", "52-week high"], r.randint(0, 4))]
    if lines and r.random() < 0.03:
        lines[0]["value"] = "n.a."
    sl = {"layout": "football_field", "title": "Summary of valuation analyses",
          "subtitle": r.choice(["Implied value per share ($)", "Value per share; balance sheet data as of Q2 2025"]),
          "axis": {"min": lo, "max": hi, "step": step, "format": "$0.00"}, "lines": lines, "groups": groups,
          "footnotes": r.sample(NOTES, r.randint(2, 5)), "source": "Proxy statement; company filings."}
    return {"spec": 1, "deck": {"company": "Acme", "firm": "Kestrel Lane Advisory"}, "slides": [sl]}, r.choice(ASPECTS)


def _cell(r, head, j):
    if j == 0 or head in ("Target", "Acquiror", "Company", "Statistic"):
        return r.choice(COMPANIES)
    if head == "Announced":
        return r.choice(["10-Feb-25", "Mar 2021", "14-Dec-18"])
    return r.choice([f"{r.randint(1, 150)}%", f"{r.uniform(5, 20):.1f}x", f"{r.randint(100, 30000):,}",
                     f"${r.uniform(3, 12):.2f} – ${r.uniform(3, 12):.2f}", "n.a."])


def tables_spec(seed: int) -> tuple[dict, tuple]:
    r = random.Random(10_000_000 + seed)
    panels = []
    for _ in range(r.choice([1, 2, 2, 3, 3])):
        if r.random() < 0.25:
            panels.append({"title": "Key terms", "kind": "labelled", "rows": [
                {"cells": [r.choice(["Offer price", "Equity value", "Consideration", "Premium to unaffected"]),
                           r.choice(["$9.00 per share in cash", "$1,784mm on 198.2mm diluted shares",
                                     "83% to the unaffected price of $4.91 on 18 December 2024"])]}
                for _ in range(r.randint(2, 8))]})
            continue
        cols = r.sample(HEADS, r.randint(2, 8))
        rows = [{"cells": [_cell(r, h, j) for j, h in enumerate(cols)]} for _ in range(r.randint(1, 18))]
        if len(rows) > 3 and r.random() < 0.5:
            rows[-1]["style"] = "subtotal"
        panels.append({"title": r.choice(["Premiums paid", "Selected transactions", "Implied value per share",
                                          "Selected public companies ($ in millions)"]), "kind": "table",
                       "columns": cols, "rows": rows})
    sl = {"layout": "tables", "title": "Precedent transactions and premiums paid", "subtitle": "Implied value per share ($)",
          "panels": panels, "footnotes": r.sample(NOTES, r.randint(0, 4)), "source": "Proxy statement."}
    return {"spec": 1, "deck": {"company": "Acme", "firm": "Kestrel Lane Advisory"}, "slides": [sl]}, r.choice(ASPECTS)


KINDS = {"football": football_spec, "tables": tables_spec}
SETTINGS = {"default": {}, "horizontal_bands": {"horizontal_bands": True}, "column_fallback": {"column_fallback": True},
            "both": {"horizontal_bands": True, "column_fallback": True}}


def attempt(spec, size, **kw) -> tuple[str, str]:
    """('ok', digest of the package) or ('error', 'ExceptionType: first words of the message')."""
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "x.pptx"
        try:
            render_pptx.render(spec, out, size=size, **kw)
        except Exception as e:  # the point is to count every failure, crashes included
            msg = str(e).split(":")[0] if "does not fit" not in str(e) else str(e).split("(")[0].split("'")[0] + "... does not fit"
            return "error", f"{type(e).__name__}: {msg[:70]}"
        return "ok", digest(out)


def digest(pptx: Path) -> str:
    """sha256 over every part's name and uncompressed bytes, so zlib versions cannot change it."""
    h = hashlib.sha256()
    with zipfile.ZipFile(pptx) as z:
        for name in sorted(z.namelist()):
            h.update(name.encode() + b"\0" + z.read(name) + b"\0")
    return h.hexdigest()


def run(n: int) -> dict:
    import inspect
    accepted = inspect.signature(render_pptx.render).parameters
    report = {}
    for kind, make in KINDS.items():
        for name, kw in SETTINGS.items():
            if not all(k in accepted for k in kw):
                continue
            fails, by_aspect = Counter(), Counter()
            for seed in range(n):
                spec, size = make(seed)
                status, info = attempt(spec, size, **kw)
                if status == "error":
                    fails[info] += 1
                    by_aspect["16:9" if size == (1600, 900) else "4:3"] += 1
            report[f"{kind}/{name}"] = {"n": n, "failed": sum(fails.values()), "by_aspect": dict(by_aspect),
                                        "reasons": dict(fails.most_common())}
    return report


def real(root: Path) -> dict:
    """Saved model specs (bench runs, decks), each rendered whole at 16:9 as the H25 route does."""
    import inspect
    accepted = inspect.signature(render_pptx.render).parameters
    specs = []
    for f in sorted(Path(root).rglob("*spec*.json")):
        try:
            s = json.loads(f.read_text())
        except (ValueError, UnicodeDecodeError):
            continue
        if isinstance(s, dict) and s.get("slides"):
            specs.append(s)
    report = {}
    for name, kw in SETTINGS.items():
        if not all(k in accepted for k in kw):
            continue
        tally = Counter()
        for s in specs:
            lay = "football" if any(sl.get("layout") == "football_field" for sl in s["slides"]) else "tables"
            status, info = attempt(s, (1600, 900), **kw)
            tally[(lay, "n")] += 1
            if status == "error":
                tally[(lay, info)] += 1
        report[name] = {f"{a}: {b}": v for (a, b), v in sorted(tally.items())}
    return report


def golden(n: int) -> dict:
    out = {}
    for kind, make in KINDS.items():
        for seed in range(n):
            status, info = attempt(*make(seed))
            out[f"{kind}/{seed}"] = info if status == "ok" else None
    return out


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "real":
        print(json.dumps(real(Path(sys.argv[2])), indent=1))
    else:
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 400
        print(json.dumps(run(n) if cmd == "run" else golden(n), indent=1))
