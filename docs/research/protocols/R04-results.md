# R04 results • native chart integrity

Plan 2307ee4, renderer 35fecad. The first two runs are invalid. The harness attempted to change 2025E on the first endpoint in drawing order, which is often another year. It left 72/108 endpoints unchanged. We stopped interpretation, changed the mutation to always replace the first endpoint's actual series name with 2099E, and repeated twice. No change to the inputs, renderer, tolerances or decision rule. This is a disclosed scoring amendment.

All 108/108 charts passed in each corrected run. Both runs detected 108/108 mutated labels, including those on identical paths. XML hashes and reports matched on replay. All 18 cells in each pattern passed. This tests native path geometry, tick calibration, endpoint text and net changes. An endpoint substitution control does not measure sensitivity to all other defects.

Visual gate failed. Sixty cases have overlapping horizontal intervals (18 each for tied starts, shared intervals and identical series, plus six crossings). Inspected all six designated PDF pages in LibreOffice export. In the shared case the green series paints over two others for the entire trough. In the flat case three paths appear as a single green path. Tied starts also coincide until the second date. Correct endpoint labels do not disclose intermediate overlaps. Retain the arithmetic on this grid. Revise the visual treatment and test separately.

Replay with the local packet and a fresh output directory per invocation.

```sh
mkdir -p corpus/research/r04/base
git archive 35fecad src | tar -xf - -C corpus/research/r04/base
export PYTHONPATH=corpus/research/r04/base/src FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf
.venv/bin/python scripts/r04_score.py trial1
.venv/bin/python scripts/r04_score.py trial2
cmp corpus/research/r04/{trial1,trial2}/results.json
```

## Exploratory follow-up

The post-score repair draws a dark segment over coincident horizontal runs and discloses matching series below the plot. The six revised exports were inspected against their earlier versions. The 108 numerical checks and mutated labels still passed. This does not resolve near-coincident lines, vertical paths along the same date, or the salience of the note at reduced size. The development grid has no independent visual preference score.

Separate diagnostics found two product hazards. A two-writer matrix (openpyxl and XlsxWriter, four starting positions and nine cell conditions) went from 68/72 to 72/72 after rejecting intersecting merged cells. Four XlsxWriter cases held a literal under a merge that a spreadsheet reader showed as blank. In a separate 270-case synthetic arithmetic probe, an embedding application's decimal precision of four caused 177 failures, including 175 endpoint errors. A private decimal context restored 270/270 at low and standard precision. These adversarial conditions do not estimate prevalence. See 98d47c7 and 628aab9 for regression tests.

See the [other-deal audit](../step-transfer-audit.md) for when to avoid steps and [assistant workflow](../assistant-portability.md) for the date choice and independent file route.

The Accelerant follow-up is a separate hand-authored, open-reference design study of Houlihan Lokey page 34 using page 32 as a cross-check. The first, low, high and last labels for each metric became native dots. The dashed management benchmarks remain. Omitting the undisclosed intermediate values and shaded gap preserves numerical honesty but loses visual information. A durable product needs distinct support for approximate reference traces and for audited source observations. The bespoke two-panel treatment is not an automatic output of the generic workbook tool. Local review files are Observations.pptx and Against-Observations.pdf under corpus/research/r04.
