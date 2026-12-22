# Can heading style verify the analytical role?

Exploratory replay, 22 December 2026. No generation or changes to production. Reused the full public SEC books, manually assigned key, Tesseract cache and Morgan Stanley thresholds from [the six-book retrieval experiment](raster-roles.md). We inspected the original images for both decisions that changed with a new heading window. The 145 source images represent only three transactions. Within them, 51 later exhibits have earlier counterparts and three are new or repurposed. One negative is debatable, Utz image 6. Its classification has no effect on the five baseline false accepts.

**The style check accepted all five wrong matches.** Inserting it before the search added a sixth false accept. This matters because two revisions of the same exhibit can have identical style even when the detector finds the wrong element on both. Repeated agreement across issues can memorialize an extraction error.

## Procedure

- Use the shipping raster style extractor on every original page. Define a compatible heading by top and left positions within 1.5% of the canvas on each axis, cap height within 15% of the larger normalized cap height and normalized RGB distance at most 0.10. Missing measurements fail this comparison. This uses raster geometry and ink only. It cannot certify a font.
- Retrieve only when heading and body OCR independently pick the same unique prior page above their calibrated floors. Cross two heading windows with three policies. The original fixed OCR window spans 4–14% down the page. The alternative takes word tops from 0.4 cap heights above the raster title to 1.6 below, with word height over half a cap. Keep the body window fixed. Use no style check, discard incompatible candidates before retrieval, or veto an incompatible winner afterward. These are exploratory tolerances.
- Remove each true match once and repeat. All original pages remain candidates otherwise. No alternate title detector was fitted. The fixed arm exactly reproduces the [earlier experiment](raster-roles.md).

## Counts

Cells show correct intact retrievals / false accepts when the right page is absent. All six policies had zero wrong answers with the original candidate pools. Remaining intact queries were abstentions.

| OCR window and style policy | Priority, 28 | Utz, 16 | IHS, 10 |
|---|---:|---:|---:|
| Fixed, no check | 26 / 3 | 12 / 2 | 7 / 0 |
| Fixed, filter first | 26 / 4 | 12 / 2 | 7 / 0 |
| Fixed, veto afterward | 26 / 3 | 12 / 2 | 7 / 0 |
| Raster anchored, no check | 26 / 3 | 11 / 2 | 8 / 0 |
| Raster anchored, filter first | 26 / 4 | 11 / 2 | 8 / 0 |
| Raster anchored, veto afterward | 26 / 3 | 11 / 2 | 8 / 0 |

Across wrong candidate pairs, 515/898 Priority, 213/337 Utz and 42/160 IHS candidates passed style compatibility. The same masters recur throughout the pools. These counts describe ambiguity rather than independent observations.

**Priority, February image 20.** Removing the January pre-tax-loss DCF leaves January image 20 as the heading winner, with the opposite tax treatment. The body vote originally picks the financial summary. Filtering by style removes that disagreement and lets both retrieval channels pick the wrong DCF. Preserve dissent before considering appearance.

**Utz, June image 16 and July image 15.** Both titles sit near the upper left above a blue table heading. The raster detector measures the table band at 16.9% down both pages. The measured colors and geometry agree. Anchoring to the band replaces the correct WACC heading with different table labels in each issue, losing a good match.

**IHS, December and February image 14.** The earlier page contains a drafting note at upper right beside the management business plan heading. The newer one has logos there. The fixed band includes extra note words. The anchored window removes some, enough to recover this page. The total number of correct matches hides this gain and the offsetting WACC loss.

## Recommendation and replay

Keep role selection and template appearance separate. Record a geometric mismatch for review without shrinking the original retrieval pool. Test a future line classifier on short titles above full-width table bars and side annotations. No confidence bonus for matching style is justified by this replay.

After the earlier calibration and OCR runs including IHS, run on macOS with sips installed. The script reads the existing cache and checks the source hashes. Two unit tests passed. Cached exploration and fresh image measurements agreed on all reported cells.

```sh
PYTHONPATH=src:. .venv/bin/python -m scripts.type_role
PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/test_type_role.py
```
