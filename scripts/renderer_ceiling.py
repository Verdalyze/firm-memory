"""Renderer ceiling: hand-written oracle specs for four set-R pages, rendered at each page's shape and measured
against the real page and the model candidates (docs/research/2026-12-22-renderer-ceiling.md). No model calls.

    env -u VIRTUAL_ENV uv run python scripts/renderer_ceiling.py [OUTDIR]
"""
import copy
import json
import sys
from pathlib import Path

from firm_memory import render_pptx as rp
from firm_memory.fidelity import measure
from _workspace import WORKSPACE

CORPUS = Path("corpus")
RUNS = {"model-native": CORPUS / "bench/runs/claude-sonnet-5-5-xbank-v3b-native-20261222002050",
        "model-html": CORPUS / "bench/runs/claude-sonnet-5-5-xbank-v3b-20261221235209"}
DECK = {"company": "", "firm": "Kestrel Lane Advisory", "date": "", "status": ""}


def _rows(*rows, style=None):
    return [{"cells": list(r), **({"style": style} if style else {})} for r in rows]


# --- MS9: Morgan Stanley, Soho House, summary of valuation analyses (football field + implied-metrics strip) ---
MS9 = {"layout": "football_field",
       "title": "Summary of Valuation Analyses and Reference Statistics",
       "subtitle": "Value Per Share, Balance Sheet Data as of Q2 '25",
       "axis": {"min": 3, "max": 11, "step": 1, "format": "$0.00"},
       "lines": [{"label": "Unaffected Share Price", "value": "4.91"},
                 {"label": "Adj. Unaffected Share Price", "value": "5.16"},
                 {"label": "1M Unaffected VWAP", "value": "4.92"},
                 {"label": "Offer Price", "value": "9.00", "emphasis": True}],
       "groups": [
           {"name": "Reference Statistics", "reference": True, "rows": [
               {"label": "Recent Unaffected Range (2)(3)",
                "basis": "Recent Unaff. Low: $4.55 (8/7/24); High: $6.33 (8/28/24); 1M Unaff. VWAP: $4.92",
                "low": "4.55", "high": "6.33", "markers": [{"label": "1M VWAP", "value": "4.92"}]},
               {"label": "Analyst Price Target (3)", "basis": "Analyst Average (Unaffected): $7.17",
                "low": "5.50", "high": "9.00", "markers": [{"label": "Average", "value": "7.17"}]},
               {"label": "Levered Cash Buyer Analysis",
                "basis": "Target IRR of 20%–25%; exit EBITDA multiple range of 9.75x–10.75x",
                "low": "7.37", "high": "9.65",
                "alt": {"label": "17.5% exit margin at 22.5% IRR (6)", "low": "6.27", "high": "7.03"}}]},
           {"name": "Valuation Methodologies", "rows": [
               {"label": "Comparable Companies Analysis", "basis": "2025F EBITDA multiple range of 10.25x–11.25x",
                "low": "6.19", "high": "7.23",
                "alt": {"label": "2025E consensus, for reference", "low": "4.27", "high": "5.12"}},
               {"label": "Precedent Transaction Analysis",
                "basis": "Premium range of 30%–60% to Unaffected Share Price",
                "low": "6.38", "high": "7.86",
                "alt": {"label": "30%–60% to Adjusted Unaffected", "low": "6.71", "high": "8.26"}},
               {"label": "Sum of the Parts Analysis (Multiples-Based)",
                "basis": "Segment-by-segment valuation on 2025F EBITDA multiple (per 6+6 Forecast)",
                "low": "5.77", "high": "7.85"},
               {"label": "Discounted Cash Flow Analysis",
                "basis": "CAPM-based WACC of 12.2%–13.5%; exit multiple of 9.75x–10.75x; terminal margin 17.8% (6)",
                "low": "8.64", "high": "10.30"}]}],
       "footnotes": [
           "Notes: (1) Bridge from equity value to aggregate value includes $887MM of net debt and non-controlling interest per 2Q'25 balance sheet per Management. (2) Period between announcement of dissolution of initial Special Committee (5/31/2024) and the assumed unaffected date (12/18/2024).",
           "(3) Unaffected date as of December 18, 2024 (immediately prior to announcement of Consortium offer). (4) Share count as of 8/8/2025 per management incl. 195.1MM common shares, 0.7MM RSUs, and 2.4MM SARs dilution per Management (2.3MM at $4.00 strike price, 2.1MM at $5.00 strike price, 0.4MM at $6.05 strike price, 0.8MM at $12.46 strike price).",
           "(5) Based on 2Q'2025A LTM EBITDA of $174MM per public company filings, and 2025F EBITDA of $206MM per 6+6 forecast. (6) 17.5% Stabilized EBITDA margin per Management."],
       "source": "Broker Estimates, Capital IQ, Budget, Projections, Public Filings"}
MS9_STRIP = {"header": "Share Price", "values": [str(v) for v in range(3, 12)], "rows": [
    {"label": "Prem. to Unaffected Share Price",
     "cells": ["(39%)", "(19%)", "2%", "22%", "43%", "63%", "83%", "104%", "124%"]},
    {"label": "Prem. to Adj. Unaffected Share Price",
     "cells": ["(42%)", "(23%)", "(3%)", "16%", "36%", "55%", "74%", "94%", "113%"]},
    {"label": "Equity Value ($Bn) (4)", "cells": ["0.6", "0.8", "1.0", "1.2", "1.4", "1.6", "1.8", "2.0", "2.2"],
     "style": "highlight"},
    {"label": "Aggregate Value ($Bn) (1)", "cells": ["1.5", "1.7", "1.9", "2.1", "2.3", "2.5", "2.7", "2.9", "3.1"],
     "style": "highlight"},
    {"label": "2Q'25A LTM EBITDA Multiple (5)",
     "cells": ["8.5x", "9.6x", "10.8x", "11.9x", "13.1x", "14.2x", "15.4x", "16.5x", "17.7x"]},
    {"label": "2025F EBITDA Multiple (5)",
     "cells": ["7.1x", "8.1x", "9.1x", "10.0x", "11.0x", "12.0x", "12.9x", "13.9x", "14.9x"]}]}

# --- GS6: Goldman Sachs, Select Medical, DCF build + three WACC x growth sensitivity grids -------------------
_Y = [f"{y}E" for y in range(2026, 2036)]
GS6_BUILD = [
    ("Total Revenue", "$5,722 $6,007 $6,312 $6,602 $6,916 $7,209 $7,475 $7,710 $7,908 $8,066 $8,066", "highlight"),
    ("% Growth", "_ 5.0% 5.1% 4.6% 4.8% 4.2% 3.7% 3.1% 2.6% 2.0% _", None),
    ("Adj. EBITDA", "$531 $597 $664 $730 $801 $828 $848 $863 $871 $876 $876", "highlight"),
    ("% Margin", "9.3% 9.9% 10.5% 11.1% 11.6% 11.5% 11.4% 11.2% 11.0% 10.9% 10.9%", None),
    ("(-) Stock-Based Compensation", "(21) (23) (25) (28) (31) (31) (31) (31) (31) (31) (31)", None),
    ("EBITDA", "$510 $574 $639 $702 $770 $797 $818 $832 $840 $845 $845", "highlight"),
    ("% Margin", "8.9% 9.6% 10.1% 10.6% 11.1% 11.1% 10.9% 10.8% 10.6% 10.5% 10.5%", None),
    ("(-) Depreciation & Amortization", "(146) (150) (150) (150) (150) (150) (150) (150) (150) (150) (166)", None),
    ("% of Revenue", "2.6% 2.5% 2.4% 2.3% 2.2% 2.1% 2.0% 2.0% 1.9% 1.9% 2.1%", None),
    ("EBIT", "$363 $423 $489 $551 $620 $646 $667 $682 $689 $694 $678", "highlight"),
    ("% Margin", "6.4% 7.0% 7.7% 8.4% 9.0% 9.0% 8.9% 8.8% 8.7% 8.6% 8.4%", None),
    ("(-) Taxes", "(76) (89) (103) (116) (130) (136) (140) (143) (145) (146) (142)", None),
    ("% Tax Rate", " ".join(["21%"] * 11), None),
    ("NOPAT", "$287 $334 $386 $436 $489 $511 $527 $539 $545 $548 $536", "highlight"),
    ("% Margin", "5.0% 5.6% 6.1% 6.6% 7.1% 7.1% 7.1% 7.0% 6.9% 6.8% 6.6%", None),
    ("(+) Distributions from Unconsolidated Subsidiaries", "55 58 59 61 63 66 68 70 72 73 73", None),
    ("(-) Distribution to and Purchases of NCI", "(78) (81) (83) (86) (88) (92) (95) (98) (101) (103) (103)", None),
    ("(+) Depreciation and Amortization", "146 150 150 150 150 150 150 150 150 150 166", None),
    ("(-) Change in NWC", "(15) (19) (25) (27) (28) (26) (23) (21) (17) (14) (14)", None),
    ("(-) Capital Expenditures", "(237) (175) (175) (175) (175) (175) (175) (175) (175) (175) (175)", None),
    ("Unlevered Free Cash Flow", "$157 $268 $313 $360 $412 $434 $452 $465 $474 $480 $484", "subtotal")]
GS6_GRIDS = [("Implied Equity Value per Share", [["$22.60", "$23.88", "$25.33"], ["$18.42", "$19.36", "$20.41"],
                                                  ["$15.04", "$15.75", "$16.54"]]),
             ("Implied Terminal NTM EBITDA Multiple", [["6.8x", "7.2x", "7.8x"], ["6.1x", "6.5x", "6.9x"],
                                                        ["5.5x", "5.8x", "6.2x"]]),
             ("Implied Terminal Value as % of EV", [["50.5%", "52.2%", "53.9%"], ["46.7%", "48.2%", "49.8%"],
                                                     ["43.2%", "44.6%", "46.0%"]])]
GS6_WACC, GS6_G = ["10.0%", "11.0%", "12.0%"], ["1.5%", "2.0%", "2.5%"]


def _build_rows(build):
    return [{"cells": [label] + ["" if c == "_" else c for c in vals.split()], **({"style": st} if st else {})}
            for label, vals, st in build]


GS6_TABLE = {"title": "", "kind": "table", "columns": ["$ in millions"] + _Y + ["Terminal Value"],
             "rows": _build_rows(GS6_BUILD)}
GS6 = {"layout": "tables", "title": "Discounted Cash Flow Analysis",
       "subtitle": "($ in millions, except per share data) | Valuation as of 31-Dec-2025",
       "panels": [GS6_TABLE,
                  {"title": "Implied Equity Value per Share | Implied Terminal NTM EBITDA Multiple | "
                            "Implied Terminal Value as % of EV (WACC down, perpetuity growth rate across)",
                   "kind": "table", "columns": ["WACC"] + GS6_G * 3,
                   "rows": [{"cells": [w] + sum((g[1][i] for g in GS6_GRIDS), [])} for i, w in enumerate(GS6_WACC)]}],
       "footnotes": ["Note: Cash flows are discounted to 31-Dec-2025 using mid-year convention. (1) Assumes D&A is "
                     "equal to 95% of capex in terminal year."],
       "source": "Management Projections"}

# --- MS19: Morgan Stanley, Soho House, precedent transactions (deal table + take-privates + implied range) ------
MS19_DEALS = [
    ("10-Feb-25", "Playa Hotels", "Hyatt Hotels", "2,595", "4%", "40%"),
    ("15-Mar-21", "Extended Stay America", "Blackstone / Starwood", "6,385", "21%", "21%"),
    ("22-Jul-19", "Peak Resorts", "Vail Resorts", "401", "116%", "116%"),
    ("7-Jun-19", "Millennium & Copthorne Hotels", "City Developments", "2,840", "37%", "51%"),
    ("14-Dec-18", "Belmond", "LVMH", "3,176", "42%", "124%"),
    ("12-Oct-17", "Mantra Hotels", "Accor", "1,200", "23%", "23%"),
    ("10-Jul-17", "ClubCorp Holdings", "Apollo", "2,169", "31%", "31%"),
    ("10-Apr-17", "Intrawest Resorts", "KSL / Aspen Skiing Company", "1,355", "(6%)", "40%"),
    ("9-May-16", "Morgans Hotel Group", "SBE Entertainment", "710", "18%", "69%"),
    ("16-Mar-15", "Life Time Fitness", "Leonard Green / TPG", "4,005", "7%", "73%"),
    ("20-Apr-12", "Great Wolf Resorts", "Apollo", "659", "6%", "87%"),
    ("3-Jul-07", "Hilton Hotels", "Blackstone", "26,500", "40%", "40%"),
    ("30-Jan-06", "Fairmont Hotels & Resorts", "Kingdom Hotels / Colony Capital", "3,900", "3%", "28%"),
    ("9-Nov-05", "LaQuinta Corp.", "Blackstone", "3,400", "37%", "37%"),
    ("14-Jun-05", "Wyndham International", "Blackstone", "3,240", "19%", "60%"),
    ("5-Mar-04", "Extended Stay America Inc.", "Blackstone", "3,100", "24%", "24%")]
MS19 = {"layout": "tables", "title": "Precedent Transactions Analysis",
        "subtitle": "Select Cash-Only Public M&A Transactions in Relevant Industries",
        "panels": [
            {"title": "Premiums Paid in Precedent Transactions In Relevant Industries ($MM unless otherwise noted; "
                      "Controlling Stake, Cash Only Transactions (2))", "kind": "table",
             "columns": ["Announcement Date", "Target", "Acquiror", "Agg. Value", "Premium Paid: 1-Day Prior",
                         "Premium Paid: Unaffected"],
             "align": ["left", "left", "left", "right", "right", "right"],
             "rows": _rows(*MS19_DEALS) + _rows(("Bottom Quartile", "", "", "", "7%", "30%"),
                                                 ("Average", "", "", "", "26%", "54%"),
                                                 ("Median", "", "", "", "22%", "40%"),
                                                 ("Top Quartile", "", "", "", "37%", "70%"), style="subtotal")},
            {"title": "Precedent Controlling Shareholder Take-Privates (1)", "kind": "table",
             "columns": ["", "Premium Paid: 1-Day Prior", "Premium Paid: Unaffected"],
             "rows": _rows(("Bottom Quartile", "6%", "17%"), ("Average", "12%", "33%"), ("Median", "8%", "35%"),
                           ("Top Quartile", "24%", "60%"), style="subtotal")},
            {"title": "Precedent Transactions Analysis ($ per Share, unless otherwise noted)", "kind": "table",
             "columns": ["", "Share Price", "Applied Premium: Low", "Applied Premium: High", "Implied Share Price: Low",
                         "Implied Share Price: High"],
             "rows": _rows(("Unaffected Share Price", "$4.91", "30%", "60%", "$6.38", "$7.86"),
                           ("Adj. Unaffected Share Price", "$5.16", "30%", "60%", "$6.71", "$8.26"))}],
        "footnotes": ["Notes: (1) Based on 10 precedent all-cash controlling shareholder take-privates for U.S.-listed "
                      "companies. (2) Transactions paid for in foreign currency are converted to $USD using the "
                      "exchange ratio on the date of announcement."],
        "source": "Company filings, Press Releases, Capital IQ, Refinitiv, Data Point"}
MS19_COMMENT = [
    "An evaluation of select precedent transactions have exhibited unaffected share price premiums of 40% (median) "
    "and 54% (average). Of note, these are for control transactions.",
    "Controlling shareholder take-privates exhibit lower premiums of 33% (average) and 35% (median). See table below.",
    "Based on a survey of all-cash transactions, controlling shareholder take-privates, and precedent take-privates "
    "in similar industries, an applied premium range of 30%–60% is applied to Company's Unaffected Share Price to "
    "derive an implied share price of $6.38–$7.86."]

# --- CITI14: Citi, Ulysses (Class A), DCF build + four sensitivity grids + firm-value bridge -----------------
CITI14_BUILD = [
    ("Net Sales", "$1,123 $1,541 $1,609 $1,673 $1,770 $1,803 $1,803", "highlight"),
    ("% Growth", "-- 1.8% 4.4% 4.0% 5.8% 1.8% _", None),
    ("% Growth (based on 52-week year)", "-- 3.8% 4.4% 4.0% 3.8% 3.8% _", None),
    ("Adj. EBITDA", "$180 $246 $263 $283 $310 $325 $325", "highlight"),
    ("% Margin", "16.1% 16.0% 16.3% 16.9% 17.5% 18.1% _", None),
    ("(-) Depreciation & Amortization", "(81) (107) (104) (104) (102) (102) (58)", None),
    ("(-) Share Based Compensation", "(14) (17) (17) (17) (17) (17) (17)", None),
    ("(+) Proceeds from Asset Sales", "25 -- -- -- -- -- --", None),
    ("(-) Total Restructuring and Transformation", "(31) (25) (15) (15) (15) (15) --", None),
    ("Cash EBIT", "$80 $97 $126 $147 $175 $191 $250", "highlight"),
    ("% Margin", "7.1% 6.3% 7.9% 8.8% 9.9% 10.6% _", None),
    ("(-) Taxes", "(8) (25) (33) (38) (45) (49) (65)", None),
    ("% Tax Rate", "10.0% 25.9% 25.9% 25.9% 25.9% 25.9% 25.9%", None),
    ("NOPAT", "$72 $72 $94 $109 $130 $141 $185", "highlight"),
    ("(+) Depreciation & Amortization", "81 107 104 104 102 102 58", None),
    ("(-) PP&E Capex", "(47) (42) (48) (50) (52) (52) (52)", None),
    ("(-) Cloud Capex", "(15) (11) (9) (8) (6) (6) (6)", None),
    ("(-) Change in NWC", "(30) (8) (8) (8) (8) (9) (5)", None),
    ("Unlevered Free Cash Flow to Operating Business", "$61 $118 $133 $146 $166 $177 $181", "highlight"),
    ("Ownership % (Fully Diluted) - Class A (3)", " ".join(["62.4%"] * 7), None),
    ("Unlevered Free Cash Flow to C-Corp (Class A)", "$38 $73 $83 $91 $103 $110 $113", "subtotal")]
CITI14_GRIDS = [("Firm Value of C-Corp (Class A) ($mm)", [["$1,598", "$1,707", "$1,836"], ["1,521", "1,618", "1,732"],
                                                         ["1,450", "1,538", "1,640"]]),
                ("Implied Terminal EBITDA Multiple", [["9.2x", "10.0x", "11.0x"], ["8.8", "9.5", "10.4"],
                                                      ["8.4", "9.1", "9.9"]]),
                ("Implied Equity Value per Share (4)", [["$12.19", "$13.38", "$14.79"], ["11.35", "12.41", "13.66"],
                                                        ["10.59", "11.54", "12.65"]]),
                ("Implied 2026E EBITDA Multiple", [["11.1x", "11.8x", "12.7x"], ["10.5", "11.2", "12.0"],
                                                   ["10.0", "10.6", "11.4"]])]
CITI14_WACC, CITI14_G = ["7.9%", "8.2%", "8.5%"], ["1.5%", "2.0%", "2.5%"]
CITI14_BRIDGE = [("Firm Value of C-Corp (Class A) (at midpoint)", "$1,618", None),
                 ("(-) Debt as of 3/29/2026 (Pro Rata @ 62.4% - Class A)", "(537)", None),
                 ("(+) Cash as of 3/29/2026 (Pro Rata @ 62.4% - Class A)", "46", None),
                 ("(+) NPV of NOLs (4) (100% to Class A)", "13", None),
                 ("Equity Value of C-Corp (Class A)", "$1,140", "subtotal"),
                 ("Common Shares Outstanding (mm) - Class A", "88.6", None),
                 ("(+) Options (TSM) (mm)", "--", None),
                 ("(+) RSUs / PSUs (mm)", "3.2", None),
                 ("Fully Diluted Shares Outstanding (mm) - Class A", "91.8", "subtotal"),
                 ("Equity Value Per Share - Class A Shareholders", "$12.41", "highlight")]
CITI14 = {"layout": "tables", "title": "Ulysses Discounted Cash Flow Analysis Attributable to Class A Shareholders",
          "subtitle": "For the Fiscal Year Ending Last Sunday Closest to December 31 ($ in millions)",
          "panels": [
              {"title": "", "kind": "table",
               "columns": ["($ in millions)", "Q2-Q4 2026AOP", "2027E", "2028E", "2029E", "2030E", "2031E",
                           "Terminal Year (1)"],
               "rows": _build_rows(CITI14_BUILD)},
              {"title": "Sensitivity Analysis: Firm Value ($mm) | Implied Terminal EBITDA Multiple; Equity Value per "
                        "Share | Implied 2026E EBITDA Multiple", "kind": "table",
               "columns": ["WACC"] + CITI14_G * 2,
               "rows": [{"cells": [w] + CITI14_GRIDS[0][1][i] + CITI14_GRIDS[1][1][i]} for i, w in enumerate(CITI14_WACC)]
               + [{"cells": [w] + CITI14_GRIDS[2][1][i] + CITI14_GRIDS[3][1][i]} for i, w in enumerate(CITI14_WACC)]},
              {"title": "Firm Value Adjustments", "kind": "table", "columns": ["", ""],
               "rows": [{"cells": [a, b], **({"style": s} if s else {})} for a, b, s in CITI14_BRIDGE]}],
          "footnotes": [
              "Note: Valuation date as of 3/29/2026. Ulysses fiscal year ends the last Sunday closest to December 31. "
              "Mid-year discount method for cashflows. Assumes Class A fully diluted ownership of 62.4%. (1) Terminal "
              "change in net working capital assumed to be proportionate to midpoint of PGR of 2.0% based on 3.8% net "
              "sales growth in final year. (2) Terminal change in NWC based on midpoint of implied perpetuity growth rate.",
              "(3) Includes 88.6mm Class A shares outstanding and 1.67mm RSUs and 1.53mm PSUs; excludes 55.3mm Class V "
              "shares outstanding and OTM options from numerator. (4) Includes NOLs carryforwards of $93mm as of "
              "December 28, 2025, assumed utilized against EBIT and discounted at 8.2% (midpoint of illustrative WACC range)."],
          "source": "Ulysses Forecasts, public filings, FactSet. Market data as of July 17, 2026."}

PAGES = {
    "MS9": ("0001140361-25-035726-ny20055352x2_ex16-ciislide9", MS9),
    "GS6": ("0001104659-26-043531-tm2611660d2_ex99-cxiiiimg006", GS6),
    "MS19": ("0001140361-25-035726-ny20055352x2_ex16-ciislide19", MS19),
    "CITI14": ("0001193125-26-362085-g75151ex16cxxvp14g1", CITI14),
}


def page_path(tid):
    return CORPUS / json.loads((CORPUS / "bench/tasks" / f"{tid}.json").read_text())["slide"]


def size_of(img):
    import subprocess
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(img)], capture_output=True,
                         text=True, check=True).stdout.split()
    return int(out[-3]), int(out[-1])


def v2(key):
    """Spec v2 oracle: the same content, plus what v1 cannot express."""
    tid, sl = PAGES[key]
    sl = copy.deepcopy(sl)
    if key == "MS9":
        sl["strip"] = MS9_STRIP
    if key == "GS6":
        sl["panels"] = [dict(GS6_TABLE, spanners=[{"label": "Management Projections", "from": 1, "to": 10}])] + [
            {"title": t, "kind": "grid", "row_header": "WACC", "col_header": "Perpetuity Growth Rate",
             "columns": GS6_G, "rows": [{"label": w, "cells": c} for w, c in zip(GS6_WACC, cells)], "row": 2}
            for t, cells in GS6_GRIDS]
    if key == "MS19":
        deal, tp, imp = sl["panels"]
        deal = dict(deal, title="Premiums Paid in Precedent Transactions In Relevant Industries ($MM unless otherwise "
                    "noted; Controlling Stake, Cash Only Transactions (2))",
                    columns=["Announcement Date", "Target", "Acquiror", "Agg. Value", "1-Day Prior", "Unaffected"],
                    spanners=[{"label": "Premium Paid", "from": 4, "to": 5}])
        tp = dict(tp, columns=["", "1-Day Prior", "Unaffected"], spanners=[{"label": "Premium Paid", "from": 1, "to": 2}])
        imp = dict(imp, columns=["", "Share Price", "Low", "High", "Low", "High"],
                   spanners=[{"label": "Applied Premium Range", "from": 2, "to": 3},
                             {"label": "Implied Share Price", "from": 4, "to": 5}])
        sl["panels"] = [{"title": "", "kind": "bullets", "rows": [{"cells": [b]} for b in MS19_COMMENT], "row": 1},
                        dict(deal, row=1), dict(tp, row=2), dict(imp, row=2)]
    if key == "CITI14":
        build, _, bridge = sl["panels"]
        build = dict(build, spanners=[{"label": "For the Fiscal Year Ending Last Sunday Closest to December 31",
                                       "from": 1, "to": 6}])
        grids = [{"title": t, "kind": "grid", "row_header": "WACC", "col_header": "Perpetuity Growth Rate",
                  "columns": CITI14_G, "rows": [{"label": w, "cells": c} for w, c in zip(CITI14_WACC, cells)],
                  "row": 2} for t, cells in CITI14_GRIDS]
        # the bank puts the bridge right of a 2x2 grid block; v2 rows cannot span, so the bridge sits by the build
        sl["panels"] = [dict(build, row=1), dict(bridge, row=1)] + grids
    return tid, sl


def run(out: Path, version: int, **opts):
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    for key, (tid, sl) in PAGES.items():
        if version == 2:
            tid, sl = v2(key)
        real = page_path(tid)
        spec = {"spec": version, "deck": DECK, "slides": [sl]}
        (out / f"{key}-v{version}.spec.json").write_text(json.dumps(spec, indent=1))
        pptx = out / f"{key}-v{version}.pptx"
        try:
            size = size_of(real)
            rp.render(spec, pptx, size, **opts)
            png = rp.to_png(pptx, out, width=size[0])[0]  # same pixel width as the real page, so ink is comparable
            res[key] = {"png": str(png), **measure(png)}
        except ValueError as e:
            res[key] = {"error": str(e)}
    return res


def baseline():
    rows = {}
    for key, (tid, _) in PAGES.items():
        rows[key] = {"real": measure(page_path(tid))}
        for name, d in RUNS.items():
            for ext in (".png", ".jpg"):
                p = d / f"{tid}{ext}"
                if p.exists():
                    rows[key][name] = measure(p)
                    break
    return rows


def _fmt(m):
    if "error" in m:
        return "fails: " + m["error"][:60]
    l, t, r, b = m["bbox"]
    return f"ink {m['ink']:.3f} dark {m['dark']:.3f} gap {m['gap']:.2f} bands {m['bands']:>2} lower {m['lower']:.2f} bbox {l:.2f}-{r:.2f}x{t:.2f}-{b:.2f}"


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = Path(args[0] if args else str(WORKSPACE) + "/firm-memory-renderer-ceiling")
    table = baseline()
    for key, m in run(out / "v1", 1).items():
        table[key]["oracle-v1"] = m
    for key, m in run(out / "v1-optin", 1, horizontal_bands=True, column_fallback=True).items():
        table[key]["oracle-v1-optin"] = m
    if "--v2" in sys.argv:
        for key, m in run(out / "v2", 2).items():
            table[key]["oracle-v2"] = m
    (out / "metrics.json").write_text(json.dumps(table, indent=1))
    for key, cols in table.items():
        print(key)
        for name, m in cols.items():
            print(f"  {name:16} {_fmt(m)}")
