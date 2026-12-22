"""Swarm D: the renderer-ceiling oracles with the bank forms added (badges, callout, cross-reference marks, sub-bullets)
plus three new hand-written oracles for the new chart forms, each in its bank's house style, measured against the real
page (docs/research/2026-12-23-swarm-d-renderer.md). No model calls.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/swarm_d.py OUTDIR --corpus <checkout>/corpus
"""
import copy
import json
import sys
from pathlib import Path

import renderer_ceiling as rc
from firm_memory import render_pptx as rp
from firm_memory.fidelity import heading, heading_match, measure

_r = rc._rows


def ms9():
    _, sl = rc.v2("MS9")
    for r, b in zip(sl["groups"][0]["rows"] + sl["groups"][1]["rows"], "ABC1234"):
        r["badge"] = b
    sl["groups"][1]["rows"][3]["callout"] = ("Each 100 bps change of EBITDA margin in the terminal year impacts the "
                                             "value per share shown by ~$0.67")
    return sl


def gs6():
    _, sl = rc.v2("GS6")
    return dict(sl, badge="A")


def ms19():
    _, sl = rc.v2("MS19")
    sl["badge"] = "2"
    sl["panels"][0]["rows"] = [
        {"cells": ["An evaluation of select precedent transactions have exhibited:"]},
        {"cells": ["Unaffected share price premiums of 40% (median) and 54% (average)"], "level": 2},
        {"cells": ["Of note, these are for control transactions"], "level": 2},
        {"cells": ["Controlling shareholder take-privates exhibit lower premiums of 33% (average) and 35% (median). "
                   "See table below"]},
        {"cells": [rc.MS19_COMMENT[2]]}]
    sl["panels"][3] = dict(sl["panels"][3], marks=[[0, 4], [0, 5]], mark_note="High / Low shown on p. 9")
    return sl


def citi14():
    """Wave 2 H: the bridge in a side column that starts under the build, beside the 2x2 grids, as on the bank's page."""
    sl = rc.v2("CITI14")[1]
    build, bridge, *grids = sl["panels"]
    for i, g in enumerate(grids):
        g["row"] = 2 + i // 2
    return dict(sl, panels=[build] + grids,
                side={"at": "right", "width": 0.3, "from": 2, "divider": True, "panels": [dict(bridge, row=1)]})


# --- new oracles: one per new form ------------------------------------------------------------------------------
GS5 = {"layout": "football_field",
       "title": "Summary of Illustrative & Preliminary Financial Analyses",
       "subtitle": "($ in millions, except per share data)",
       "columns": {"method": "Methodology", "chart": "Equity Value per Share", "comments": "Comments"},
       "axis": {"min": 9, "max": 30, "step": 1, "format": "$0.00"},
       "lines": [{"label": "Offer", "value": "16.50"}],
       "groups": [
           {"name": "Methodologies", "rows": [
               {"badge": "A", "label": "Discounted Cash Flow Analysis", "basis": "Management Projections",
                "low": "15.04", "high": "25.33",
                "comments": ["10-Year DCF discounted to 31-Dec-2025", "10.0% – 12.0% WACC",
                             "1.5% – 2.5% perpetuity growth rate", "Terminal D&A reflects 95% of capital expenditures"]},
               {"badge": "B", "label": "Present Value of Future Stock Price", "basis": "Management Projections",
                "low": "14.04", "high": "25.72", "comments": ["6.0x – 8.0x NTM EV / EBITDA", "Cost of equity: 12.2%"]},
               {"badge": "C", "label": "Precedent Transactions Analysis", "basis": "Precedent Healthcare Transactions",
                "low": "9.99", "high": "29.87",
                "comments": ["EBITDA range: 6.2x – 11.2x based on inpatient rehabilitation and long-term acute care "
                             "precedent transactions since 2009",
                             "LTM adjusted EBITDA of $493mm as of 31-Dec-2025 per Select Medical Management"]},
               {"badge": "D", "label": "Premia Paid Analysis", "basis": "Premium to Undisturbed Price of $14.01",
                "low": "15.69", "high": "24.80",
                "comments": ["U.S. healthcare M&A transactions from $1 – $5bn in enterprise value since 2020, cash-only",
                             "Undisturbed price of $14.01 as of 24-Nov-2025",
                             "12% - 77% premia to undisturbed price (represents minimum to maximum)"]}]},
           {"name": "For Reference", "reference": True, "rows": [
               {"label": "Public Market Perspectives", "basis": "52-Week High and Low", "low": "11.77", "high": "18.41",
                "comments": ["52-week low: 05-Aug-2025", "52-week high: 29-Apr-2025"]},
               {"label": "", "basis": "Forward Analyst Price Targets", "low": "16.00", "high": "20.00",
                "comments": ["Median: $17.00 per share", "Based on 5 analyst price targets"]}]}],
       "footnotes": [], "source": "Management Projections, Select Medical public filings, Market data as of 27-Feb-2026"}

GS8 = {"layout": "bars", "badge": "C",
       "title": "Select Inpatient Rehabilitation and Long-Term Acute Care Precedent Transactions",
       "subtitle": "($ in millions) | LTM EV / EBITDA", "format": "0.0x",
       "bars": [{"value": v, "group": "Rehabilitation"} for v in ("11.2", "9.8", "7.9", "7.7")]
       + [{"value": v, "group": "Long-Term Acute Care"} for v in ("8.2", "7.6", "6.7", "6.4", "6.2")],
       "lines": [{"label": "Rehab Median", "value": "8.9", "from": 0, "to": 3, "group": "Rehabilitation"},
                 {"label": "Combined Median", "value": "7.7", "from": 0, "to": 8, "emphasis": True},
                 {"label": "LTAC Median", "value": "6.7", "from": 4, "to": 8, "group": "Long-Term Acute Care"}],
       "rows": [{"label": "Acquirer", "cells": ["Kindred", "HealthSouth", "Genesis", "Kindred", "Humana / WCAS / TPG",
                                                "Select Medical", "Kindred", "Vibra", "RehabCare"]},
                {"label": "Target", "cells": ["Centerre Healthcare", "Reliant Health Partners (1)", "Revera",
                                              "RehabCare", "Kindred", "RHC", "Vista (2)", "Kindred (3)", "Triumph"]},
                {"label": "Announcement Date", "cells": ["12-Nov-14", "11-Jun-15", "15-Jun-15", "8-Feb-11",
                                                         "19-Dec-17", "21-Jun-10", "24-Aug-10", "25-Apr-13", "3-Nov-09"]},
                {"label": "Enterprise Value", "cells": ["$195", "$940", "$240", "$1,300", "$4,100", "$210", "$180",
                                                        "$166", "$575"]}],
       "footnotes": ["(1) Includes $730mm cash purchase price and $210mm assumed lease obligations. (2) Kindred purchased "
                     "5 long-term acute care hospitals from Vista. (3) Vibra purchased 14 long-term acute care hospitals, "
                     "1 inpatient rehab hospital, and 1 skilled nursing facility from Kindred."],
       "source": "Company filings and press releases"}

MS18_BULLETS = [
    "Range of multiples is anchored around Vail's trading multiples of 9.6x 2025 EBITDA (given Vail has many shared "
    "characteristics with Company), with applied multiples for Company reflecting a premium to Vail's trading levels "
    "given the superior growth profile potential",
    "Bottom end of the range also represents a premium to lease-heavy hospitality (7.5x on average), given Company's "
    "higher quality of earnings due to its membership fee income (largely recurring) and higher relative growth profile",
    "Top end of range represents a discount to asset-light hospitality (>16x) given the composition of MAR / HLT's "
    "revenue mix skewing more towards franchise / management fees with stable income and less operational and capital "
    "leverage",
    "Costco (>30x) remains aspirational peer (exhibiting materially larger scale, non-discretionary spending, and lower "
    "leverage than the Company)"]
MS18 = {"layout": "tables", "badge": "1", "title": "Comparable Companies Analysis",
        "subtitle": "Implied Valuation for the Company",
        "panels": [
            {"title": "", "kind": "bullets", "row": 1, "divider": True, "rows": [{"cells": [b]} for b in MS18_BULLETS]},
            {"title": "Comparable Companies Analysis ($MM, unless otherwise noted)", "kind": "table", "row": 1,
             "columns": ["", "Low", "Mid", "High", "Low", "Mid", "High"],
             "spanners": [{"label": "Consensus Forecasts 2025E", "from": 1, "to": 3},
                          {"label": "Budget & Projections 2025B", "from": 4, "to": 6}],
             "rows": _r(("Applied EBITDAx", "10.25x", "10.75x", "11.25x", "10.25x", "10.75x", "11.25x"), style="highlight")
             + _r(("EBITDA", "169", "169", "169", "206", "206", "206"))
             + _r(("Aggregate Value", "1,732", "1,817", "1,901", "2,114", "2,217", "2,320"), style="highlight")
             + _r(("(-) Net Debt (1)", "(884)", "(884)", "(884)", "(884)", "(884)", "(884)"),
                  ("(-) NCI", "(2)", "(2)", "(2)", "(2)", "(2)", "(2)"))
             + _r(("Equity Value", "845", "930", "1,014", "1,227", "1,330", "1,433"), style="highlight")
             + _r(("FDSO (MM) (2)", "198", "198", "198", "198", "198", "198"))
             + _r(("Implied Value per Share", "$4.27", "$4.69", "$5.12", "$6.19", "$6.71", "$7.23"), style="highlight"),
             "marks": [[7, 4], [7, 6]], "mark_note": "High / Low shown on p. 9"}],
        "footnotes": ["Notes: (1) Balance sheet as of 2Q'25. (2) Share count as of 8/8/2025 per management information; "
                      "FDSO includes 195.1MM common shares, 0.7MM RSUs, and 2.4MM SARs dilution per Management (2.3MM at "
                      "$4.00 strike price, 2.1MM at $5.00 strike price, 0.4MM at $6.05 strike price, 0.8MM at $12.46 "
                      "strike price)"],
        "source": "Public Filings, Budget, Projections"}


def _fallback(sl):
    """The closest page the renderer drew before these forms (for before/after)."""
    sl = copy.deepcopy(sl)
    sl.pop("badge", None)
    if sl["layout"] == "bars":
        n = len(sl["bars"])
        cols = [r["label"] for r in sl["rows"]] + ["LTM EV / EBITDA"]
        sl.update(layout="tables", panels=[{"title": "", "kind": "table", "columns": cols, "rows": [
            {"cells": [r["cells"][i] for r in sl["rows"]] + [sl["bars"][i]["value"] + "x"]} for i in range(n)]}])
    if sl.get("columns"):
        sl.pop("columns")
        for g in sl["groups"]:
            for r in g["rows"]:
                r.pop("badge", None)
                r["label"] = r["label"] or r["basis"]
                r.pop("comments", None)
    for p in sl.get("panels", []):
        for k in ("marks", "mark_note", "divider"):
            p.pop(k, None)
    return sl


GS_DIR = "edgar/0001104659-26-043531/tm2611660d2_ex99-cxiii/tm2611660d2_ex99-cxiii"
MS_DIR = "edgar/0001140361-25-035726/ny20055352x2_ex16-cii/ny20055352x2_ex16-ciislide"
RUNS = {  # key -> (real page, slide builder, profile)
    "MS9": (MS_DIR + "9.jpg", ms9, "morgan-stanley"),
    "GS6": (GS_DIR + "img006.jpg", gs6, "goldman-sachs"),
    "MS19": (MS_DIR + "19.jpg", ms19, "morgan-stanley"),
    "CITI14": ("edgar/0001193125-26-362085/d75151dex9916cxxv/g75151ex16cxxvp14g1.jpg", citi14, "citi"),
    "GS5-3col": (GS_DIR + "img005.jpg", lambda: copy.deepcopy(GS5), "goldman-sachs"),
    "GS8-bars": (GS_DIR + "img008.jpg", lambda: copy.deepcopy(GS8), "goldman-sachs"),
    "MS18-rationale": (MS_DIR + "18.jpg", lambda: copy.deepcopy(MS18), "morgan-stanley"),
}


def run(out: Path, before: bool):
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    for key, (page, build, style) in RUNS.items():
        real = rc.CORPUS / page
        size = rc.size_of(real)
        sl = build()
        row = {"real": {**measure(real), "heading": heading(real)}}
        for name, slide in (("before", _fallback(sl)), ("after", sl)) if before else (("after", sl),):
            pptx = out / f"{key}-{name}.pptx"
            try:
                rp.render({"spec": 2, "deck": rc.DECK, "slides": [slide]}, pptx, size, style=style)
                png = rp.to_png(pptx, out, width=size[0])[0]
                row[name] = {"png": str(png), **measure(png), "heading": heading(png), **heading_match(real, png)}
            except ValueError as e:
                row[name] = {"error": str(e)}
        res[key] = row
    return res


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--corpus" in args:
        i = args.index("--corpus")
        rc.CORPUS = Path(args[i + 1])
        del args[i:i + 2]
    out = Path(args[0])
    table = run(out, before=True)
    (out / "metrics.json").write_text(json.dumps(table, indent=1))
    for key, cols in table.items():
        print(key)
        for name, m in cols.items():
            if "error" in m:
                print(f"  {name:7} fails: {m['error'][:90]}")
                continue
            hm = f" h-ratio {m['height_ratio']:.2f} dtop {m['top_diff']:+.3f}" if m.get("height_ratio") is not None else ""
            print(f"  {name:7} dark {m['dark']:.3f} gap {m['gap']:.3f} ink {m['ink']:.3f}{hm}")
