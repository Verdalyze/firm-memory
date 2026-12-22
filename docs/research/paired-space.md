# Paired gaps on the archived native run

Exploratory follow-up, 22 December 2026. For the 28 surviving GPT-6.1 native renders in the [page anatomy study](2026-12-22-page-anatomy.md), match each PNG by accession and image stem to its original EDGAR JPEG. Join the existing real and gpt_native records by exact ID. No other rendered arm, judgment, new generation or preference observation. The seven missing set-R renders remain missing. The comparison is page-matched by assignment. The underlying analyses and inputs can differ.

Use the [interior gap measure](space-probe.md) with 8% × 5% windows. Report median empty-window percentages by arm and the median of paired changes in percentage points. The latter need not equal the difference between the first two. Within issuer, take each median before summarizing across issuers. All groups below except the issuer row summarize individual pairs. The final two columns give median paired changes in visual panels and estimated numeric tokens using the [existing codebook](protocols/page-anatomy-codebook.md). Numbers include axis ticks and periods and are approximate above 30.

| Group | Pairs or issuers | Larger gaps | Original % | Render % | Change pp | Panels | Numbers |
|---|---:|---:|---:|---:|---:|---:|---:|
| Issuer medians | 12 | 11 | 16.66 | 53.56 | +31.28 | −1 | −62.5 |
| All pairs | 28 | 26 | 15.70 | 51.45 | +30.87 | −1 | −27.5 |
| Fewer panels | 21 | 21 | 11.93 | 51.16 | +33.85 | −1 | −45 |
| Same or more panels | 7 | 5 | 44.72 | 55.69 | +17.30 | 0 | −15 |
| Fewer numbers | 22 | 22 | 14.13 | 51.45 | +33.37 | −1 | −52.5 |
| Same or more numbers | 6 | 4 | 26.27 | 51.69 | +13.37 | −0.5 | +9.5 |
| Both fewer | 18 | 18 | 11.79 | 51.22 | +34.57 | −1 | −87.5 |
| DCF | 7 | 7 | 3.60 | 52.42 | +49.99 | −1 | −220 |
| Football field | 6 | 5 | 15.94 | 49.22 | +33.25 | −2 | −22.5 |
| Precedent transactions as coded | 8 | 7 | 15.21 | 46.14 | +23.65 | −1 | −12.5 |
| Trading comps | 4 | 4 | 36.84 | 58.54 | +19.26 | −0.5 | −27.5 |

The other three categories have one example each. All 28 raw pairs appear below. Raising the edge threshold from 35 to 55 gives +32.67 pp across pairs. The 26 observed increases imply 26–33 increases out of 35 if every failed task had received a render.

## Exceptions and limits

Visually inspected four pairs. On g10665dsp037 the original is a sparse premiums summary, despite the archived precedent tag. A transaction table reduces gaps by 23.3 pp while changing the question. Keep the original assignment and flag this as a mismatch. On g60092stamp030 the candidate adds method labels beside a range plot and the gap share drops 9.5 pp. These two originals are already sparse and both candidates show more numbers.

On g847314g68g08 two separated tables replace bars, transaction logos and a commentary band. The gap share rises 47 points despite an extra ten estimated numbers. On g847314g00g09 the DCF loses its annual build and sensitivity matrix, leaving most of the page below three short blocks unused (+69.7 points).

Source density differs sharply between loss groups. A dense original offers more opportunity to lose information. The coding itself partly defines panels through gaps. No causal estimate follows. In particular, a numeric count change is not proof of factual omission. Review whether the analytical question, period grid, derivation and sensitivities survived before adjusting type size or padding. Do not invent figures to meet a density target.

## Raw assignment pairs

Run `python scripts/paired_space.py` in the environment used for the [gap study](space-probe.md). Two runs printed identical results. Digest over matched image hashes and the corresponding coded records is `ed4d956acf0abbdade936806c3c57c97688d0008c307410a896fe14f6e4ffcf0`. Fields are ID, issuer CIK, archived task, original %, native %, paired change in pp, panels original/native, numeric tokens original/native. Rounded changes are calculated before rounding the arm values.

```
0001104659-26-043531-tm2611660d2_ex99-cxiiiimg005 1320414 football field 6.5 48.8 +42.4 3/1 60/30
0001104659-26-043531-tm2611660d2_ex99-cxiiiimg006 1320414 DCF 1.8 70.2 +68.4 4/3 290/12
0001104659-26-043531-tm2611660d2_ex99-cxiiiimg008 1320414 precedent transactions 11.9 57.4 +45.5 2/1 40/30
0001104659-26-063825-tm2611054d2_ex99-c3img005 1876183 football field 24.7 57.6 +32.9 3/1 80/20
0001104659-26-063825-tm2611054d2_ex99-c3img007 1876183 DCF 11.6 51.3 +39.6 3/2 500/12
0001140361-25-035726-ny20055352x2_ex16-ciislide19 1846510 precedent transactions 4.2 38.1 +33.9 4/1 110/85
0001140361-25-035726-ny20055352x2_ex16-ciislide9 1846510 football field 13.3 37.1 +23.8 3/1 150/35
0001140361-26-014631-ny20068726x2_excxiislide17 1855457 trading comps 27.8 71.5 +43.7 2/2 70/30
0001140361-26-014631-ny20068726x2_excxiislide19 1855457 DCF 2.4 52.4 +50.0 4/3 150/12
0001140361-26-034886-ny20080231x2_exc12-img13 2002473 football field 15.9 51.2 +35.3 2/1 45/30
0001140361-26-034886-ny20080231x2_exc12-img20 2002473 dividend discount model 46.0 74.9 +28.9 1/1 25/10
0001140361-26-034886-ny20080231x2_exc8-img06 2002473 precedent transactions 34.1 51.6 +17.5 2/1 75/60
0001140361-26-039675-ny20082659x2_ex99-c6img15 1781755 DCF 4.0 70.3 +66.3 3/2 220/12
0001140361-26-039675-ny20082659x2_ex99-c6img17 1781755 precedent transactions 17.8 39.4 +21.6 2/1 95/50
0001193125-25-230454-g10665dsp033 912463 trading comps 44.7 55.7 +11.0 1/1 40/25
0001193125-25-230454-g10665dsp037 912463 precedent transactions 87.9 64.7 -23.3 1/1 6/15
0001193125-26-067535-g95008ex99_c2p25g1 1866368 precedent transactions 14.9 40.7 +25.8 2/2 90/15
0001193125-26-067535-g95008ex99_c2p26g1 1866368 DCF 7.4 29.6 +22.2 5/3 230/10
0001193125-26-073346-g60092stamp030 355019 football field 55.4 45.9 -9.5 1/1 25/35
0001193125-26-073346-g60092stamp052 355019 trading comps 36.3 50.8 +14.6 4/1 170/50
0001193125-26-142359-g847314g00g06 1853513 football field 16.0 49.6 +33.6 3/1 25/25
0001193125-26-142359-g847314g00g09 1853513 DCF 3.6 73.3 +69.7 4/3 200/15
0001193125-26-142359-g847314g68g08 1853513 precedent transactions 6.8 53.8 +47.0 3/2 30/40
0001193125-26-362085-g75151ex16cxxvp14g1 1739566 DCF 1.9 45.3 +43.4 4/3 260/15
0001193125-26-362085-g75151ex16cxxvp18g1 1739566 trading comps 37.4 61.4 +24.0 3/2 30/20
0001193125-26-377697-g75849dsp125 703604 valuation summary 36.5 53.8 +17.3 1/1 15/15
0001193125-26-377697-g75849dsp134 703604 precedent transactions 15.5 24.9 +9.4 2/1 60/75
0001193125-26-377697-g75849dsp141 703604 premiums paid analysis 21.1 47.4 +26.3 3/1 45/35
```
