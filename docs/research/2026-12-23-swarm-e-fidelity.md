# Swarm E: a design-fidelity yardstick, validated on real pages only

23 December 2026. Branch `swarm-e`. Code: `src/firm_memory/fidelity.py` (`features`, `style_distance`, `layout_distance`, `set_distance`, `auc`, `progress`) and `scripts/fidelity_validate.py`. Outputs go to `<workspace>/firm-memory-fidelity/` (`features.json`, `validation.json`, `judge.json`). Model calls: 40 of the 40 budgeted (pinned `claude-opus-5-5`, through `llm.ask`), no generator calls. No H25 outcome metric (p_ai, content, pair) was read or computed.

```
env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/fidelity_validate.py validate --corpus <checkout>/corpus
env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/fidelity_validate.py judge --corpus <checkout>/corpus      # 40 calls
env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/fidelity_validate.py folder --corpus <c> --dir <candidates> --refs <real pages of the template>
```

The `folder` command scores any folder of PNG or JPG pages against any folder of real reference pages, whether or not they are in the corpus. It is ready for Codex's controlled older-vs-revised deck pair.

## Summary

1. **There is no single "bank house style" across deals for two of the six banks.** Goldman Sachs and Morgan Stanley pages from different filings are no closer to each other than to other banks' pages. For GS the ceiling is 0.458 and the floor 0.474; for MS the ceiling (0.554) is worse than the floor (0.493). The pages show why. One GS book (Bumble, 0001193125-26-495326) is co-branded on the client's yellow template. The other two GS books use different title, logo and footer systems. The Opus judge agrees: it called both cross-filing GS pairs that involved the Bumble book "different house". **The reference unit has to be the template (one bank's pages in one filing), not the bank.** Kroll (which absorbs the "Duff & Phelps" labels; same firm), Moelis and Centerview do keep one style across deals.
2. **At the template level, the style distance works.** Pairs of pages from the same filing are closer than cross-bank pairs with AUC 0.91. The AUC is still 0.91 when the two same-filing pages are of different page types and the cross-bank pair is of the same type. So the score follows the house, not the page type. At the bank level (other filing) the AUC is 0.69 and top-1 bank identification is 51% (chance 17%).
3. **The measure passes the colour controls, mostly passes the size control, and is nearly blind to small geometric damage.** On 18 real pages it gave these median shifts, in % of floor→ceiling: greyscale −45 (all 18 negative), rotated palette −39 (all negative), 1600 px resample −1. A 400 px resample shifts the score by −16 (range −127 to +31) because thin rules vanish. A title pushed down 4% of the page shifts it by only −6, and a jittered body by −5.
4. **The candidates score below the real pages.** Each candidate is scored against its target's own template, with the target page left out. Real target pages score a median of 108% (IQR 93–121). The fresh H25 run-1 HTML candidates score a median of 41% (IQR 8–60; 27 of 35 scorable; 25 of 27 below their real target). The house-style oracles score 49–102%; their navy versions score −9 to 45%.
5. **The Opus judge beats the objective score on "same house?"** Its accuracy is 92.5% and its AUC 0.999, against 0.675 and 0.77 for the style distance on the same 40 pairs. They agree on 70% of pairs. The judge reads logos and wordmarks: every one of its reasons cites the logo, wordmark or firm name together with style cues. So it is an upper bound for brand recognition, not a clean style judge.

## The feature vector (`fidelity.features`, stdlib + `sips`, 800 px wide)

| group | features | in style distance? |
|---|---|---|
| header | title top, title height, title core colour (existing `heading` probe) | yes |
| rules | first rule in the top 30%, last rule in the bottom 25% (a row with a continuous ink run ≥ 40% of the width, ≤ 0.6% of the height thick), counts in the head and foot zones, body-rule count | head and foot: yes; body: no |
| margins | first and last column with ink in ≥ 1% of rows | yes |
| type | median text-line height (row runs per vertical third, 1.2–5% of the height) | yes |
| palette | chromatic share; 24-bin hue × lightness histogram of chromatic ink (max−min ≥ 40) | yes |
| grid | share of line starts on the 3 most used left edges (0.5% bins) | yes |
| number proxy | the same for line ends (right-aligned number columns; it cannot read digits) | no |
| density | `dark`, `gap`, `bands`, `lower` (existing `measure`) | no |
| layout | 16-bin row and column ink profiles | no (layout distance only) |

**Style distance** is the mean of bounded terms: for each scalar, |Δ| / spread, capped at 3 spreads and scaled to 0–1. Missing against present scores 1. The title colour term is RGB distance / 441.67, where 0.25 = 1. The palette term is half the L1 distance between the hue histograms. Spreads are the pool's own IQR/1.35. They are label-free and frozen in `validation.json`. Terms are weighted equally, and nothing was tuned to the bank labels. **Layout distance** is the mean of the row-profile and column-profile half-L1 distances plus the `dark` and `gap` differences. **Set distance** is the median style distance to a reference set. The score is `progress = 100 × (floor − d) / (floor − ceiling)`.

## Validation data (real pages only)

Six banks with ≥ 3 non-cover pages in each of ≥ 2 filings: Goldman Sachs (24 pages, 3 filings), Morgan Stanley (19, 3), Centerview (23, 3), Moelis (16, 2), Citi (14, 2), Kroll/Duff & Phelps (24, 3). That is 120 pages, up to 8 a filing, evenly spaced. Cover, divider, contents, agenda and disclaimer pages are excluded. Evercore, CIBC, Houlihan Lokey, Leerink, Barclays, Jefferies, PJT and William Blair each appear in only one filing, so they cannot give a cross-deal test. J.P. Morgan falls short of 3 pages in its second filing.

### (a) Bank and template identification

| test | AUC (lower distance = same) |
|---|---|
| same filing vs cross-bank, page pairs (403 vs 5953) | **0.91** |
| same bank, other filing vs cross-bank (784 vs 5953) | 0.69 |
| page vs each bank's reference set (own filing left out), pooled | 0.71; top-1 51% (chance 17%) |
| layout distance, same bank vs cross-bank | 0.62 |

Median style distance: same filing 0.24, same bank other filing 0.40, cross-bank 0.48.

Per-feature AUC (same bank other filing vs cross-bank, each feature alone): palette 0.78, title colour 0.77, title height 0.70, margins 0.64, `dark` 0.62, title top 0.61, chroma share 0.61, left-edge alignment 0.53, rules 0.50–0.56, line height 0.49. **Colour carries the score; rules and line height add almost nothing at bank level.** Line height is likely too coarse at 800 px. Rule detection misses dashed, coloured and short rules.

### (b) Invariance to layout

Pages of different types from the same filing are still closer than same-type pages from different banks: AUC **0.91**. Medians are 0.24 vs 0.49. Across filings of the same bank the AUC is 0.69, the same as without the type control, so page type is not what drives it. Layout distance barely separates same-type from different-type pairs (AUC 0.58): slide-type labels are coarse, and 16-bin profiles are crude.

### (c) Ceiling and floor

Bank level: ceiling = a page against its bank's pages in other filings; floor = other banks' pages against them.

| bank | top-1 | ceiling | floor | usable? |
|---|---|---|---|---|
| Kroll / D&P | 24/24 | 0.181 | 0.471 | yes |
| Moelis | 10/16 | 0.307 | 0.478 | yes |
| Centerview | 17/23 | 0.425 | 0.517 | narrow |
| Citi | 7/14 | 0.427 | 0.466 | narrow |
| Goldman Sachs | 2/24 | 0.458 | 0.474 | **no** |
| Morgan Stanley | 1/19 | 0.554 | 0.493 | **no** (ceiling above floor) |

Template level, used for all candidate scores below: the references are the bank's pages in the target's filing (up to 16), with the target left out. Ceiling = each reference against the others. Floor = 60 pool pages from other banks against the references. On the four oracle templates the ceilings are 0.19–0.24 and the floors 0.47–0.48, a usable span.

### Robustness controls (Codex): 3 real pages a bank, scored against the rest of their own filing; Δ in % of the span

| bank | 400 px | 1600 px | greyscale | palette rotated | title −4% | body jitter |
|---|---|---|---|---|---|---|
| Goldman Sachs | −17 | −4 | −47 | −39 | −9 | −3 |
| Morgan Stanley | −60 | −2 | −51 | −38 | −5 | −12 |
| Centerview | 0 | −2 | −18 | −15 | +2 | −5 |
| Moelis | +21 | +1 | −40 | −38 | −17 | −5 |
| Citi | −40 | −11 | −58 | −65 | −9 | −14 |
| Kroll | −2 | 0 | −41 | −42 | −5 | −3 |

(Medians per bank; all 18 pages are in `validation.json`.) Size: upsampling is invariant. Downsampling to 400 px is not, because 1 px rules and thin type disappear. **Do not score images narrower than about 800 px.** Greyscale: every page moves toward the floor, so palette is not under-weighted. Centerview moves least (−18) because its template is nearly monochrome. Real-vs-perturbed: colour perturbations are caught. A 4%-of-height title shift and broken left alignment are mostly missed. The title-top spread across the pool (0.05) is wider than one template's variation, and the alignment feature is weak (AUC 0.53).

## Model-judge calibration (40 Opus calls, real pages only)

There were 40 pairs: 14 same filing, 13 same bank in another filing, 13 cross-bank. The prompt asked whether the two pages come from the same bank's house template, judged on visual house style only. The reply was JSON with `same`, `confidence` and `reason`.

| | judge | style distance (2/3-quantile split) |
|---|---|---|
| accuracy | **0.925** | 0.675 |
| AUC | **0.999** | 0.77 |
| same filing called same | 14/14 | median d 0.26 |
| same bank, other filing called same | 10/13 | median d 0.41 |
| cross-bank called same | 0/13 | median d 0.45 |

Judge and objective agree on 70% of pairs. The three "same bank" pairs the judge called different are two GS pairs that cross the client-branded Bumble book and one MS pair across two different MS layouts. Those are arguably right: they support finding 1. **Caveat:** the judge sees logos. Its reasons name the wordmark or firm every time, so the judge measures brand recognition plus style. We have no logo-free judge test. Masking logos generally is not possible with these tools.

## Candidates (style only)

House-style oracles (`firm-memory-house-style/`), each against its target's template, with the target left out:

| page | refs | ceiling | floor | real target | styled (house profile) | navy |
|---|---|---|---|---|---|---|
| MS9 (Morgan Stanley) | 16 | 0.220 | 0.477 | 85% | **55%** | 7% |
| MS19 (Morgan Stanley) | 15 | 0.225 | 0.472 | 108% | **78%** | 1% |
| GS6 (Goldman Sachs) | 15 | 0.194 | 0.474 | 93% | **102%** | 45% |
| CITI14 (Citi) | 15 | 0.243 | 0.469 | 79% | **49%** | −9% |

The house profiles move every oracle 48–77 points toward the template. **This is in-sample:** each profile was measured on 3 pages of these same filings. `MS9-in-JPM` is not scored; there is no J.P. Morgan target page and JPM has no usable reference set.

H25 run-1 HTML candidates (`claude-sonnet-5-5-xbank-v3b-20261221235209/*.jpg`, the size-matched JPGs): 27 of 35 are scorable. The other 8 have no bank label or fewer than 3 reference pages; 2 of them are KBW. Candidates score a median of **41%** (IQR 8–60), against 108% (IQR 93–121) for the real target pages. 25 of 27 are below their target. By bank: William Blair 53–87, Ardea 78, BofA 79, JPM 43–69, Centerview 35–61, GS 29–64, PJT 20–52, Morgan Stanley −14 to 55, Perella −33 to 41, Citi −24 to 38, Solomon −16 to 16. This is a style score only. It says nothing about content or realism, and those H25 outcomes stay blind.

## What the score misses (it is a proxy; humans decide)

- **Typeface, weight, case, italics and kerning.** Only title height and colour are seen. A Gill Sans template rendered in Arial scores as a match.
- **Logos and furniture as objects.** A logo is colour and ink, not identity. Badges, callouts, confidentiality stamps and footer bars count only through palette and rules.
- **Fine geometry.** A 4% title shift and broken alignment are nearly invisible. Margins use the extreme inked column, so one stray mark moves them. Dashed and coloured short rules are missed.
- **Content and chart grammar.** Whether the chart is the right kind, whether the numbers are right-aligned and correct, and whether the page reads as a banker's page are outside the score. The `right_align` proxy cannot tell digits from text.
- **Resolution.** Below about 800 px the rule and line features degrade (400 px control: up to −127 points).
- **Small reference sets.** Ceilings rest on 14–16 pages of one filing. The bank level is unusable for GS and MS.
- **No human anchor yet.** Published style and aesthetic proxies reach Spearman 0.53–0.71 with human preference, against about 0.85 between humans (SlidesGen-Bench, PPTEval; see `docs/research/literature/layout-generation.md`). Expect ours to sit in that band or below, until the blind human ratings (Addendum H) say otherwise. The Opus judge (accuracy 0.93 here) is a stronger "same house" detector than this score, but it reads logos.

## Not done; next steps, by expected value

1. Correlate `progress` with the blind human ratings once they exist (Spearman, against the 0.85 human ceiling).
2. Template-local spreads: each feature's spread inside the reference set, not across the pool. This should catch title shifts and margin drift, which matter most for replication.
3. SlidesBench-style element matching against the nearest real page: element boxes, Max-IoU, CIEDE2000 colour. Alignment and overlap metrics would be reimplemented from the papers' formulas (the const_layout code is AGPL; not copied).
4. A per-template binary checklist, as in PresentBench: logo block, title rule, footer rule, palette families, page-number position. It can be derived from the house-style profiles.
5. A logo-masked judge run to separate style recognition from brand recognition.

> Wave 4 X (fidelity v2) recomputes this document's style % numbers and reports which conclusions flip: `docs/research/2026-12-23-wave4-x-fidelity-v2.md`.
