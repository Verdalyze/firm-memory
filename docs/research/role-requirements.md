# What part of the page establishes a business comparison?

23 December 2026. [V08b](protocols/V08b.md) and [V08c](protocols/V08c.md) are exploratory follow-ups to [the retrieval study](role-absence.md). Keep the P&L, segment and period attached to their cells or charts. A page can match every requested expression and still make the wrong comparison.

## Do required words help?

A new model reviewer saw only the 16 fiscal 2025Q4 examples and questions. They supplied 107 groups with 361 alternatives over business scope, measure, period, basis and chart or table labels. The ranker still uses V08's previous-exhibit query and page order. A matching first page becomes a candidate to read. There is no search for a second choice. Do not send those words to another institution.

| Method | Correct of 38 complete | False of 7 absent | False of 3 partial | False after 38 removals |
|---|---:|---:|---:|---:|
| Prior words | 38 | 7 | 3 | 38 |
| Three signals agree | 31 | 1 | 2 | 7 |
| Prior words + Poppler checks | 38 | 1 | 1 | 2 |
| Prior words + PyMuPDF checks | 34 | 1 | 1 | 2 |
| Agreement + Poppler checks | 31 | 1 | 0 | 0 |
| Agreement + PyMuPDF checks | 27 | 1 | 0 | 0 |
| Only one qualifying page anywhere, Poppler | 36 | 1 | 3 | 2 |
| Only one qualifying page anywhere, PyMuPDF | 32 | 1 | 3 | 2 |

All 48 assignments and 38 synthetic removals were available to both readers. All complete-case suggestions above were correct. Abstentions account for the difference from 38. A hard quarter-and-year string requirement wherever a quarterly marker was used dropped Poppler from 38 to 35, with no reduction in errors. Omitting the label groups increased false Poppler suggestions from two to four real cases and from two to six removals. Dropping scope increased errors on removals to three. No other single deletion added a false suggestion. The question set is small and correlated. Three publishers furnish the ten real gaps and only one, Wärtsilä, accounts for both residual errors.

| Publisher | Complete | Poppler | PyMuPDF | Real gaps | False on real / removed |
|---|---:|---:|---:|---:|---:|
| Scotiabank | 6 | 6 | 3 | 0 | 0 / 0 |
| CIBC | 6 | 6 | 6 | 0 | 0 / 0 |
| Laurentian | 6 | 6 | 6 | 0 | 0 / 0 |
| National Bank | 6 | 6 | 6 | 0 | 0 / 0 |
| TD | 6 | 6 | 5 | 0 | 0 / 0 |
| Equinor | 3 | 3 | 3 | 3 | 0 / 0 |
| KONE | 3 | 3 | 3 | 3 | 0 / 0 |
| Wärtsilä | 2 | 2 | 2 | 4 | 2 / 2 |

Poppler layout text met all 16 requirements on the original exemplars. PyMuPDF met 14, a warning before looking at later issues. PyMuPDF separated tracked letters in the [GDP table](https://www.scotiabank.com/content/dam/scotiabank/corporate/quarterly-reports/2026/q1/Q126_Investor_Presentation_vR.pdf#page=27) and failed to recover the required year on a TD page. The reverse issue appears on a separate task when Poppler inserts segment headings in the middle of Equinor's multi-line measure name. A negative keyword test can indicate a reader problem.

## Can we mask the bottom of the page?

On [Wärtsilä Q1 p21](https://www.wartsila.com/docs/default-source/investors/financial-materials/interim-reports/w%C3%A4rtsil%C3%A4-result-presentation-q1-2026.pdf?sfvrsn=ad651b42_1#page=21) the body supplies the actual Energy Storage charts. On [Q2 p19](https://www.wartsila.com/docs/default-source/investors/financial-materials/interim-reports/w%C3%A4rtsil%C3%A4-q2-2026-result-presentation.pdf?sfvrsn=47f6f342_1#page=19) and [Q3 p16](https://www.wartsila.com/docs/default-source/investors/financial-materials/interim-reports/q3-2026-result-presentation.pdf?sfvrsn=8c3ec842_2#page=16) the charts describe Energy. A note on a reporting change names Energy Storage. Requiring the business name above 90% of the page height caught both. Keep the entire note available to the reviewer.

| Evidence permitted on these same pages | Complete, Poppler / native | False on real gaps | False on removals |
|---|---:|---:|---:|
| Whole page | 38 / 34 | 2 / 2 | 2 / 2 |
| Scope only above 95% | 38 / 34 | 0 / 2 | 1 / 2 |
| Scope only above 90%, 85% or 80% | 38 / 34 | 0 / 0 | 1 / 1 |
| All requirements above 90% | 36 / 32 | 0 / 0 | 1 / 1 |

One removal still returns [Q1 p8](https://www.wartsila.com/docs/default-source/investors/financial-materials/interim-reports/w%C3%A4rtsil%C3%A4-result-presentation-q1-2026.pdf?sfvrsn=ad651b42_1#page=8). One chart splits the order book by business. A different chart shows the timing of deliveries. Those two marginal totals cannot reconstruct deliveries per business, which [p9](https://www.wartsila.com/docs/default-source/investors/financial-materials/interim-reports/w%C3%A4rtsil%C3%A4-result-presentation-q1-2026.pdf?sfvrsn=ad651b42_1#page=9) breaks out explicitly.

## Transfer to eight other questions

A separate reviewer used only the V07 historical examples and prompts. The matcher retained all eight issuers, 24 complete quarterly comparisons, 24 synthetic removals and 31 independently chosen adverse pages. Six of those adverse pages coincide with the removal run's first choices. Do not add the two groups.

| Scope region | Complete, Poppler / native | False on the 24 full files | False on the 24 removals | False on 31 selected alternatives |
|---|---:|---:|---:|---:|
| Entire page or first 95% | 18 / 23 | 0 / 0 | 1 / 1 | 1 / 1 |
| First 90%, 85% or 80% | 18 / 21 | 0 / 0 | 1 / 1 | 1 / 1 |

**The crop failed to generalize.** On the [KONE Q2 sales bridge](https://delivery-p157703-e1667111.adobeaemcloud.com/adobe/assets/urn:aaid:aem:128ff8dd-3ffb-4ebb-8a3c-337841d457ff/renditions/original/as/KONE_Q2_2026_Presentation.pdf#page=12), the first driver wraps onto three lines. The last word belongs to an axis label. Removing it loses the business name. Q3 failed the same way. Poppler already interleaved adjacent axis labels. Six other issuers gave three correct results each with both readers. PyMuPDF also kept the three Equinor results and two KONE results before cropping. The original KONE Q1 order-intake mismatch was correctly withheld by both readers.

Both methods still accepted [Equinor Q3 p5](https://cdn.sanity.io/files/h61q9gi9/global/fa26af36d1552e5dda7de0916576992e65a8c3a0.pdf#page=5) on removal. A bullet mentions an impairment affecting net operating income. The segment table shows only adjusted operating income. [Page 12](https://cdn.sanity.io/files/h61q9gi9/global/fa26af36d1552e5dda7de0916576992e65a8c3a0.pdf#page=12) has a distinct net result row. Norway's 10,570 adjusted pre-tax and 10,275 reported amounts demonstrate why the distinction matters. Units are USD millions.

## Decision and reproduction

Keep `scripts.design_requirements` for screening and explaining missing prerequisites. Reject an automatic footer cutoff or release based on word coverage. The next test should identify which segment and measure share an actual chart, panel or table row. Preserve notes and avoid confusing missing evidence with a negative claim. No change to firm memory defaults.

Run `.venv/bin/python -m pytest -q tests/test_design_requirements.py`. Use the [V08 rankings](role-absence.md) and five-axis schema in [V08b](protocols/V08b.md). For each ranked result apply `check(text, groups)` then `screen(reports, ranking)` to first choices. For the unique-page control omit ranking. For the scope intervention replace only the returned scope count with the count for the crop. PyMuPDF 1.26.7 uses `get_text("text", flags=0, clip=rect)`. Poppler 26.11.0 uses `pdftotext -layout -r 72 -enc UTF-8` at the same page bounds. Scripts and counts disclose method. The independent phrase sets, source words and complete response records stay local. Use matching bytes for the exact replay.

Each study was repeated from the original files. SHA-256 prefixes for identical run pairs were `49e3eebdc8cb` for V08b, `622dbd0aacc1` for its crop, `40cc30166427` for the V07 transfer, and `b48f4711bb42` for the alternative pages. V07 transfer inputs used historical rules `abcf093fba00` and adversarial cases `a3bc68abe8df`. These are checks of public evidence and model annotations. No banker ratings or design approvals were collected.
