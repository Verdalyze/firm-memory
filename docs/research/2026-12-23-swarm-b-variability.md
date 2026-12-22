# Swarm B: layout variability within a bank, and compose.py

23 December 2026. No model calls. The question: can the same content and the same house template yield several
distinct compositions of bank quality, the way a bank's own deck varies page to page?

Reproduce:

- codes and statistics: `python scripts/swarm_b_variability.py [summary.json]`
  (codes in `docs/research/swarm-b/*.jsonl`)
- variants: `env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/swarm_b_compose.py OUTDIR`,
  run from the shared checkout so that `corpus/` resolves
- the run reported here: `<workspace>/firm-memory-swarm-b/v4/`
  (`summary.json`, PNGs, specs)

## 1. How a real deck varies (four banks, 79 pages coded by eye)

Every page of one deck per bank was coded on a fixed schema: kind, composition, panels, arrangement, split, numbers,
rows, empty share, emphasis devices and furniture. There was one coder per deck, coding by eye. Counts are
estimates, and the OCR sidecars were not used.

| | Morgan Stanley (Soho, ex16-cii) | Goldman Sachs (Select Medical, cxiii) | Citi (Ulysses, cxxv) | J.P. Morgan (Mango, c3) |
|---|---|---|---|---|
| pages / content pages | 27 / 22 | 19 / 16 | 21 / 15 | 12 / 9 |
| composition entropy (bits) | 2.33 | 2.91 | 1.87 | 2.06 |
| distinct arrangements | 7 | 9 | 10 | 7 |
| panels per content page | 1: 2, 2: 14, 4: 3, 5: 3 | 1: 5, 2: 5, 3: 4, 4: 1, 5: 1 | 1: 1, 2: 3, 3: 6, 4: 5 | 1: 1, 2: 3, 4: 4, 13: 1 |
| split ratios | 0.23 on 13 pages, 0.24, 0.26 x2, 0.78, 0.88 | 0.2 to 0.72, no mode | 0.33 to 0.57 (0.45 x4, 0.5 x3) | 0.5 x3, 0.48 to 0.88 |
| median empty share of content area | 0.05 | 0.10 | 0.15 | 0.15 |
| median numbers per page | 60 | 45 | 70 | 100 |
| same arrangement and split (pairs) | 53 / 231 (23%) | 7 / 120 (6%) | 4 / 105 (4%) | 1 / 36 (3%) |
| dominant composition | table + 23% commentary sidebar (9) | none: multi (4), table (3), chart + table (3) | multi-block (9) | table + table (4) |

**What stays fixed.** All four banks code 100% modal on these four items: title colour, title position, logo
position and font. The furniture is identical on every content page: header, rules, margins, footer, and the
notes position and type. So is the series palette, which encodes meaning. GS colours segments the same way on
pp. 4, 5 and 15. JPM gives each valuation method its own colour. Citi uses blue for the subject company and navy
for peers. Panel-header treatment is fixed too:

- GS: navy underline or pill
- Citi: rounded navy pill
- JPM: bold small caps over a hairline
- MS: blue bold title

**What varies** is the content band: arrangement, panel count, density and the emphasis devices. Emphasis devices
recur on most pages but in varying numbers:

- GS: yellow callouts and A–D badges
- Citi: dashed callouts, 0–5 per page
- JPM: mint key rows, dashed driver boxes and a red "FRO" stamp on 6 of 9 pages
- MS: circled badges, pastel key rows and red hand circles

**Variability is bank-specific, and it is lower than "random".** Morgan Stanley reuses one template: a 23% left
commentary sidebar, cut off by a grey rule, beside a table. That template covers 15 of 22 content pages, and 23% of
page pairs share both arrangement and split. Citi reuses templates in pairs (pp. 8/9, 11/12, 17/18) and keeps its
splits at 0.33–0.5. Goldman varies most, with 2.9 bits of composition entropy and no split mode. A realistic
generator should therefore draw splits from the bank's own modes, not from a uniform grid. compose.py does this
(`BANKS[...]["splits"]`).

## 2. compose.py

Content blocks go in (a slide spec v1 or v2) and spec v2 slides come out. The steps follow generate-then-select:

1. **Generate.** These rewrites change only where blocks sit, never the content. A test checks that every string
   is kept.
   - Panel rows: consecutive cuts of the panels, in reading order. A row holds up to 3 panels, or 4 when they are
     all grids.
   - A side column spanning every row, holding the commentary (left or right) or a narrow secondary table (right).
   - On football fields: the strip shown under the axis, as a table below the chart, or transposed in a side
     column. Reference groups can also be tabulated.
   - Row widths: by content, or snapped to the bank's own split ratios.
2. **Filter on hard constraints.** Each candidate is rendered in the house style, and its geometry is read back
   from the slide XML. It is rejected if:
   - it does not fit (the renderer raises);
   - its body type is below 7 pt;
   - a table frame overlaps another block;
   - a row of blocks leaves more than 10% of the width empty (orphan whitespace);
   - an empty horizontal band exceeds 15% of the content height;
   - side-by-side blocks end more than 15% of the content height apart (ragged; commentary columns are exempt);
   - a table is drawn wider than 2.2 times its natural width (stretched columns).

   `RELAXED` doubles these limits. It is used only to render extra candidates for the eye check.
3. **Score.** `1 - weighted mean` of these terms, each in 0..1 (weights in `WEIGHTS`):
   - |fill - bank fill|
   - empty band
   - ragged
   - row hole
   - edges off a 12-column grid
   - left/right imbalance
   - distance of block splits from the bank's splits
4. **Select.** Greedy max-min diversity, among candidates within 0.15 of the best score. The distance between two
   candidates adds three things: the L1 difference of their lead-block boxes, 0.5 if the family differs, and 0.1 per
   difference in block count. Pairs closer than 0.12 are never both returned, so k is an upper bound.

Renderer changes (opt-in, spec v2 only; `test_layout_keys_are_inert_in_v1`; golden test green):

- `width` on panels in a row
- slide `side` = {at, width, panels}: a column spanning every row. This closes the "spanning layouts" gap in the
  renderer-ceiling list, since the Citi bridge can now sit beside the grid block.
- football field `below` = {height, panels}

A football-field side column goes on the right only, because the chart's label column is fixed to the left margin.

## 3. Results on the four oracles and the five Soho slides

The variants are rendered in each bank's style at the real page shape. MS9 and MS19 use `morgan-stanley`, GS6
`goldman-sachs`, CITI14 `citi`, and Soho `morgan-stanley` at 1056x816.

| page | candidates | rejected: fit / stretch / orphan / ragged | strict pool | strict distinct picks |
|---|---|---|---|---|
| MS9 football field + strip | 10 | 2 / 2 / 0 / 3 | 3 | 2 (strip; strip as a table below) |
| GS6 DCF build + 3 grids | 35 | 18 / 0 / 16 / 0 | 1 | 1 (the bank's own arrangement) |
| MS19 precedents | 85 | 48 / 10 / 17 / 0 | 10 | 2 (23% sidebar; commentary on top) |
| CITI14 DCF + 4 grids + bridge | 378 | 375 / 0 / 0 / 3 | 0 | 0 (bridge beside build: ragged) |
| Soho 1 transaction overview | 7 | 0 / 2 / 5 / 0 | 0 | 0 |
| Soho 2 valuation summary | 4 | 0 / 2 / 0 / 1 | 1 | 1 |
| Soho 3 public comps | 5 | 4 / 1 / 0 / 0 | 0 | 0 |
| Soho 4 precedents | 20 | 13 / 3 / 2 / 0 | 2 | 1 |
| Soho 5 DCF | 20 | 9 / 2 / 3 / 0 | 6 | 2 |

Mean distinct strict-valid layouts per page: **1.0** (9 / 9). The target was 3–4. Fit removes most candidates. On
the content-light Soho pages, orphan whitespace and stretched tables remove the rest.

I looked at all 14 relaxed picks, one PNG each. The strict filter agreed with my eye on 12 of 14:

- **SOHO4-2: strict pass, eye reject.** A mid-page gap: the row spare is distributed as empty slot space.
- **SOHO4-1: strict reject (stretch 2.4x), eye accept.** A 5-column summary table at full width reads fine. The
  2.2x stretch limit is too strict for tables with 4 or more columns.

Defects seen on the PNGs that no constraint catches yet:

- **Spanner labels wrap into their rule.** "Applied Premium / Range" on a narrow column, MS19 v1 run. This is a
  renderer issue for agent D: a spanner should not wrap.
- **Over-wrapped label columns** in narrow slots (SOHO5-2, GS6 build beside a grid). It is legal at 7 pt+, but a
  banker would widen the column.
- **A short commentary column** leaves its lower half empty (MS19-2). Real MS sidebars run full height.

## 4. Is our variability realistic?

**Too little, not too random.** On the same content, our strict-valid variety is 1.0 layout per page.

The real decks cannot answer "how many layouts for the same content" directly. Each page carries different
content, so a bank picks one arrangement per exhibit. What the decks do show is how a bank varies:

- a small set of recurring templates (MS 23% sidebar on 68% of content pages; Citi template pairs);
- splits drawn from 2–4 modes;
- density held near a bank level (median empty 5% at MS, 10–15% elsewhere).

Measured against that:

- **Split realism.** Our picks use bank split modes by construction. MS19-2's sidebar is 0.33 of the content width
  against MS's 0.23; the 0.23 and 0.26 widths failed the hard constraints.
- **Composition entropy.** Our 14 rendered picks span 12 families. That is more than one bank's 7–10 arrangements
  per deck, but our candidates differ in arrangement only, while banks also change the exhibit type. Within one
  content set, ours is not too random: the hard filter leaves only arrangements a bank uses.
- **Duplicate measure (Codex's ≥80% box IoU).** On our variants, compared on lead-block boxes, 2 of the 6 pairs
  across pages with ≥2 picks are near-duplicates: MS9, where the chart is the same box with a strip or table
  below, and SOHO4. On real decks I could not measure box IoU, because the codes carry no boxes. The proxy,
  identical arrangement plus split rounded to 0.05, gives MS 23%, GS 6%, Citi 4% and JPM 3% of page pairs. MS is
  repetitive by design. A generator that drove MS's duplicate rate to zero would be less like MS, not more.

What blocks more variety is the renderer's fill behaviour, not the composer:

1. **No vertical fill in house styles.** House-style row pitch is exact (`air: 0`), so a short table leaves its
   slot's spare height empty. Content-light pages (Soho 1, 3) fail the band limit in every arrangement. Three
   levers would let more arrangements pass, all renderer-side: type up-scaling when content is short, a bank-range
   row-pitch band, and anchoring the spare at the page bottom rather than between rows.
2. **Tables stretch to their slot.** A narrow table cannot sit at natural width beside empty space, so it either
   stretches or leaves a hole. Banks right-align small summary tables under the main table's numeric columns. That
   needs a "align to columns of panel X" key.
3. **Fit dominates dense pages.** On CITI14, 375 of 378 candidates do not fit. The bank fits its content with 3%
   margins and 7 pt type in two-column notes.

## 5. Vocabulary check against Codex's Kestrel v2 deck (20 page forms, GPT-authored)

| status | Kestrel v2 forms |
|---|---|
| expressible now (6) | 2 commentary rail + transaction grid; 8 adjustment grid + crosswalk beside commentary; 10 cash-flow schedule beside assumptions; 13 DCF projection rail + grouped cases; 14 sources & uses + leverage stress; 16 five intervals with bid/ask, diamonds and aligned return strip |
| partial (6) | 3 columns + table + strip (strip only on football fields); 7 paired panels + strip (same); 9 2x2 history (2x2 of tables only, no charts); 11 numbered initiatives (no numbering badges); 17 IRR grid + aligned max prices (side table, not axis-aligned); 20 numbered resolutions (bullets, no numbers) |
| not expressible (8) | 1 architecture ribbon; 4 mix rings; 5 sensitivity bars; 6 loss bars; 12 payback line; 15 sweep and exit bridge; 18 sensitivity line; 19 calendar |

The missing vocabulary is chart kinds (bars, lines, rings, bridges) and badges, not arrangement. compose.py can
arrange any new panel kind the renderer draws, because it reads geometry back from the rendered XML.

## 6. Not verified

- The codes come from one coder per deck, by eye, with no second coder. The split and empty values are estimates.
- Accept/reject is my own eye, not a banker's. The eye counts were reported to the controller and are not
  recorded here.
- The PNGs come from LibreOffice only, not PowerPoint.
- The duplicate measure on real decks uses a signature proxy, not box IoU.
- The score weights are hand-set. They were not fitted by inverse optimisation, and I did not run the "real page
  beats perturbed copies" test.
- `_natural` for the stretch check uses the smallest font found in the frame. That is approximate for tables
  that wrap.

## Blind external review (added after Codex froze its verdicts, codex-034 and codex-035)

The 14 rendered picks were renamed at random (seed 20261222) and reviewed blind by three independent OpenAI contexts in Codex. The question was the banker one: fewer edits to fit the rest of this book? The key was revealed only after all three verdict sets were frozen. These are correlated model judgments, not human ones.

| Page | Blind id | Codex accepts | compose strict rules |
|---|---|---|---|
| CITI14 v1 | 605 | 3/3 | fail (no strict candidate; looser pick) |
| GS6 v1 | 294 | 3/3 | pass |
| MS19 v1 | 193 | 2/3 | fail (stretched side table) |
| MS19 v2 | 629 | 3/3 | pass |
| MS9 v1 | 320 | 1/3 | pass |
| MS9 v2 | 588 | 3/3 | pass |
| Soho 1 | 632 | 0/3 | fail |
| Soho 2 | 658 | 3/3 | pass |
| Soho 3 | 255 | 0/3 | fail |
| Soho 4 v1 | 758 | 2/3 | fail |
| Soho 4 v2 | 493 | 2/3 | pass |
| Soho 5 v1 | 197 | 1/3 | pass |
| Soho 5 v2 | 965 | 0/3 | fail |
| Soho 5 v3 | 778 | 1/3 | pass |

**Reading**
- **The hard rules recognise bad layouts.** All 3 unanimous rejects fail the strict rules, and 4 of the 5 unanimous accepts pass them.
- **The rules don't pick winners.** They agree with the majority on 8 of 14 pages, and the split pages are at chance. The objective filters well but does not rank.
- **Real variability is rare so far.** Two of the 9 content sets (MS19 and Soho 4) have two distinct variants that a majority accepts. MS9's two variants are near-identical in topology (all three judges said so), so they are one layout, not two.
- **Skeletons repeat across different content.** Judges called MS19 v1 / Soho 4 v2 and Soho 3 / Soho 1 the same skeleton. The enumerator reuses a few frames, which is the homogenisation risk the literature warns about, at deck level.
