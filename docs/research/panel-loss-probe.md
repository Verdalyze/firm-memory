# Where the archived native pages lost panels

Exploratory audit, 22 December 2026. The [28 matched pages](paired-space.md) lost 31 visual blocks across 21 assignments. **The shortfall was already present in the plans.** Counting one block per table panel or one per football field reproduces all 28 archived [visual counts](protocols/page-anatomy-codebook.md). That correspondence applies to this run only. It cannot explain why a particular design was chosen.

The first H25-GPT native run was blind. The [runner](../../scripts/h25_chatgpt.py) used an empty working directory for generation. The [v1 prompt](../../src/firm_memory/spec.py) supplied a fictional firm, company, audience, slide type, house pack, proxy excerpt and schema. The generator did not see the bank page, rubric or full proxy. It could calculate with receipts and was instructed to use `n.a.` for unavailable values. This retrospective inspection leaves the historical run unchanged. No votes, new generation or preference claims.

## From plan to slide

Replayed 35 assignments across 12 deals including five second attempts using local prompt hashes. All 35 final JSON objects matched the archived specs. One failed validation. Six more failed after validation, four on text fit, one on numeric conversion and one on a null value. These seven have no render.

| Generated layout | Rendered | Fewer blocks | Verified in slide XML |
|---|---:|---:|---|
| Tables | 21 | 16 | 37 tables, 260 body rows, 1,033 cells |
| Football field | 7 | 5 | 68 low and high endpoints |

All body cell strings matched by position after removing whitespace, including blanks and placeholders. All primary endpoint values matched in order. This checks editable content, leaving visibility, geometry, headings, lines and semantic alignment to inspection. Seven of the 16 table losses had originals above v1’s three-panel maximum. Nine fit within the count limit. The football-field schema had no aligned output strip. A higher panel cap alone cannot address the full pattern.

## Evidence for the missing working

Inspected all seven DCF bank JPEGs and native PNGs, plus three contrasting pairs below. For each DCF, checked the printed unlevered free cash flow row against the local transcription. Searched for consecutive numeric tokens in period order, excluding the terminal column. All seven first-panel cash flow rows consisted entirely of `n.a.` in the spec and PowerPoint. None of the seven sequences occurred in the supplied facts. The full archived proxy and the existing [projection extractor](../../src/firm_memory/proxy.py) agreed on these matches.

| Task in run order | Periods checked | Match in wider proxy and extract |
|---|---|---|
| 2 Select Medical | 2026–35 | Yes |
| 5 IHS | 2026–30 | Yes, February forecasts |
| 11 KORE | 2026–29 | Yes, February projections |
| 16 Spark | Last six months of 2026 and 2027–31 | No |
| 22 Clearwater | 2026–30 | Yes, basis conflict |
| 28 Mister Car Wash | 2026–30 | Yes, January standalone |
| 31 Utz | Q2–Q4 2026 and 2027–31 | Yes, Class A allocation |

Six matches identify leads for source review. For task 22 the PJT page separates the tax asset. The matching proxy row excludes tax attributes and its footnote names J.P. Morgan. The proxy associates a different series with PJT. Reconcile the dated analysis before reuse. Sequence absence cannot rule out a calculation or another representation. A matching row alone cannot support the full sensitivity grid.

- **8, Soho House.** The six analyst targets in the facts yield the bank’s average when rounded to cents. The spec shows the range and omits the mean marker. Adding the marker and arithmetic receipt to an in-memory copy passed v1 validation. This was a feasible authoring choice. The same high endpoint occurs in the excerpt as a price target, which cannot establish the offer line.
- **29, Mister Car Wash.** All seven chart multiples occur in the facts and survive as a set in transaction rows. The chart, paired marks and caveat band disappear. The proxy and bank also differ on the Midas date. Preserve that discrepancy for review.
- **24, FONAR.** Both pages have one block. The candidate calculates both DCF endpoints from disclosed equity amounts and share count. Its trading window changes from 90 days to 52 weeks. Panel parity does not establish analytical fidelity.

For open-reference work, verify the period grid, case, adviser and tax basis before authoring. Then inspect which relationships the specification can express. Keep layout failures in the denominator. This audit cannot estimate how many panels a richer prompt would restore.

## Reproduction

From the repository root with the ignored local archive and Python 3.13.14, run `.venv/bin/python scripts/panel_loss_probe.py`. The probe checks the launch fingerprint and uses cached responses only. Two runs agreed. SHA-256 over ordered panel counts, slide XML, canonicalized specs, inspected image pairs and local transcriptions, and DCF proxies was `97ae3fc4cd834be6929e96029d30183840eed985596d5a8df0e1b85c79bcc485`.
