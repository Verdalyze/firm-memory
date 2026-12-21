# Soho House native deck: why it fails to render, what it leaves out

Deal: Soho House & Co, Morgan Stanley fairness book (accession 0001140361-25-035726, exhibit 16(c)(ii)). Native route
(`build_deck(route="native")`), generator `claude-sonnet-5-5` pinned, pack `xbank-v3b`. No judge calls. This is a
diagnostic on one deal plus a renderer stress test. It is not a registered experiment, and it does not touch the
frozen H25 renderer: every change below is either opt-in or applies only to inputs that used to raise.

## Summary

- **The 16 x 5 premiums table does not fit because of page shape and composition, not row density.** At the 7 pt
  floor our row pitch is 0.187 in. Morgan Stanley's page uses 0.177 in at about 7 pt, which is effectively the same.
  The bank's page is letter landscape (11 x 8.5 in, height/width 0.77); ours is 16:9 (0.5625). Both Soho specs
  render completely, with default settings, at the bank's page shape (`size=(1056, 816)`).
- **Two crash bugs are fixed for spec-valid input.** `n.a.` in a football field crashed `float()`. A long bold
  highlight cell beside other panels made `_wrap` return None and `len(None)` raised TypeError. Both fixes change
  only inputs that used to raise. A golden test pins default output to the frozen renderer, byte for byte, on all
  510 synthetic specs that rendered there.
- **New opt-in: `column_fallback=True`.** It puts the longest panel in a full-height column beside a stack of the
  others, the way the Morgan Stanley precedents page is laid out. It fixes the first Soho draft at 16:9, but not the
  second.
- **Football fields: `horizontal_bands=True` (existing) plus the n.a. fix take saved GPT specs from 12/24 failures to
  0/24**, and synthetic specs from 48.8% to 9.0%.
- **Depth.** The proxy section given as facts never states the $9.00 per-share price or the $4.91 unaffected price.
  The model back-solved the merger price as `6.33 * (100+42)/100 = 8.99`, which passed the receipt check, and on
  another slide marked the offer price as n.a. Most of the bank's analytical structure is absent: two-case bridges,
  the aggregate-value build, the sensitivity grid and the rationale bullets.

## 1. Why the 16 x 5 premiums table does not fit

Reproduced offline from the saved spec of the first attempt (`firm-memory-deck-soho-native/deck.spec.json`, slide 4:
panels 16 x 5 deals, 4 x 5 premium statistics, 2 x 3 implied value). No model call was needed.

| Vertical budget, 16:9 (7.50 in tall) | inches |
|---|---:|
| Header (title, subtitle, rule) ends at | 1.25 |
| Notes block (source plus 3 notes at 7 pt) starts at | 6.43 (block 0.47) |
| Body available for panels (less 0.12 gap) | **5.06** |
| Row pitch at 9 / 8 / 7 pt (line 1.2 x size plus 0.07 in cell padding) | 0.220 / 0.203 / 0.187 |
| Header row at 7 pt | 0.197 |
| Panel title | 0.247 |

Two layout passes are tried, and both fail:

1. **Side by side.** Widths are allocated in proportion to each panel's natural width at 9 pt: 4.23, 3.66 and
   3.22 in. At 7 pt the two 5-column tables need 4.39 and 3.82 in. They are 0.16 in short, because only the first
   column may wrap and it must keep at least 0.9 in. The Target and Acquiror columns, which are the wide ones, never
   wrap.
2. **Stacked.** Heights are weighted by rows + 2, giving slots of 2.99, 1.00 and 0.67 in. Each table needs 3.18,
   0.94 and 0.57 in at 7 pt, so all three overflow. The stacked total at the floor is 22 rows, 3 header rows,
   3 titles and 2 gaps = **5.83 in against 5.06 in**. That is 0.77 in over, and the error names the first panel.

**How the real page fits 16 transactions** (`...ciislide19.jpg`, 1056 x 816 px = 96 px/in, measured from row rules
and glyph extents):

| | Morgan Stanley p19 | our renderer at its floor |
|---|---:|---:|
| Row pitch | 17 px = 0.177 in (12.75 pt) | 0.187 in |
| Digit/cap height | 7 px = 0.073 in, so Arial at about 7.3 pt | 7 pt |
| Rows in the main table | 16 deals + 4 quartile rows, one header | 16, 4 and 2 in three tables, three headers, three titles |
| Page height/width | 0.77 (letter landscape) | 0.5625 (16:9) |

The bank does not use a denser table. It fits because (a) the page has 37% more relative height; (b) the quartile
statistics are summary rows of the same table, so there is no second title and header; (c) a spanner header ("Premium
Paid") keeps column heads to one or two words; and (d) a narrow left column holds the rationale bullets and the small
take-private table. A "dense 7 pt hairline" style would therefore not help. Pitch is already at the bank's density.

**Fixes tried, measured on the two Soho specs (slides rendered / 5):**

| Spec | 16:9 default | 16:9 opt-in (bands + column) | 4:3 default | 4:3 opt-in | letter 1056x816 default |
|---|---:|---:|---:|---:|---:|
| First attempt, 20 Dec | 4 | **5** | 5 | 5 | 5 |
| native-2, 22 Dec (this run) | 3 | 3 | 4 | 5 | **5** |

`column_fallback` fixes the first spec. The second spec's statistics table carries headers such as "10 Controlling
Holder Take-Privates: Unaffected", which need three lines in any side column. Its DCF slide (8 x 7, 9 x 4 and a
6-row labelled panel) does not fit at 16:9 in any arrangement. The smallest change that renders both specs as
drafted is to render at the source book's page shape. `render(size=...)` already supports that, and it needs no new
code.

## 2. Football-field robustness

`scripts/render_stress.py` generates deterministic specs. The football-field shapes were calibrated on the 24 saved
H25-GPT football-field specs: 52 of 87 groups have one row, the 90th-percentile basis is 79 characters, and 2 of 147
rows have n.a. Generated specs have 1–14 rows in 1–4 groups, long method names, markers, alt ranges, 0–4 lines and
2–5 notes, split about evenly between 16:9 and 4:3. Tables specs have 1–3 panels of up to 18 rows and 2–8 columns.
`real` replays every saved `*spec*.json` (70 H25-GPT native specs and 1 demo; the Claude H25 native runs left no
specs).

| Render failures | frozen default | frozen + bands | fixed default | fixed + bands | fixed + column | fixed + both |
|---|---:|---:|---:|---:|---:|---:|
| Synthetic football fields, n=400 | 195 (48.8%) | 77 (19.3%) | 178 (44.5%) | **36 (9.0%)** | 178 | 36 |
| Saved H25-GPT football fields, n=24, 16:9 | 12 | 2 | 12 | **0** | 12 | 0 |
| Synthetic tables, n=400 | 97 (24.3%) | 97 | 94 | 94 | **71 (17.8%)** | 71 |
| Saved H25-GPT tables, n=47, 16:9 | 3 | 3 | 2 | 2 | **1** | 1 |

Failure reasons:

- **Frozen default.** The vertical method band on short groups causes 0.24 in x 0.3–1.2 in "text does not fit"
  errors. The n.a. crash accounts for 27 synthetic failures and 2 saved specs (the KORE draft, twice).
- **Fixed + bands (36 left, all at 16:9).** 33 come from the basis line in the label column, a 2.73 in x 0.14–0.17 in
  box when there are 10 or more rows and a 60–85 character basis. The other 3 are "14 football-field rows do not
  fit". The bank solves the first case with taller rows and 3–4-line bases (p9). The next lever is to let a row's
  basis use the full row pitch, not just the space beside the bar.
- **Tables (71 left).** 48 are "table does not fit" errors and 23 are "labelled panel does not fit" errors. I did
  not break these down further.

**n.a. rendering.** A row with one missing end shows no bar, because a zero would invent an endpoint. It shows a
2 pt tick at the known end with its value, and "Low: n.a." or "High: n.a." on the open side. If both ends are
missing, the row shows "n.a." at the left of the plot. Markers, alt ranges and reference lines whose value is n.a.
are omitted.

**Byte identity.** `tests/fixtures/render_golden.json` holds digests (uncompressed parts) of the frozen renderer at
7c28b3b, computed from the frozen worktree itself. The test re-renders every spec that succeeded there (510
synthetic, plus EXAMPLE at 16:9 and 4:3) and requires identical output. I also checked the saved H25-GPT specs:
116/116 renders that succeeded at 16:9 or 4:3 are unchanged, and 2 more now render.

## 3. Analytical depth and design fidelity vs the real Morgan Stanley pages

**The run.** `<workspace>/firm-memory-deck-soho-native-2`. Six generator calls:
five slides in parallel and one retry. The calls took 12.6–26.3 s each, and spec generation took 31.7 s wall clock.
All specs passed `spec.check`. Rendering then failed exactly as before:
`table 'Selected Precedent Transactions, Newest First ($ in millions)' does not fit its panel (16 rows, 6 columns)`.
I rendered the saved spec offline at the bank's page shape with default settings. All 5 slides rendered;
render + PNG + PDF took 2.6 s. The outputs are `deck-letter.pptx`, `png-letter/` and `deck-letter.pdf`. The first
attempt's spec at 16:9 with both opt-ins is in `first-attempt-169-optin.pptx` and `png-first-169-optin/`.

**Analyses on the bank's pages vs the generated deck.** The "facts" column records whether the inputs are in the
proxy section given to the model (`Summary of Financial Analyses of Morgan Stanley` .. `General`).

| Bank page | Analysis | Generated deck | Inputs in facts? |
|---|---|---|---|
| p2 | $9.00 offer; premiums against 8 reference prices with the prices shown (adj. unaffected $5.16, unaffected $4.91, 1M/3M/6M VWAP, recent high/low, spot) | premiums in % only, no reference prices; the offer price is shown as "n.a." | % yes; the $9.00 offer, $4.91 and $5.16 are not stated |
| p2 | Aggregate value build: FDSO 198.2mm → equity $1,784mm → + net debt and NCI → AV $2,671mm → 20.2x / 15.4x / 12.9x EBITDA | absent | partly (shares, net debt, NCI, 12.9x) |
| p9 | Football field: 3 reference statistics above 4 methodologies; lines for unaffected, adj. unaffected, 1M VWAP and offer; analyst-average diamond; alt boxes | 7 rows, reference last; 2 lines, the "merger price" back-solved as 8.99; 1 alt box; SOTP midpoint 6.81 (in facts) | mostly |
| p9 | Price-to-metrics grid under the chart ($3–$11: premium, equity value, AV, LTM and 2025 multiples) | absent | no (needs the offer bridge) |
| p9 | Callout: each 100 bp of terminal margin ≈ $0.67/share | a sentence on the DCF slide | yes |
| p18 | Two-case bridge (Consensus 2025E vs Budget 2025B; low/mid/high multiple → EBITDA → AV → net debt → NCI → equity → FDSO → per share) | two ranges in a 2-row table, with the peer table above | Budget case yes (206, 884, 2, 198,189,010, 10.25–11.25x) |
| p18 | Rationale: anchor on Vail 9.6x, lease-heavy 7.5x below, asset-light >16x above, Costco aspirational | absent; Costco 33.4x listed without comment | partly |
| p19 | 16 deals with aggregate value, quartile rows in the same table; take-private table; implied range with the share price column | 16 deals plus a separate statistics table; implied range without the base price | yes |
| p21 | DCF build with actuals and segments; PV row at 12.8%; TV calc (345 x 10.25x = 3,535; 7.0% implied growth; 78.8% of AV); share price build to $9.45; WACC x exit multiple 5x5 grid | forecast years only; WACC derivation; assumptions as labelled text; no PV, TV arithmetic, price build or grid | partly (forecasts and WACC yes; PVs, $9.45 and the grid no) |

The deck covers the five analyses the bank used, but not the bridges between them, which are where the depth sits.
Some of that is a facts problem: the proxy summary omits the per-share price and most bridge figures. Some is a
spec problem: v1 has no column-group headers, no multi-case bridge and no commentary panel. In the projections case
the model could have built the bridge, but it did not.

**Design fidelity, from reading the PNGs against the bank pages.** Top five gaps:

1. **Whitespace distribution.** Stacked panels get height in proportion to row count, not to need. On slide 3 that
   leaves a band of about 1.5 in between the peer table and the implied-value table. On slide 1 three short panels
   leave the bottom 40% of the page empty. In the column fallback the right-hand stack floats with a gap. The bank
   packs content top-down and fills the left 25% with a rationale column.
2. **No spanner headers.** The bank groups columns ("Consensus Forecasts | Budget & Projections",
   "Premium Paid", "Applied Premium Range | Implied Share Price"). Our spec cannot express that, so the model writes
   headers such as "10 Controlling Holder Take-Privates: 1-Day". The result is two-line headers, wider tables and
   the 16:9 failure.
3. **Football-field polish.** The axis and end labels read "4.00" where the bank shows "$4.00", because the spec
   omitted `axis.format` and the renderer default has no currency. There are two reference lines where the bank has
   four, plus a marker. Reference statistics sit last where the bank puts them first. A blank gutter of about 1 in
   separates labels from the plot. The 8.99 "merger price" line visibly misses the 9.00 end of the analyst-target
   bar.
4. **Heavy labelled panels.** Slides 1 and 5 use navy-filled label cells: a dark block of 6 rows down the page. The
   bank never fills label cells. It uses light tints by bridge stage (blue, lavender, beige, green on p18) and red
   circles for the values carried to p9.
5. **Furniture and dates.** The footer date is the run date, "December 21, 2026", where the opinion date is August
   2025. Year checks exempt dates, so nothing catches this. There are no section numbers (the bank circles 1–4 to
   tie each page to the football field) and no "High / Low shown on p. 9" cross-references.

The things that work: the deal table on slide 4 (date, target, acquiror, value, premia, hairline rules, right-aligned
numbers) is close to the bank's table, peer sub-group rows on slide 3 match the bank's categories, and horizontal
bands on the 16:9 football field read cleanly with no label collisions.

## 4. Proposed experiment (not run): H26, bridge-capable specs

- **Hypothesis.** Spec v1.1 adds column groups (spanner headers) and a `bridge` panel (cases x low/mid/high, with
  stage rows and tints), and the prompt names them. On tasks whose bank page carries a bridge, sensitivity grid or
  reference-price table, this raises analytical-component recall over spec v1 without lowering render or receipt
  validity.
- **Design.** Paired, same tasks, same pinned generator, interleaved order. Use the set-R football-field and tables
  tasks with at least one such component (expected n ≈ 30). Fix the facts first in both arms: include the
  merger-consideration paragraph. Render at the source page's shape in both arms.
- **Primary metric.** Component recall against an inventory of each bank page. A coder who never sees the outputs
  codes the inventory from the images before generation. Each item is a named analysis plus its key figures, for
  example "two-case bridge, $6.19–$7.23 and $4.27–$5.12, net debt 884".
- **Secondary metrics.** Render success; `spec.check` pass after one repair; receipts whose formula back-solves a
  figure that is stated elsewhere in the proxy (the 8.99 case).
- **Decision rule.** Adopt v1.1 if mean paired recall gain ≥ 0.15 with a 95% paired-bootstrap CI excluding 0, the
  render-success drop is ≤ 5 points and the check pass rate is no worse. Otherwise keep v1 and record the null.

A zero-call precursor can run now: render the saved H25-GPT specs at 16:9 vs each source book's page shape and
count failures.

## What I could not verify

- The column fallback and n.a. rows have only been read from LibreOffice PNGs, not opened in PowerPoint.
- Font sizes on the bank page are inferred from cap height (Arial cap ≈ 0.716 em) on a 96 dpi JPEG, ±0.5 pt.
- The saved-spec replay uses only GPT drafts: the interrupted Claude H25 runs saved no specs. It counts 12/24
  football-field failures, where the coverage note counts 10/24 by historical attempt; I did not reconcile the two.
- `scripts/research_face.py` patches `_slide_xml` with a 4-argument function. That broke when `horizontal_bands`
  was added, before this work. I did not fix it.

Reproduce:

```sh
uv run python scripts/render_stress.py run 400
uv run python scripts/render_stress.py real corpus
uv run python -m pytest -q -p no:cacheprovider tests/test_render_pptx.py
```

## Retry, 22 December (product deck route; H25 is unaffected because its block runs from the frozen worktree)

Two changes to the deck route:
- **Layout fallback.** A layout that does not fit is now redrawn and never regenerated. The order is 16:9 default, then 16:9 with `horizontal_bands` and `column_fallback`, then letter landscape (1056×816) with both. `timing.json` records which one was used.
- **Deal terms.** The facts now start with the proxy's consideration sentences (`deal_terms`).

Offline, the failed native-2 spec fails both 16:9 attempts and renders on letter.

**Fresh regeneration** with pinned `claude-sonnet-5-5`:
- all 5 specs passed their checks on the first attempt, in 42.1 s;
- the deck rendered on the letter step;
- the 16-row precedent table, the quartile table and the implied-value table all fit on one page.

**Offer.** "$9.00" appears 8 times and "8.99" no times, against a back-solved 8.99 in native-2. The football field's reference lines now match Morgan Stanley's: $4.91 unaffected and $9.00 offer.

**Remaining problems:**
- **Inferred anchor.** The $4.91 unaffected price is still inferred. Its footnote says it was derived from $6.38 at a 30% premium and is "not separately stated". It happens to be correct, but under H26-strip's anchor rule it would be dropped.
- **Empty half-page.** The key-terms slide leaves the lower half of the page empty. The whitespace gap from the first study remains.
- **Missing analyses.** The two-case bridge and the implied-metrics strip are still absent; H26-strip addresses them.
