"""Wave 2, workstream I: one oracle per new chart form, transcribed by eye from a real corpus page, checked with
spec.check and rendered in two house styles (docs/research/2026-12-23-wave2-i-charts.md). No model calls.

    env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/wave2_i.py OUTDIR
"""
import json
import sys
from pathlib import Path

from firm_memory import render_pptx as rp
from firm_memory.spec import check

DECK = {"company": "Oracle", "firm": "Kestrel Lane Advisory", "date": "December 2026", "status": "Wave 2 I"}

# --- bridge: Morgan Stanley SOTP components, 0001104659-26-120740 ex99-cviii img011 --------------------------------
BRIDGE = {
    "page": "0001104659-26-120740/tm2628180d1_ex99-cviii/tm2628180d1_ex99-cviiiimg011.jpg", "size": (1100, 849),
    "styles": ["morgan-stanley", "goldman-sachs"],
    "facts": "715 3,097 3,812 324 406 27 4,516 10.1% 2.0 4.0% $3.13 $10.37 $13.49 $1.05 $1.81 ($0.12) $16.24 $3.19 "
             "$13.81 $17.00 $1.45 $20.14 $3.16 $19.39 $22.55 $1.82 $1.76 $26.01 11.0% 9.1% 10.3% 9.3% 11.3%",
    "slide": {"layout": "tables", "title": "Components of SOTP Valuation (DCF + DDM)",
              "subtitle": "Midpoint Discount Rate (10.1%) | Perpetuity Growth (2.0 – 4.0%)",
              "panels": [
                  {"kind": "bridge", "row": 1, "title": "Components of SOTP Value ($MM, unless otherwise stated)",
                   "format": "0",
                   "steps": [{"label": "Fee-Based Business Cash Flows", "value": "715"},
                             {"label": "Fee-Based Business Terminal Value", "value": "3,097"},
                             {"label": "Implied Aggregate Value", "value": "3,812", "total": True},
                             {"label": "Underwriting Business Equity Value", "value": "324"},
                             {"label": "Net Cash / (Debt)", "value": "406"},
                             {"label": "Non-Controlling Interest", "value": "(27)"},
                             {"label": "Implied Equity Value", "value": "4,516", "total": True, "emphasis": True}],
                   "brackets": [{"label": "Exchange Services / MGA Operations", "from": 0, "to": 2},
                                {"label": "Underwriting Business", "from": 3, "to": 3}]},
                  {"kind": "table", "row": 2, "title": "Share Price Distribution by Discount Rate (price per share)",
                   "columns": ["", "Fee-Based Cash Flows", "Fee-Based Terminal Value", "Implied Aggregate Value",
                               "Underwriting Equity Value", "Net Cash / (Debt)", "Non-Controlling Interest",
                               "Implied Equity Value"],
                   "align": ["left"] + ["right"] * 7,
                   "rows": [{"cells": ["Low-End", "$3.13", "$10.37", "$13.49", "$1.05", "$1.81", "($0.12)", "$16.24"]},
                            {"cells": ["Midpoint", "$3.19", "$13.81", "$17.00", "$1.45", "$1.81", "($0.12)", "$20.14"]},
                            {"cells": ["High-End", "$3.16", "$19.39", "$22.55", "$1.82", "$1.76", "($0.12)", "$26.01"]}]}],
              "footnotes": ["For the DCF of Fee-Based business, midpoint assumes 10.1% WACC, high-end assumes 9.1% WACC, "
                            "low-end assumes 11.0% WACC. For the DDM of Underwriting Business, midpoint assumes 10.3% "
                            "Cost of Equity, high-end assumes 9.3%, low-end assumes 11.3%"],
              "source": "Capital IQ, Company Materials"}}

# --- line: Morgan Stanley historical share price, 0001140361-25-035726 ex16-cii slide8 -----------------------------
_MONTHS = [f"{m}-{y}" for y in range(21, 26) for m in
           ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")][6:6 + 50]
_PRICES = ("13.00 14.20 13.50 14.50 12.00 10.00 8.50 8.00 8.30 7.00 6.50 5.50 5.80 6.60 5.00 4.60 4.50 3.60 4.40 5.00 "
           "5.30 5.40 6.00 6.80 7.60 7.10 6.40 5.70 6.10 6.90 7.30 7.10 6.90 5.70 5.40 5.00 5.20 4.80 5.60 5.90 5.60 "
           "5.00 7.00 7.60 6.70 6.40 6.60 7.00 7.00 7.29").split()
LINE = {
    "page": "0001140361-25-035726/ny20055352x2_ex16-cii/ny20055352x2_ex16-ciislide8.jpg", "size": (1056, 816),
    "styles": ["morgan-stanley", "citi"],
    "facts": ("Month-end closing prices read from the chart: " + " ".join(_PRICES)
              + " Current (8/8/2025) $7.29; Unaffected Share Price (12/18/2024) $4.91; offer $9.00 per share; minimum "
                "price since IPO $3.20; 1M VWAP $4.92; 3M VWAP $5.13; 6M VWAP $5.36; 41.2% 48.5% 48.1% 42.0% 36.1% "
                "71% $47MM $23MM $24MM $46.1MM $155MM $165MM $160MM $157MM $161MM $140MM 13% $132MM 15% 6%"),
    "slide": {"layout": "tables", "title": "Historical Share Price Performance",
              "subtitle": "The Company Has Missed Either Revenue or EBITDA Consensus 71% of the Time Since its IPO",
              "side": {"at": "left", "width": 0.25, "panels": [
                  {"kind": "bullets", "divider": True, "rows": [
                      {"cells": ["In addition to underperforming consensus estimates, the Company has also at times "
                                 "underperformed its public guidance"]},
                      {"cells": ["In 1Q 2025 the Company reported adjusted EBITDA of $47MM, which included $23MM of "
                                 "one-time proceeds from COVID-19 related insurance"]},
                      {"cells": ["Excluding the one-time item, adjusted EBITDA was $24MM"], "level": 2},
                      {"cells": ["In 2Q 2025 the Company generated EBITDA of $46.1MM, broadly in line with its internal "
                                 "estimate"]}]}]},
              "panels": [
                  {"kind": "table", "row": 1, "columns": ["", "Stock Price", "Current vs."],
                   "align": ["left", "right", "right"],
                   "rows": [{"cells": ["Current (8/8/2025)", "$7.29", "–"], "style": "highlight"},
                            {"cells": ["Unaffected Share Price (12/18/2024)", "$4.91", "48.5%"]},
                            {"cells": ["1M VWAP - Unaffected", "$4.92", "48.1%"]},
                            {"cells": ["3M VWAP - Unaffected", "$5.13", "42.0%"]},
                            {"cells": ["6M VWAP - Unaffected", "$5.36", "36.1%"]}]},
                  {"kind": "line", "row": 2, "title": "Share Price Performance ($ / Sh)", "format": "$0.00",
                   "axis": {"min": 0, "max": 16, "step": 2}, "x": _MONTHS,
                   "series": [{"name": "Share price", "values": _PRICES}],
                   "lines": [{"label": "Offer", "value": "9.00", "emphasis": True},
                             {"label": "Unaffected", "value": "4.91"}],
                   "events": [{"at": 0, "label": "7/15/21: IPO"},
                              {"at": 17, "label": "12/28/22: minimum price since IPO of $3.20"},
                              {"at": 20, "label": "3/9/23: MCG becomes SHCO"},
                              {"at": 28, "label": "11/10/23: new COO appointed"},
                              {"at": 31, "label": "2/7/24: short-seller report released"},
                              {"at": 34, "label": "5/31/24: Board dissolves the Special Committee"},
                              {"at": 41, "label": "12/19/24: consortium offers $9.00 per share"}]}],
              "footnotes": ["Prices are month-end closes read from the bank's chart; the bank plots daily closes."],
              "source": "Capital IQ (as of August 8, 2025)"}}

# --- columns: Morgan Stanley management plan, 0001104659-26-120740 ex99-cviii img008 --------------------------------
_YEARS = ["2025A", "2026E", "2027E", "2028E", "2029E", "2030E"]


def _cols(title, row, sc, mp):
    return {"kind": "columns", "row": row, "title": title, "format": "$0", "categories": _YEARS,
            "series": [{"name": "Street Consensus", "values": sc + ["n.a.", "n.a."]},
                       {"name": "Management Plan", "values": mp}]}


COLUMNS = {
    "page": "0001104659-26-120740/tm2628180d1_ex99-cviii/tm2628180d1_ex99-cviiiimg008.jpg", "size": (1100, 849),
    "styles": ["morgan-stanley", "jp-morgan"],
    "facts": "4,191 5,211 6,269 7,592 5,385 6,524 7,758 9,145 10,646 913 1,094 1,228 1,454 1,227 1,170 1,270 1,493 1,772 "
             "235 289 357 442 332 423 456 553 685 138 161 199 255 226 224 250 307 390 7/23/2026 7/27/2026",
    "slide": {"layout": "tables", "title": "Summary of Management Plan Financials – Consolidated",
              "subtitle": "Based on Management Financials Provided 7/23/2026 and Board Approved on 7/27/2026",
              "panels": [
                  _cols("Exchange Written Premium ($MM)", 1, ["4,191", "5,211", "6,269", "7,592"],
                        ["4,191", "5,385", "6,524", "7,758", "9,145", "10,646"]),
                  _cols("Revenue ($MM)", 1, ["913", "1,094", "1,228", "1,454"],
                        ["913", "1,227", "1,170", "1,270", "1,493", "1,772"]),
                  _cols("Adjusted EBITDA ($MM)", 2, ["235", "289", "357", "442"],
                        ["235", "332", "423", "456", "553", "685"]),
                  _cols("Adjusted Net Income ($MM)", 2, ["138", "161", "199", "255"],
                        ["138", "226", "224", "250", "307", "390"])],
              "footnotes": ["Consensus data displayed through 2028 given 2029 has thin coverage and 2030 has no coverage"],
              "source": "Company filings, management materials, Visible Alpha / Capital IQ"}}

# --- ring: J.P. Morgan concentration snapshot, 0001104659-26-063825 ex99-c3 img003 --------------------------------
RING = {
    "page": "0001104659-26-063825/tm2611054d2_ex99-c3/tm2611054d2_ex99-c3img003.jpg", "size": (1333, 749),
    "styles": ["jp-morgan", "goldman-sachs"],
    "facts": "62% 15% 7% 7% 2% 2% 1% 1% 3% 59% 30% 11% 26% 19% 6% 5% 3% 40% Q3'25",
    "slide": {"layout": "tables", "title": "IHS customer, country and shareholder concentration Snapshot",
              "subtitle": "An acquisition by MTN would internalize the value chain and consolidate Nigerian exposure",
              "panels": [
                  {"kind": "ring", "row": 1, "title": "Q3'25 revenue by customer", "slices": [
                      {"label": "MTN", "value": "62%", "emphasis": True}, {"label": "Airtel", "value": "15%"},
                      {"label": "TIM", "value": "7%"}, {"label": "Orange", "value": "7%"},
                      {"label": "Claro", "value": "2%"}, {"label": "Vivo", "value": "2%"},
                      {"label": "Telkom", "value": "1%"}, {"label": "9mobile", "value": "1%"},
                      {"label": "Other", "value": "3%"}]},
                  {"kind": "ring", "row": 1, "title": "Q3'25 revenue by segment",
                   "center": {"value": "59%", "label": "Nigeria"}, "slices": [
                       {"label": "Nigeria", "value": "59%", "emphasis": True}, {"label": "SSA", "value": "30%"},
                       {"label": "Latam", "value": "11%"}]},
                  {"kind": "ring", "row": 1, "title": "Q3'25 shareholder base", "slices": [
                      {"label": "MTN", "value": "26%", "emphasis": True}, {"label": "Wendel", "value": "19%"},
                      {"label": "KIC", "value": "6%"}, {"label": "GIC", "value": "5%"}, {"label": "IFC", "value": "3%"},
                      {"label": "Other", "value": "40%"}]}],
              "footnotes": [], "source": "IHS Q3'25 Investor Presentation, IHS management; FactSet"}}

# --- timeline: Goldman Sachs company history, 0001104659-25-125664 ex99-civ img011 ---------------------------------
TIMELINE = {
    "page": "0001104659-25-125664/tm2534188d1_ex99-civ/tm2534188d1_ex99-civimg011.jpg", "size": (1400, 849),
    "styles": ["goldman-sachs", "morgan-stanley"],
    "facts": "$11M 2018 25% 40% 70% 50% 60% $150M $4.5M 5% 90% 15% 100% $245mm $160mm $85mm 75% 10% 80% 86% $3M",
    "slide": {"layout": "tables", "title": "History of 5&2 Studios",
              "panels": [
                  {"kind": "bullets", "row": 1, "rows": [
                      {"cells": ["5&2 Studios has a longstanding relationship with a non-profit entity, Come and See "
                                 "Foundation, Inc. (\"CAS\"), mandated to develop and produce faith-based content"]},
                      {"cells": ["5&2 produces content, while CAS owns the IP for select shows and fully finances "
                                 "production"]}]},
                  {"kind": "timeline", "row": 2, "events": [
                      {"date": "2017", "title": "Founded to produce The Chosen",
                       "text": ["\"Fan-funded\": $11M raised through Angel Studios in 2018"]},
                      {"date": "2022", "title": "Original License Agreement with Angel Studios",
                       "text": ["25% of gross VOD receipts go to marketing", "Guaranteed at least 40% of net VOD profits",
                                "70% of net physical media profits"]},
                      {"date": "2022", "title": "2022 License Agreement with Angel Studios",
                       "text": ["50% of Angel Studios' revenues (Angel App)", "60% of box office sales",
                                "60% of revenue from existing licenses"]},
                      {"date": "2022", "title": "Contribution Funding and Production Agreement with CAS",
                       "text": ["$150M of production funding from CAS", "$4.5M for the non-profit license rights",
                                "5% royalty to CAS on commercial use"]},
                      {"date": "2023", "title": "Contribution Agreement amended (First Amendment)",
                       "text": ["Provides the remaining Production Funding"]},
                      {"date": "2023", "title": "Contribution Agreement amended (Second Amendment)",
                       "text": ["CAS retains 100% of donations", "Revised purchase price for the NFP rights"]},
                      {"date": "2023", "title": "License Agreement with Lionsgate",
                       "text": ["Rights to distribute and exploit the Series", "15% distribution fees"]},
                      {"date": "2023", "title": "Angel Studios license terminated"},
                      {"date": "2024", "title": "Sold rights to The Chosen to CAS for ~$245mm", "emphasis": True,
                       "text": ["~$160mm loan forgiveness and $85mm in installments", "75% royalty to CAS on gross receipts"]},
                      {"date": "2024", "title": "Distribution and Marketing Agreement amended",
                       "text": ["Commercial royalty rate from 75% to 80%", "$3M reimbursement for The Chosen App"]}]}],
              "footnotes": [], "source": "Company materials"}}

# --- stacked columns: Moelis management projections, 0001104659-26-134396 ex16-cxxv img017 -------------------------
STACKED = {
    "page": "0001104659-26-134396/tm2630555d2_ex16-cxxv/tm2630555d2_ex16-cxxvimg017.jpg", "size": (1100, 849),
    "styles": ["citi", "goldman-sachs"],
    "facts": "$2,636 $2,858 $3,109 $3,378 $3,687 $4,016 4.5% 3.0% 3.4% 3.8% 1.5% 1.1% 6.1% 4.6% 5.4% $414 $445 $515 "
             "$586 $646 $710 15.7% 15.6% 16.6% 17.4% 17.5% 17.7% ~$4bn ~9% 11% ~200bps 10/08/2026",
    "slide": {"layout": "tables", "title": "Summary of management's financial projections",
              "subtitle": "~$4bn of revenue by 2031E (~9% CAGR); $710mm of Adj. EBITDA",
              "panels": [
                  {"kind": "columns", "row": 1, "title": "Revenue ($ in millions)", "format": "$0",
                   "categories": ["2026E", "2027E", "2028E", "2029E", "2030E", "2031E"],
                   "series": [{"name": "Revenue", "values": ["2,636", "2,858", "3,109", "3,378", "3,687", "4,016"]}]},
                  {"kind": "columns", "row": 1, "title": "Base business % growth (organic, excluding M&A)",
                   "format": "0.0%", "stacked": True, "categories": ["2027E", "2028E", "2029E", "2030E", "2031E"],
                   "series": [{"name": "Revenue per case growth", "values": ["4.5%", "3.0%", "3.4%", "3.8%", "3.8%"]},
                              {"name": "Case growth", "values": ["1.5%", "1.5%", "1.1%", "1.5%", "1.5%"]}],
                   "totals": ["6.1%", "4.5%", "4.6%", "5.4%", "5.4%"]},
                  {"kind": "columns", "row": 2, "title": "Adj. EBITDA ($ in millions)", "format": "$0",
                   "categories": ["2026E", "2027E", "2028E", "2029E", "2030E", "2031E"],
                   "series": [{"name": "Adj. EBITDA", "values": ["414", "445", "515", "586", "646", "710"]}]},
                  {"kind": "bullets", "row": 2, "title": "Adj. EBITDA margin", "rows": [
                      {"cells": ["15.7% in 2026E, 15.6% in 2027E and 16.6% in 2028E"]},
                      {"cells": ["17.4% in 2029E, 17.5% in 2030E and 17.7% in 2031E: ~200bps of expansion"]}]}],
              "footnotes": ["Base business includes De Novos, 2026E acquisitions and transformation initiatives"],
              "source": "Titan Management Financial Projections (as of 10/08/2026)"}}

ORACLES = {"bridge": BRIDGE, "line": LINE, "columns": COLUMNS, "stacked": STACKED, "ring": RING, "timeline": TIMELINE}


def main(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    report = {}
    for name, o in ORACLES.items():
        spec = {"spec": 2, "deck": DECK, "slides": [o["slide"]]}
        probs = check(spec, o["facts"])
        (out / f"{name}.json").write_text(json.dumps(spec, indent=1))
        report[name] = {"page": o["page"], "check": probs, "png": []}
        for style in o["styles"]:
            pptx = out / f"{name}-{style}.pptx"
            try:
                rp.render(spec, pptx, size=o["size"], style=style)
            except ValueError as e:
                report[name][style] = str(e)
                print(name, style, "does not render:", e)
                continue
            report[name]["png"] += [str(p) for p in rp.to_png(pptx, out / "png")]
        print(name, "check:", probs or "clean", report[name]["png"])
    (out / "report.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
