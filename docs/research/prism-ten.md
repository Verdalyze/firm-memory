# Project Prism, ten-page example

22 December 2026. Local open-reference example built from the full 33-image packet of [Barclays, January 2026, exhibit 99(c)(2)](https://www.sec.gov/Archives/edgar/data/1653558/000121390026114469/ea030984401ex99-c2.htm). No later book or subsequent transaction outcome used. Three parallel section authors saw the same reference. Firm Memory supplied the reference packet, native components, segment study, chart checks, visual inventory, logo resolution check, PDF conversion and reference differences. The authors chose the page order and typography and wrote deal-specific layouts. R15 is recorded for the segment page. Retrieval did not generate these layouts automatically. No blind score or autonomous product claim.

| Page | Source images | Editorial and verification notes |
|---|---|---|
| 1 | 1, 15, 22 | Independent cover, no bank authorship. The bid high is $6.95 less $0.80. |
| 2 | 15 | Four cases with equity and enterprise values, premiums and multiples. No changed monetary or percentage tokens flagged. |
| 3 | 25, with 15 for the close | Lower chart and trading summary agree on $5.86. Flag the conflicting $6.03. Price line follows the visible path. No underlying daily observations. |
| 4 | 10, 27 | Five acquisition marks cropped from the original. Dated mix bars replace single-period rings. Preserve source concentration denominators. |
| 5 | 11 | Amounts use a shared unit. Keep source deltas even where reported rounding obscures the difference. Separate January 20 budget from January 23 forecast. |
| 6 | 27, 26 | [Segment audit](segment-audit.md) retains and flags conflicting Payables shares. |
| 7 | 26, 27 | New bridge from reported segment amounts, with a separate rounding line. |
| 8 | 19, 20 | Forecast cash flows, valuation bridge before losses and sensitivity including losses. Omits standalone growth and pre-loss matrices. |
| 9 | 22 | Ten ranges and dated bid markers. Corrected the LBO low on review. All twenty monetary endpoints matched the filed transcription by row. The axis ends before the original $20 tick. |
| 10 | 23 | Full 18 cases. No changed monetary or percentage tokens flagged. |

The first integrated run lost forecast attribution while aligning footers. Restored attribution in the segment source note. The logo inspector accepted only mark-prefixed PNG names. A regression test now covers Office image numbering. Three oversized logos were reduced. None enlarge at 1920 pixels. The final ten-page PDF was inspected visually, with no word-box overlap above five square points or out-of-bounds words. These checks cannot certify every chart relationship. Native chart data lives in 18 embedded workbooks. Text, schedules, broker trace and bridge require separate editing. The PDF uses the [Impress staging correction](segment-transfer.md).

Replay with the local book2 packet and original SEC folder, plus the five verified marks and index under corpus/research/segment-transfer/marks. Use a fresh output directory.

```sh
PYTHONPATH=src:. uv run --offline --no-project --with python-pptx --with openpyxl --with pypdfium2 python -m scripts.prism corpus/research/prism/replay
```

The deck, PDF, source packet, extracted logos and review JSON stay local. The comparison is a triage tool. It also reports deliberate condensation, dropped currency prefixes, derived observations and chart-axis ticks.
