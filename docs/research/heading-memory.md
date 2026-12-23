# What should an agent remember about a heading?

23 December 2026. Exploratory [V09 study](protocols/V09.md), with [a separate external test](heading-transfer.md). The visible heading on a published page is evidence about that export. It cannot establish that a banker prefers the design or that the font will be available when regenerating it.

## What masking kept

All 115 verified PDFs supplied 169 distinct, mapped page observations. The historical 107 feed transfer. All 62 fiscal 2026 target pages, 24 from [V07](role-index.md) and 38 complete comparisons from [V08](role-absence.md), had one verifiable native headline. All were top-left, none italic. The original answer key was held until two replays from source matched. An independent model reader agreed on 22 of 22 sampled subjects, pages, faces, colors, sizes, slants, origins and PDF bold flags. Three of those PDF flags disagree with the embedded weight class. Location means a first substantive baseline origin within one percentage point on **each** displayed dimension. Full style also requires face, weight class converted to bold or regular, italic flag, RGB and point size within 0.5 pt.

| Measurement | V07 origin / style of 24 | V08 origin / style of 38 | Total origin / style of 62 |
|---|---:|---:|---:|
| Largest visible native span | 21 / 18 | 31 / 25 | 52 / 43 |
| Geometry alone | 21 / 18 | 32 / 26 | 53 / 44 |
| Add letter count | 21 / 18 | 29 / 23 | 50 / 41 |
| Add cross-page frequency | 21 / 18 | 32 / 26 | 53 / 44 |
| Both additions | 21 / 18 | 29 / 23 | 50 / 41 |
| No native spans supplied | 0 / 0 | 0 / 0 | 0 / 0 |

The full arm lost three origins and three full styles to geometry. The count of letters alone accounted for all three. Frequency had zero net effect both with and without letters. Each nonempty method supplied all 62 predictions. Passing a completely empty span list caused all 62 to abstain. That is a missing-input control. The [visible document may still expose the content](vintage-masking.md).

Replacing characters by neutral members of their classes **after PDF layout extraction** produced exactly the same measurements on 169 of 169 mapped pages, including all downstream predictions. This does not simulate changing the font or reflowing a redacted document. Class counts, geometry, face names, colors and source identifiers can reveal information. Restrict them to their permitted context. No privacy guarantee follows.

## Three distinct failures

1. In [CIBC Q1 p29](https://www.cibc.com/content/dam/cibc-public-assets/about-cibc/investor-relations/pdfs/quarterly-results/2026/q126presentation-en.pdf#page=29) a short red 18 pt heading came before a longer 16 pt gray statement. Extra credit for length displaced the heading in all three quarters. The [raster check](title-support.md) independently found a similar problem. Repetition of the wrong element can look consistent.
2. On [Laurentian Q1 p14](https://assets.ctfassets.net/b5xlbty9p8dy/3qmG4cOWkdZkVW7w7L9IIE/7bab1ee2fd9c0e7c17a8c35381dd97ef/investor-presentation.pdf#page=14) the section starts near 1.94% of page width and the colored subject near 27.90%. The main search anchored at the section in nine of nine cases. Retain both treatments when present. An agent must never invent the section.
3. On [Scotiabank Q1 p10](https://www.scotiabank.com/content/dam/scotiabank/corporate/quarterly-reports/2026/q1/Q126_Investor_Presentation_vR.pdf#page=10) and eight other exhibits, the PDF bold flag is off despite an embedded weight of 800. Three Q1 font names have an unusual prefix. Using only PDF flags as the scoring definition would change geometry from 44 to 50 correct full styles, and both additions from 41 to 47. Preserve the PostScript name and physical weight where verifiable. A binary flag is insufficient for semibold and display faces.

I checked the 21 full-arm mistakes against the page images. A post-hoc repair on this development set used the measured geometry, recorded a separate recurring two-color prefix, checked the embedded weight, and used the embedded PostScript name to confirm unusual prefixes. Geometry alone gave 44, the prefix change alone 53, the font change alone 53 and both 62 full styles. These pages supplied the repair hypotheses. Keep the [external results](heading-transfer.md) separate.

## What did age add?

For each target, use only earlier observed examples. Within a publisher and role choose a jointly observed modal combination, breaking ties toward the latest. The different-role control uses the latest example from the first other mapped role in sort order. It is a check on using a firm's generic heading, not an optimized competing retriever. All 62 had prior evidence. The first role set provided eight to fourteen earlier observations per target. The second had only one to three, so it cannot distinguish four quarters from unrestricted history.

| Input to selection | Same role, full history | Same role, four quarters | Latest same role | Latest other role |
|---|---:|---:|---:|---:|
| V07 original both, 24 | 12 | 16 | 16 | 9 |
| V08 original both, 38 | 18 | 18 | 19 | 15 |
| V07 with development changes, 24 | 18 | 22 | 23 | 15 |
| V08 with development changes, 38 | 33 | 33 | 34 | 27 |

Four quarters gained four matches on the longer series. They were precisely National Bank and TD in Q2 and Q3. The other six issuers tied. The issuer-average difference is +16.7 points, with a descriptive 95% publisher bootstrap interval from 0 to 33.3 points across eight publishers, 10,000 draws with seed 20261223. Holding the original training pool fixed through 2025Q4 gives 12, 12 and 15 for V07 full, four and latest. The comparison depends on observing new issues as they arrive.

**Controlling for canvas removed the entire measured four-quarter gain.** As an exploratory check we restricted both histories to the latest earlier same-role dimensions, allowing less than 1 pt difference on each axis. The original detector yielded 17 of 24 in both arms and the repaired detector yielded 24 of 24 in both. No target canvas was consulted. Nine of 24 had multiple earlier dimensions, confined to CIBC, National Bank and TD. Missing or changed business measures in the underlying role tests do not become supported because the type is familiar.

- Compare National Bank's [Q3 2025 p22](https://www.nbc.ca/content/dam/bnc/a-propos-de-nous/relations-investisseurs/resultats-trimestriels/2025/presentation-q3-2025.pdf#page=22) with [Q4 p28](https://www.nbc.ca/content/dam/bnc/a-propos-de-nous/relations-investisseurs/resultats-trimestriels/2025/presentation-q4-2025.pdf#page=28). A 720 × 540 red appendix heading and wide lower chart changed to a 960 × 540 page with a 27 pt heading and the chart in a separate right column.
- Compare TD's [Q3 2025 p12](https://www.td.com/content/dam/tdcom/canada/about-td/pdf/quarterly-results/2025/q3/2025-q3-quarterly-results-presentation-en.pdf#page=12) and [Q4 p11](https://www.td.com/content/dam/tdcom/canada/about-td/pdf/quarterly-results/2025/q4/2025-q4-quarterly-results-presentation-en.pdf#page=11). It moved from 720 × 540 to 960 × 540, changing relative spacing while retaining a green headline.
- Equinor shows why the newest page is not always the best prior. Its [Q4 2025 p25](https://cdn.sanity.io/files/h61q9gi9/global/74368cc3c5227cb39c30d700443c4b37fd49b2cb.pdf#page=25) used a heavier face and shifted the baseline. The following [Q1 p12](https://cdn.sanity.io/files/h61q9gi9/global/929e4e69128a3125a0515f0b03647e90d3aa6da9.pdf#page=12) returned to the earlier face.

Use recency as a selectable filter. Test within-role and within-canvas evidence before retiring history. Keep superseded materials available for explicit historical work. There is no rule here for changing an approved standard.

## Replay

```sh
PYTHONPATH=src:. python -m scripts.design_heading bank-paths.json industrial-paths.json > local.jsonl
PYTHONPATH=src:. python -m scripts.design_heading bank-paths.json industrial-paths.json --neutral > masked.jsonl
```

Use [V06 manifest mappings](protocols/V06.md), Python 3.13.14 and PyMuPDF 1.26.7. Each path file maps public SHA-256 to a path relative to its own folder. Replay `9f2f0a5` and join the 62 labels to results by file hash and physical page. Compare as specified in [V09](protocols/V09.md). Baseline and neutral hashes start `8b2dd97a4b2f`. The key starts `085a1ef7011c` and the secondary sample `c77dfa18c31d`. For the post-hoc check call `scripts.heading_transfer.examine` at `cee59ee` on the same map and use the joint style instead of the original both arm before transfer. Repeated measurement hash starts `4e1de21b1da6`. Raw labels and originals remain local.
