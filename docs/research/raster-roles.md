# When almost identical transaction pages mean different things

Exploratory research, 22 December 2026. A role match can identify a layout candidate. It cannot authorize copying the prior values. For 30 of 51 corresponding pages the [reference comparison](../../scripts/reference_book.py) flagged a change in the set of dollar, percentage or multiple tokens. The counts were 8/26 for Priority, 14/15 for Utz and 8/10 for IHS. No matched JPEGs had identical hashes. Formatting can change tokens and repeated amounts can hide changes. A clean comparison cannot certify a financial fact.

## Evidence and sampling

We used full SEC exhibits and kept the original text and images local. Each pair is one transaction family. The first two were development examples. We added IHS after the modifier check. All three have appeared in previous repository research. No claim of unseen deals or blind generation.

| Deal | Earlier and later exhibits | Corresponding pages | New or materially repurposed |
|---|---|---:|---:|
| Priority | [January](https://www.sec.gov/Archives/edgar/data/1653558/000121390026114469/ea030984401ex99-c2.htm) and [February 2026](https://www.sec.gov/Archives/edgar/data/1653558/000121390026114469/ea030984401ex99-c3.htm) | 26 | 2 |
| Utz | [June 19](https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxxiii.htm) and [July 19, 2026](https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxxv.htm) | 15 | 1 |
| IHS Towers | [December 19, 2025](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c4.htm) and [February 12, 2026](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c5.htm) | 10 | 0 |

All 145 images were processed. Covers, section dividers and disclaimers remain in the candidate pools. We score the 54 substantive later pages. The manually assigned key is in [raster_roles.py](../../scripts/raster_roles.py) and the IHS extension below. Utz image 6 is debatable. June tracks five successive proposals, July compares an earlier proposal with the transaction price. Both use an enterprise value bridge. We require separate treatment for their different analytical tasks. If considered the same role, a rejection here is an extra missed match.

## Initial result

The Apple OCR helper failed to compile against the local SDK. Local Tesseract 5.5.2 sparse text mode processed all images. Heading words come from 4–14% down the page with glyph boxes taller than 1.6% of page height. Body words start 20–88% down. These broad bands can capture banners and drafting annotations. Compare sets of alphabetic words, preserving M&A. We retained the [previous calibration](role-transfer.md) from Morgan Stanley's text PDFs. The full filing-text comparator uses the body floor. A prior-only lookup ranks all earlier pages. The additional reciprocal check requires the earlier page to prefer the later page too.

| Method | Priority correct / wrong / false if missing | Utz | IHS |
|---|---:|---:|---:|
| Filed text | 26 / 2 / 28 | 15 / 1 / 16 | 10 / 0 / 10 |
| OCR heading | 26 / 0 / 4 | 12 / 0 / 2 | 7 / 0 / 0 |
| OCR body | 26 / 2 / 23 | 14 / 2 / 15 | 10 / 0 / 6 |
| Both must name same page | 26 / 0 / 3 | 12 / 0 / 2 | 7 / 0 / 0 |
| Reciprocal heading | 26 / 0 / 0 | 12 / 0 / 0 | 7 / 0 / 0 |
| Reciprocal both | 25 / 0 / 0 | 12 / 0 / 0 | 7 / 0 / 0 |
| Both plus matching modifiers | 26 / 0 / 0 | 12 / 0 / 0 | 7 / 0 / 0 |

Correct and wrong refer to intact retrieval. The remainder are abstentions. For each missing trial we delete the true earlier candidate if present and count any answer as wrong. The three unmatched queries therefore have unchanged candidate pools. These are paired interventions on three deals.

## Breaking the apparent winner

The one-way two-channel method confuses absolute and relative performance, a DCF including tax losses with one excluding them, and operational and valuation peer tables. Requiring reciprocal preference appears to fix this. Remove one other page at a time from the later book while the earlier match is missing. Four queries accept a wrong page for at least one deletion. Removing the relative performance page, for example, releases its earlier counterpart to match the absolute history. The reciprocal heading method alone fails six such queries.

Requiring matching presence of “excluding”, “relative”, “operational” and “valuation” before comparing both channels stopped those five substitutions. The four words were selected after seeing the misses. This is an overfit diagnostic. It does not cover synonyms, language changes, corrupted modifiers or the full range of accounting bases.

On IHS, page numbers alone would recover all ten. The two-channel rule missed pages 9, 10 and 14. The first two headlines changed wording, and a longer earlier planning annotation entered the title band on 14. We tried a fallback agreement between reciprocal body and reciprocal filed-text matches whenever reciprocal two-channel matching abstained. It recovered all three. It also selected the repurposed Utz page and admitted one false answer per development deal when the correct example was absent. Under the additional one-page deletion stress, 6 Priority, 8 Utz and 2 IHS queries could elicit a false answer. Adding the modifier check to the fallback reduced the Utz count to 6. Do not promote this fallback.

A future test should separate a reusable scaffold from permission to transfer the specific analysis. A broad transaction bridge can survive where a price column cannot. Retrieve the layout as a candidate, identify the comparison basis, date, unit, denominator and forecast status from the current evidence, and keep changed or unresolved components out of automatically applied rules. This study leaves production behavior untouched.

## Replay

Run scripts.role_transfer first to create local calibration scores. Then use the following commands with the local public archive. The OCR cache binds to ordered image hashes. Use a fresh cache when changing OCR versions. Only public inputs were used. Two initial script tests and two additional checks were run before implementing their respective paths.

```sh
PYTHONPATH=src:. .venv/bin/python -m scripts.raster_roles
PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/test_raster_roles.py
```

IHS was run separately so the original two-family score file stayed intact. Save this as /tmp/rr-ihs.py and run it with the same interpreter and PYTHONPATH.

```python
from scripts import raster_roles as r

r.ROOT = r.ROOT / "ihs"
r.BOOKS = {"i": ("0001104659-26-063825/tm2611054d2_ex99-c", ("4", "5"))}
r.KEY = {"i": {j: j for j in (4, 5, 7, 8, 9, 10, 11, 13, 14, 15)}}
r.run()
```

Exploratory fallback replay after both primary runs, in the same environment.

```python
import json
from scripts import raster_roles as r
from collections import Counter


def check():
    pages = r.load()
    rows = json.loads(r.Path("corpus/research/design-history/role-scores.json").read_text())
    cal = [v for row in rows if row["series"] == "fixed" for v in row["cases"]["absent"].values()]
    floors = [r.threshold([v[i] for v in cal]) for i in (0, 3)]
    for g, key in r.KEY.items():
        matrix = {
            n: {
                j: [r.jaccard(a, b) for a, b in zip(q["features"], p["features"], strict=True)]
                for (s, i, j), p in pages.items()
                if s == g and i == 0
            }
            for (k, m, n), q in pages.items()
            if k == g and m == 1
        }
        for strict in (False, True):

            def pick(M, n, omit):
                a = r.mutual(M, n, floors, omit, "both")
                if a is not None:
                    return a
                b = r.mutual(M, n, floors, omit, "body")
                c = r.mutual(M, n, floors, omit, "filed")
                if b is None or b != c:
                    return None
                if strict and r.basis(pages[g, 1, n]["features"][0]) != r.basis(
                    pages[g, 0, b]["features"][0]
                ):
                    return None
                return b

            results = Counter()
            for n, t in key.items():
                winner = pick(matrix, n, None)
                results["abstain" if winner is None else "correct" if winner == t else "wrong"] += 1
                results["missing"] += pick(matrix, n, t) is not None
                results["dropout"] += any(
                    pick({j: v for j, v in matrix.items() if j != i}, n, t) is not None
                    for i in matrix
                    if i != n
                )
            print(g, strict, results)


check()
r.ROOT = r.ROOT / "ihs"
r.BOOKS = {"i": ("0001104659-26-063825/tm2611054d2_ex99-c", ("4", "5"))}
r.KEY = {"i": {j: j for j in (4, 5, 7, 8, 9, 10, 11, 13, 14, 15)}}
check()
```
