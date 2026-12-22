# When an extra detector makes the wrong answer easier to confirm

Exploratory open-reference replay, 22 December 2026. No generation or change to the shipping extractor. The [history replay](design-history-replay.md) found five conflicts in 45 title locations. I inspected all five source headers and checked the wordmark on Morgan Stanley's November 2026 ratings page.

- H1, Houlihan Lokey Q1 2024. White glyphs on a dark photographic strip fell into the same foreground as the strip. The extractor picked the border beside a panel caption.
- H2–4, the next three issues. The light heading ends near 25% of the width. The usual window starts at 16%, so only its tail contributes to the ink threshold. All three estimates start at 34.6% on the next panel border.
- H8, Lincoln Q3 2024. A 10 pt portrait title failed the height threshold. The table header at 6.9% of page height replaced a heading near 4.9%.

## Alternatives

Replay the original first-line measurement with three toggles. I counts pixels at luminance 180 or higher on rows with median below 128. L moves the measurement window from 16–75% to 2–54% of width. S relaxes minimum run height from 1.8% to 0.8% of height. All eight use the same native heading origin, 960-unit raster and 1.5% tolerance on each axis. The endpoint is agreement on location. A painted span may itself be the wrong element. There is no inference about font identity or preference.

| Set | Base | S | L | LS | I | IS | IL | ILS | Any |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| History, 45 | 40 | 41 | 13 | 14 | 35 | 36 | 14 | 15 | 45 |
| [Layout ledger](type-evidence.md), 11 with native location | 5 | 5 | 7 | 7 | 4 | 4 | 3 | 3 | 7 |

The second set includes other issuers and shared publishers, with possible page reuse. R04, R12 and R14 had no native location and were excluded. These are development cases. ILS recovers all five initial misses but selects the same wordmark at (5.21%, 3.89%) across 30 Morgan Stanley pages. One repeated master accounts for the loss. No independent replication implied by the page count.

## False agreement

After seeing results I counted a match if any candidate agreed with a supplied location. On intact pages this can only improve coverage. I then displaced that location down 5%, up 5% or right 10% of the page. For the history set neither base nor any endorsed these hints. For the ledger the upward shift produced two false confirmations at baseline and three with any. The other two shifts produced zero. Finally I targeted the observed wordmark with a 7.5% upward shift. Baseline endorsed zero of the 30 Morgan Stanley hints. Any endorsed all 30. Neither matched the other 26 shifted pages. These are artificial challenges, no estimate of real error frequency.

Keep conflicting detectors visible to reviewers. Record which window and polarity yielded a measurement. A native hint that picks its own supporting raster view cannot count that agreement as independent evidence for a template change. Require a role check, especially for logos, before adopting the new margin.

## Replay

Requires local history observations, their PDF files, the layout ledger PDFs and macOS sips. Run twice. Final runs matched exactly. Each row lists source ID, agreement for the eight columns in table order, any agreement and the four displaced hint results for base and any. Three unit checks cover dark fields, empty bands and absent or distant hints.

```sh
PYTHONPATH=src:. uv run --offline --no-project --with pymupdf==1.26.7 python -m scripts.type_shift
PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/test_type_shift.py
```
