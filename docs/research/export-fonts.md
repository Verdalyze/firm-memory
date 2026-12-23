# Restoring requested fonts during deck delivery

23 December 2026. [FT01 protocol](protocols/FT01.md), [original paired study](subtitle-endurance.md), [repair cohort](subtitle-recovery.md) and [preflight](../preflight.md).

All **1,791 test pairs across 351 seeds** recovered the missing requested family without a new hard error, warning category or missing token. The prior export used Liberation Sans for 1,384 files that requested Arial, and Linux Libertine for 407 files that requested Work Sans. Direct inspection of the emitted PostScript names confirmed the distinction. WorkSansRoman-Bold is a Work Sans variable instance. The development diagnostic had reported it as a substitution until we checked the installed file and fixed the alias before the test.

| Held-out partition | Pairs | Family recovered | Missing word before | Missing word after |
|---|---:|---:|---:|---:|
| Ranges | 1,504 | 1,504 | 188 | 188 |
| Tables | 287 | 287 | 30 | 30 |
| Letter | 912 | 912 | 0 | 0 |
| Widescreen | 879 | 879 | 218 | 218 |
| Citi profile | 407 | 407 | 0 | 0 |
| Goldman Sachs profile | 610 | 610 | 0 | 0 |
| J.P. Morgan profile | 367 | 367 | 218 | 218 |
| Morgan Stanley profile | 407 | 407 | 0 | 0 |

The rows give three partitions of the same sample. There were zero new collision or overflow findings. The 218 remaining review items were the known widely spaced confidentiality word on widescreen pages. We kept the warnings. The other 1,573 had no findings. All variants of 351/351 test seeds improved and all 16 fresh processes repeated the same font inventory, page count, status and issues. All 50 development-seed variants recovered their fonts, six retaining that word warning. In total we compared 1,841 eligible files and 16 repeated conversions. These stress cases were selected by an earlier recovery test. Their contents are synthetic, some economically incoherent. Success is family-level coverage on this machine, without a judgment of the spacing of individual lines, legibility or preference.

## Decision

Use the private conversion profile with installed Work Sans and opt in to installed Arial for new native deck exports. The default low-level rendering path keeps its historical metric twins. No font files enter the repository. Availability and font permissions remain local. A missing inferred face prompts review. The exact family can be required when running the export check separately. The five-page native integration control went from one substitution warning to clear. Five raster pages still flagged for missing native text.

## Reproduction

The local development records are under `corpus/research/vintage-panel`. The input and pilot manifest hashes are in the plan. From that folder use `PYTHONPATH=../../../src:../../.. ../../../.venv/bin/python font_regression.py score` to recompute the saved score. For a new export use a clean local output directory and replace `score` with `run`. The script checks original digests, copies only fonts named in the two-family cohort to a disposable profile, and invokes headless LibreOffice in batches of 32 with a distinct output directory. Then run one fresh profile for the first case in each of 16 test strata. Check every PDF with the corresponding unedited PowerPoint and one expected page. Compare the set of missing font families and counts per issue category. No retry or exclusions. Use Poppler 26.11.0, LibreOffice 26.8.1.1 and locally installed fonts recorded by SHA-256 in the private environment ledger. The stored aggregate replay SHA-256 is `45c62cb01c6f9f6febdbd1899612dfeb6283310cb423d51b2b74bb181d6fd093`. PDF metadata can change on rerender.
