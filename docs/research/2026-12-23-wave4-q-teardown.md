# Wave 4 Q: reconstruction teardown of 20 real bank pages

23 December 2026. Branch `wave4-q` (from `research/benchmark-validity`, wave 3 N merged in before any render, so
before and after draw in the same fonts). Protocol, registered before any data: `docs/research/protocols/Q-teardown.md`.
Driver: `scripts/wave4_q_teardown.py` (`transcribe`, `verify`, `render`, `diff`, `compare`, `sheet`, `holdout`).
Outputs: `<workspace>/firm-memory-wave4-q/` (`<KEY>/spec.json`, `before.png`,
`after.png`, `diff-before.json`, `diff-after.json`, `compare.txt`, `holdout.json`, and one contact sheet per page,
`sheet-<KEY>.png`: real | before | after). Model calls: **21 of 40** (`claude-sonnet-5-5`, transcription only). No
judge call. Fixes frozen at commit `f6b0143`, before the 8 test pages had an after render.

## Summary

1. **The largest cause is not style. Real pages' own content does not fit our renderer.** Of 20 real pages
   transcribed into spec v2 and drawn in their bank's profile, 11 raised "does not fit" at the house type and 7
   never drew at any size down to 50%. Density, type and rules are second-order next to that.
2. **The second cause is a table packed at the top of the page.** Real pages spread table rows down to the
   notes. Ours kept the house row pitch and left the rest empty (JPM comps: empty band 0.39 of the page; Centerview
   comps 0.38). The renderer already had the knob (`body.justify`); only 3 of the 4 hand profiles set it and no
   auto profile did.
3. **Auto profiles describe a smaller page than the bank uses.** On 5 of the 6 auto pages that carry notes the profile's
   content bottom sat 0.05 to 0.15 of the page height above the target page's own notes (it is the median notes top of
   the reference pages, so one reference page with long notes shrinks every page). Notes type came out at 1.1 to
   1.5 times the body type on 2 of the 5 auto filings (Kroll, Moelis).
4. **Opt-in fixes** (profile field `fit`, `table.subtotal_fill`, `house.teardown`, `house.variants(max_gap=)`):
   pages that raise fall from 11 to 5 of 20, pages that never draw from 7 to 3, and the layout distance to the
   original falls on the pages measured both times (median 0.239 to 0.196; 6 better, 2 worse, 5 unchanged).
5. **The registered primary target was missed.** Defects on the 8 test pages fell 34 to 29 (−15%; the target was
   −25%). Style % fell by more than the registered tolerance (test median 94.0 to 83.4). Both are reported below
   with their causes; neither is explained away.
6. **Style % is defective as a target for layout work.** It scored the shrunken before-renders of two Centerview
   pages above the real pages themselves (106% and 113% against 80% and 70%) and marked the page-filling
   after-renders down to 55% and 52%.

## Pages and transcription

20 pages, 8 banks (Goldman Sachs, Morgan Stanley, Citi, J.P. Morgan with bundled profiles; Centerview, Evercore,
Kroll, Moelis with auto profiles), 7 DCF, 3 comps, 3 precedents, 4 football fields, 3 premiums. Dev 12, test 8,
split by the registered seed.

- 20 specs in 21 calls (one schema repair, GS-DCF). Shape checks passed on all 20.
- Numbers: 2,400 numbers in the 20 specs. 192 are not in the pages' stored text, 186 of them on three pages
  (EV-DCF 130, MO-PREM 29, MS-FF 27) whose stored text is cut short. Checked by eye against the page: MS-FF (5 of
  5 sampled agree) and the visible rows of JPM-COMPS, CV-PREC, GS-DCF and MO-DCF on the contact sheets. No wrong
  number found. **Not checked one by one:** EV-DCF (it never draws, so it adds nothing to the diff) and MO-PREM.
- One hand correction: CITI-PREM's median line gave `from`/`to` as group names, not column indexes. The renderer
  raised `TypeError`, not `ValueError`; `spec.check` does not validate `bars` lines. Corrected in the spec; the
  missing check is not fixed here.
- The spec could not carry the whole page on 8 pages (below, "vocabulary").

## Defect taxonomy (before, all 20 pages)

A defect is a residual over its registered threshold. Cost = pages × mean severity (residual / threshold, capped
at 3). Pages that never drew have no residuals, so the 12 measured types are counted on 13 pages.

| rank | defect | pages | cost | what it looks like |
|---|---|---|---|---|
| 1 | no-render (raised at the house type) | 11 of 20 | 33 | 7 never draw; 4 draw only at 60–90% body type |
| 2 | fill | 7 of 13 | 16.0 | tinted average bands, header bands and coloured method blocks missing (tint −0.14 to −0.20 of the page) |
| 3 | body-type | 7 | 14.5 | ours 0.67–0.78× the real size on 6 pages, 1.44× on one (Evercore premiums, auto profile at 17.9 pt) |
| 4 | row-pitch | 8 | 13.8 | ours tighter (0.55–0.77×) on 7 |
| 5 | band-density | 8 | 12.0 | 2+ of 8 body bands under half the real ink |
| 6 | empty-band | 5 | 11.0 | ours 0.05–0.39 of the page taller than the real page's |
| 7 | density | 6 | 10.5 | median ours / real 0.82; 4 pages under 0.75, 2 over 1.33 |
| 8 | lines | 5 | 9.7 | more lines (wrapping, MS-FF 2.05×) or fewer |
| 9 | vertical | 4 | 9.0 | ink sits higher on the page than the original |
| 10 | columns | 4 | 6.5 | |
| 11 | rules | 4 | 5.2 | 4+ rules too few, or half the weight |
| 12 | title-type | 1 | 1.1 | |
| 13 | number-align | 1 | 1.0 | |
| | vocabulary (by eye, not in the cost) | 8 of 20 | | see below |

Total over the 12 measured types: 60. Real pages' own tallest empty band: median 0.032, maximum 0.113.

**Vocabulary** (what spec v2 could not carry; logos, badges and page numbers on all 20 are left out by design):
- the 18-row cap split one table in two on 4 pages (GS-DCF 26 rows, CITI-DCF 21, JPM-DCF 30, EV-DCF 34);
- the 6-panel cap dropped 8 of 12 grids and tables on JPM-DCF;
- value columns beside a football field (CITI-FF: implied firm value and multiple, low and high);
- a second header row and region side labels (JPM-COMPS, KR-COMPS); a vertical football field (JPM-FF);
- banners and boxed outlines (CV-PREC, CV-COMPS, EV-PREM).

**Ranking by eye** (the agent's, from the 20 sheets; not the owner's):
1. the page does not draw, or draws at a size nobody would send;
2. the table sits in the top third with a blank page under it;
3. auto profiles: frame too small, notes larger than the table type;
4. missing fills (average bands, header bands, method blocks);
5. football-field furniture: reference-line labels overprinting each other (CITI-FF), method labels small and grey
   where the bank sets them bold;
6. vocabulary caps.

The two rankings agree on 1 and 4. The measured ranking puts body type and row pitch above the empty band; by eye
those three are one defect (a shrunken table in a corner).

**Known suspects, checked:**
- *Density at 0.7×:* median 0.82 on the 13 measured pages; it is not the leading cause.
- *Empty bands passing the strict rules:* compose's band rule reads shape boxes. `house.variants(max_gap=)` now
  reads the pixels. At `MAX_GAP` 0.15 all 20 real pages pass, 3 of the 13 before-renders fail (JPM-COMPS, CV-COMPS, CV-PREC) and none of the 17 after-renders does.
- *Squeezed tables that wrap labels and shrink the font:* confirmed as body-type (6 pages small) and lines. The
  transcriber reports 0 wrapped table labels on the 16 real table pages (wrapping only on football fields). Our
  wrap count was not measured directly.
- *Full-width labelled panels with short values:* none of the 20 real pages has one; not tested.
- *J.P. Morgan frames leaving empty mid-page bands:* the J.P. Morgan profile had no `justify`, so a 14-row comps
  table stopped at 45% of the page. The frame itself matches the page (content top 0.18 against 0.18–0.21).

## Fixes (all opt-in; the golden byte-identical test and the full suite are green: 1,075 passed, 5 skipped, after the last merge of the base)

| fix | where | switch |
|---|---|---|
| type may shrink to a share of the house size before "does not fit" (default stays body − 2 pt, notes − 1.5 pt; never under 5 pt) | `render_pptx._use_style` | profile `fit.body`, `fit.notes` |
| panel rows are laid out at the largest single body size at which every row fits | `render_pptx._panel_rows` | any profile `fit` |
| column headers may wrap to 3 lines | `render_pptx._table_layout` | profile `fit.header_lines` |
| the body runs down to this page's own notes, not to `content_bottom` | `render_pptx._styled_notes` | profile `fit.frame: "notes"` |
| a tint behind subtotal rows | `render_pptx._table_panel` | profile `table.subtotal_fill` |
| all of the above, plus `body.justify` 3.0 where the profile names none; for auto profiles also notes ≤ 0.8 × body and notes height ≤ 11% | `house.teardown(profile, auto, subtotal_fill)` | `house.variants(teardown_fixes=True)` |
| drop a variant whose rendered page shows an empty band over a limit | `house.variants` | `max_gap=house.MAX_GAP` |

Tests: 7 in `tests/test_house.py` (each fix off and on). Fonts are not touched. Parameters (0.6, 0.5, 3 lines,
3.0 em) were chosen on the dev pages. The subtotal tint was switched on for J.P. Morgan and Centerview only, by
eye from these filings; that is profile data, not a rule.

## Results against the registered criteria

| | before | after |
|---|---|---|
| raised at the house type, 20 pages | 11 | **5** |
| never drew | 7 | **3** (MS-PREC, CITI-DCF, EV-DCF) |
| **primary: defects, 8 test pages** | 34 | 29 (**−15%; target −25%: missed**) |
| defects, 12 dev pages (in-sample) | 26 | 40 (6 more pages now draw and are measured) |
| defects, 20 pages | 60 | 69 |
| defects, 13 pages measured both times | 60 | 52 (−13%) |
| layout distance, 13 pages, median | 0.239 | 0.196 (6 better, 2 worse, 5 equal) |
| layout distance, test pages measured both times (7) | 0.333 | 0.208 (2 better, 0 worse, 5 equal) |
| style %, 13 pages, median (real pages 93.9) | 93.3 | 88.7 |
| style %, test (7) | 94.0 | 83.4 (**fall of 10.6; counts against, rule 4**) |
| density ours / real, 13 pages, median | 0.82 | 0.82 |
| empty band over the real page's, 13 pages, median | 0.009 | 0.000 |

- **Rule 1 (primary): missed.** The count as registered is also flawed: a page that does not draw has no
  residuals, so drawing it adds defects. The registered number stands; the matched count (−13%) misses the target too.
- **Rule 2 (each fix clears 2/3 of its defect): met by none.** no-render 6 of 11 cleared; empty-band 3 of 5;
  fill 3 of 7; band-density 3 of 8; body-type 2 of 7; row-pitch 2 of 8. Rules gained 6 pages (3 on pages measured
  both times: stretched rows show more row rules than the original). Density gained 4, all on newly drawn pages
  (MO-DCF 0.25, MO-PREM 0.43, KR-COMPS 0.42, JPM-DCF 1.81).
- **Rule 3 (layout distance): met.**
- **Rule 4 (style %): failed as registered**, on two pages: CV-COMPS 106 to 55 and CV-PREC 113 to 52. On both the
  after render is the one that looks like the original (sheets `sheet-CV-PREC.png`, `sheet-CV-COMPS.png`). The
  other 11 pages moved by −1 to +20 points (MS-DCF 49 to 69).
- **Rule 5 (out of sample, wave 2 G and wave 3 L specs, 21 pages, no call):** 16 drew with the fixes off, **21
  with them on** (the 5 include wave 3 L's three Kroll exc-2 pages, reported there as "cannot fit"). On the 16
  drawn both ways nothing moved: density 0.56 to 0.60, layout distance 0.386 to 0.362 (9 better, 7 worse), defects
  101 to 101, no page over `MAX_GAP` either way.

**By eye (agent's):** clear gains on JPM-COMPS (empty band gone, bands tinted), CV-PREC, CV-COMPS and the six pages
that now draw (JPM-DCF, MS-DCF at full type, MO-DCF, MO-PREM, KR-COMPS, CV-PREC at full type). No change on the
football fields and Goldman pages (the fixes do not reach them). MO-DCF draws but at 0.55× the real type, with the
notes still larger than the table text.

## Metric defect: style % rewards a shrunken page

| page | real page | before (60–70% type, top of page) | after (fills the page) |
|---|---|---|---|
| CV-COMPS | 80% | 106% | 55% |
| CV-PREC | 70% | 113% | 52% |

The terms that move are `line_h` and the foot-rule terms: stretched rows on a tinted band read as tall "lines"
(CV-COMPS `line_h` 0.019 before, 0.037 after, reference 0.016). A render scores above its own original by being
smaller and emptier. This is the same family as wave 3 N's finding (a better typeface lowered the score). Style %
should not gate layout or fit changes; layout distance to the original moved the right way on both pages (0.51
to 0.26, 0.56 to 0.18).

## What failed, and what is left

- Three real pages still do not draw: MS-PREC (16-row table beside a side column), CITI-DCF (two build tables,
  four grids and a side bridge), EV-DCF (a 21-column table over three more panels). Two more raise at the house
  type and draw at 80–90% (CITI-FF: a 331-character comment; CV-COMPS: 10 columns inside a 10.5% margin).
- Newly drawn dense pages are thin (density 0.25–0.43) and small. Our per-panel overhead (title, spanner, header,
  gaps) and one-column notes cost more height than the bank's.
- Fills are still missing where the bank uses header bands and method blocks (fill defect 7 to 6 pages).
- `MAX_GAP` did not bind on any holdout page; it is a guard, untested as a selector.
- The auto-profile defects (frame, notes size, body size) are patched in `house.teardown`, not fixed in
  `style_extract`.

## Not checked

- Owner preference: no human rating; all eye calls are the agent's.
- Our own wrapped-label count; the rule-weight residual beyond count and median thickness.
- EV-DCF and MO-PREM numbers one by one.
- `house.variants(teardown_fixes=True)` end to end with a model (no generator call was spent); compose under the
  lower type floor (compose's own 7 pt minimum still applies).
- Whether 5–6 pt type is acceptable to a reader; the floor follows the real pages (J.P. Morgan comps measures
  about 6 pt on a 13.33 in page), not a legibility test.

> Wave 4 X (fidelity v2) recomputes this document's style % numbers and reports which conclusions flip: `docs/research/2026-12-23-wave4-x-fidelity-v2.md`.
