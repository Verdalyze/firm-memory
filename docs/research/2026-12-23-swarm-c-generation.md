# Swarm C: can the model write slides at the oracle's level? (spec v1 vs opt-in spec v2)

23 December 2026. 32 generator calls (`claude-sonnet-5-5` via `llm.ask`, tools off) out of a cap of 40. No judge calls.
Tasks: 8 set-A tasks, none in set R (the script asserts this). Reproduce with
`env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/swarm_c_generate.py generate|measure`; outputs
(specs, checks, .pptx, PNGs, `metrics.json`) are in `<workspace>/firm-memory-swarm-c/`.

## Summary

- **v2 is closer to the real page on every DCF and comps page and on the precedents page. The football fields are a draw.**
  On the four DCF pages, v1 writes an assumptions table and a range, with 10–23 numbers and a 29–43% empty band. v2 writes the
  management UFCF build under a "Fiscal year ending" spanner, with 57–60 numbers and a 4–16% empty band. The real pages have 3–6%.
  The Centerview and Moelis builds match the real pages row for row on the rows the proxy discloses.
- **The input was the main gap.** `proxy.projections()` gives the model the projections tables, and the page then fills.
  No v2 DCF has a sensitivity grid. The proxies give only range endpoints, and the prompt forbids interpolation and `n.a.` grids.
  So the bank's grids (the whole of the Goldman 5&2 page) stay out of reach. The next missing input is the grid cells, which proxies do not disclose.
- **Price roles are the new error class.** The v2 football-field guide made the model call a current close "unaffected":
  Goldman/Bumble in 3 of 3 samples, against 0 of 1 in v1. After one wording fix to the guide, the 4th sample was correct.
- **About 1 in 4 v2 football-field samples cannot be drawn.** 3 of 8 failed to render, and 3 of 4 Goldman strips print
  over each other without any error. A render probe in the repair loop rescued 3 of 4 probed samples.

## 1. Inputs: `proxy.projections(proxy_text)`

It finds every heading line that names the section ("Certain Unaudited Prospective Financial Information", "Financial
Projections", "Certain Company Financial Forecasts", "Projected Financial Information", "Summary of Projections", …).
It cuts each heading's section up to the next major heading. Those are "Opinion of", "Interests of", "Background of" and
any title-case "... Analysis". Each section is scored by the number cells in tables whose header row runs across years
(`2026E`, `FY2027P`, `H2 2025E`, `Year 1`). The highest score wins, and on a tie the standard caption wins. Tables that
`html_to_text` split into one cell per line are rebuilt as `label | v1 | v2 …`. Boilerplate prose is dropped, lines that
carry $ or % figures are kept (cut at 300 characters), and the output is capped at 12,000 characters.

| corpus | distinct proxy docs | section extracted | genuine projections (first rows read) | false hits | misses |
|---|---|---|---|---|---|
| `corpus/edgar/*/proxy.txt` | 37 | 31 | 31 | 0 | 1 |

The 6 empty results: 5 documents have no projections section (an annual DEF 14A and SC 13E3 / tender cover documents).
The 1 miss is the Holcim/Peru tender offer, which puts its projections inside a valuation-report section and titles the
caption "Prospective Financial *and Operating* Information".
**Caveat:** I tuned the rules on these same 37 documents, so 31/32 is a development figure, not a held-out one. Three false
hits found during tuning were fixed. In the Soho proxy, a "Financial Projections" subheading inside Morgan Stanley's
analysis picked up its deal tables. In PAG, a table row named "PAG Projections" won a tie. In FONAR, "Year 1..Year 10"
headers were not read as years. Codex reviewed the code and found 8 issues. I fixed 6 of them, including prose such as
"The Merger Agreement contains…" ending a section, a year header with no label scoring zero, and fractional spanner indices.

The block is added to the facts only on the v2 path (`spec.v2_facts`, `make_spec(..., version=2, proxy_text=...)`).
For these tasks it adds 2.9k–10.3k characters.

## 2. Spec v2 prompt (opt-in)

`SCHEMA_V2` adds strip, spanners, grid, bullets and panel `row`. `spec_prompt_v2` adds a short page-anatomy guide for
the slide type (DCF, football field, precedents, comps, premiums, summary), taken from the page-anatomy study and Codex's
draft. The receipts rule is unchanged. The v2 schema adds "copy disclosed figures, do not chain receipts, never interpolate
grid cells, never draw a grid or strip that is mostly n.a.". `check` keeps v1 exactly and adds `_check_v2`: panel kinds,
explicit rows for more than 3 panels, one cell per column, labelled rows of 2 cells, grid labels, integer spanner and base
bounds, strips on the axis with labelled rows, strips not mostly `n.a.`, strip values at least 0.4 axis steps apart, and a
reply that declares `"spec": 2`. A v2 request now rejects a v1 reply, a bypass Codex found. Two opt-in additions:
`make_spec(probe=...)` feeds trial-render errors into the repair round, and `role_warnings` (section 4) reports role mismatches as warnings, not failures.
The v1 prompt is byte-identical (tested), and the golden render test is green: 713 passed.

## 3. Results (first sample per task, rendered at the real page's shape)

House style: `goldman-sachs` / `morgan-stanley` where a profile exists, otherwise the default. `dark` and `gap` come from `fidelity.measure`.
"build" counts table rows under 3 or more year columns. For comps it counts peer rows with year columns.

| task | real dark/gap | v1 nums | v1 dark/gap | v1 anatomy | v2 nums | v2 dark/gap | v2 anatomy | repairs v1/v2 |
|---|---|---|---|---|---|---|---|---|
| GS DCF (5&2) | 0.129/0.06 | 13 | 0.036/0.41 | – | 58 | 0.084/0.04 | spanner, build 15 | 0/0 |
| Centerview DCF (Surgery) | 0.055/0.06 | 23 | 0.009/0.41 | – | 60 | 0.056/0.16 | spanner, build 9 | 0/1 |
| Macquarie DCF (Golden) | 0.083/0.03 | 17 | 0.028/0.43 | – | 57 | 0.089/0.15 | spanner, build 6 | 0/0 |
| Moelis DCF (Surgery) | 0.136/0.03 | 10 | 0.051/0.29 | – | 59 | 0.066/0.14 | spanner, build 8 | 0/1 |
| MS football field (Bumble) | 0.208/0.03 | 76 | 0.082/0.04* | – | 95 | 0.075/0.03* | strip (3 rows) | 0/0 |
| GS football field (Bumble) | 0.290/0.02 | 42 | 0.072/0.04 | – | 53 | 0.049/0.04 | strip, markers | 0/1 |
| Evercore precedents (CoolCo) | 0.155/0.04 | 29 | 0.014/0.38 | – | 38 | 0.021/0.15 | 2 spanners, bullets | 1/1 |
| Kroll comps (LakeShore) | 0.050/0.20 | 69 | 0.020/0.04 | build 18 | 117 | 0.055/0.03 | 4 spanners, build 17 | 0/0 |

\* renders only with the `horizontal_bands` opt-in. See section 4.

- Validity after at most one repair: v1 8/8, v2 8/8. Repair rate: v1 1/8, v2 4/8. The repair reasons were not saved, so that is a gap in the logging.
- Rendering at default settings: 7/8 for both. The MS field fails in both versions: 5 groups of 1–3 rows leave no room
  for the rotated group label. It renders with `horizontal_bands`.
- Numbers per page, median: v1 26 → v2 58.5. On DCF pages: v1 15 → v2 58.5. The real set-R DCF median is 245.
- Dark ink relative to the real page, median: v1 0.31 → v2 0.57. Empty band, mean: v1 0.25 → v2 0.09. Real pages: 0.06.
- Receipts: v2 uses 0–21 per page, mostly growth and margin percentages and net debt or share sums. Re-checking every final spec against its facts finds 0 problems.

### Looking at each pair next to the real page

- **GS DCF.** v1 is a methodology table plus a 4-row range table, with the lower 55% of the page empty. v2 is a 13-column
  build (Q4'25 stub to 2035E, with a terminal column) that correctly skips the full-year 2025 column, plus assumptions and
  a bridge. The real page is four 3x3 grids. v2 is denser, but it is a different page. Its bridge panel is five "Not
  disclosed" cells: an empty template that the `n.a.` rule does not catch.
- **Centerview DCF.** v2 matches the real build on Revenue / EBITDA / EBIT / tax / UFCF, with the same numbers. The real
  page also shows D&A, SBC, capex and NWC rows, which the proxy does not disclose, and an implied-EV / equity / PGR grid
  block that v2 cannot source. v2 adds a "Memo: UFCF excluding M&A" row from the other management case. It is labelled,
  but it mixes cases, the "projection contamination" Codex predicted.
- **Macquarie DCF.** v2 shows the build in $ thousands, as the proxy reports it, while the real page uses $ millions. It
  adds assumptions and a share-count bridge. The real page has a PV row and two exit-multiple grids, which v2 does not.
- **Moelis DCF.** v2 builds on full-year 2026E, where the real page starts from a Q4'26 stub. It repeats the Excl.-M&A memo row.
- **MS field.** v2 adds a 3-row premium strip (premium to the 10/9 close, to the 6/24 close and to the 30-day VWAP) and
  dashed street-case boxes. Structurally this is the closest page in the set. Label collisions remain on the dashed-box captions.
- **GS field.** v2 adds a premium strip and median diamonds, but moves "PV of future share price" into the reference
  group, which the bank does not do. The bank's commentary column cannot be expressed in the field layout.
- **Evercore precedents.** The real page is a bar chart with an average line over a transposed deal table. Neither spec
  can draw the chart. v2 is closer: deal table with spanners, criteria bullets, and an applied range with implied values.
- **Kroll comps.** v2 reproduces the bank's growth and margin grid with spanners, matching cell for cell. It adds a
  multiples table and the DCF-based implied range, where the bank page has only the metrics table.

## 4. Error analysis

**Receipt failures and invented numbers.** None remain in any final spec, by `check` against its facts. Four v2 specs
needed their one repair round. The check cannot see a correct number placed in the wrong cell or row. I spot-checked the
GS, Centerview and Macquarie builds against the projections block and found them correct.

**Role errors**, kept separate from receipt failures. Every labelled price (lines, markers, labelled cells) whose label
names a role (offer, unaffected, current, 52-week high/low, VWAP, bid, ask, target) was checked against the role the
facts give that number. 13 labelled prices across 16 first-sample specs:

| spec | label | facts say | verdict |
|---|---|---|---|
| GS-FF v2 (s1, s2, s3) | "Unaffected price $2.54 (10/9/26)" | "closing price per share … of $2.54 as of October 9, 2026" | **role error** (v1 said "Closing price", correctly) |
| GS-FF v2 s4, after the guide fix | "Current: $2.54 (close, 10/9/26)" | same | correct |
| MS-FF v1, v2 (all samples) | "Unaffected close (10/9/26) 2.54" | the proxy itself calls 10/9 the "unaffected closing share price" | supported by the facts. The **bank** calls $2.54 "current" and the 6/24 pre-leak $2.72 "unaffected". The filer and the bank disagree, and the facts cannot settle it |
| CV/MO/MQ/KR/GS-DCF | consideration $25.00 / $30.00 / US$0.90 / $3.75 | consideration | correct |

So there are 3 role errors, all introduced by the v2 guide's wording "offer and unaffected/current price as lines". They
were fixed by telling the model to label each price with the role and date the facts give it. `spec.role_warnings`
catches the Goldman case automatically and misses the MS case, because the fact sentence says "unaffected" there. It
reports warnings only and is not part of `check`.

**Layouts the model asks for that the renderer cannot draw.**
1. Football fields with many 1–2-row groups (MS, both versions): the rotated group label does not fit. It works only with `horizontal_bands`.
2. Strip, 12+ rows and 7 long footnotes at 16:9: no vertical room (MS-FF v2 s2, and s4 even after a probe repair).
3. A long subtitle in the Goldman style, whose subtitle box is one line (GS-FF s2).
4. **Silent:** strip values closer than about 0.4 axis steps (5.88 and 6.05) overprint each other (GS-FF s2–s4). `check` now rejects these.
5. **Silent:** in the Goldman style, 5 or more notes overprint the footer rule (GS DCF v1 and v2, GS fields).
6. Not expressible: bar charts (Evercore), a commentary column beside a football field (Goldman), grids spanning two rows.

**Sampling (controller note).** Second v2 samples for 4 tasks (GS DCF, Centerview DCF, MS field, GS field). Picking the
better of two (renders, then smaller gap, then more numbers) kept sample 1 in 3 of 4 cases and took sample 2 for Centerview
(gap 0.13 vs 0.16). It does not change the v1→v2 result. Its value is as a guard: 2 of the 4 second samples (both fields)
could not be drawn. Third samples with the render probe in the repair loop rendered 2 of 2 (one used its repair). A fourth
pair rendered 1 of 2. Across all 8 v2 football-field samples, 5 render, 3 at the default and 2 with `horizontal_bands`.
Nearest-exemplar prompting (LayoutPrompter / PPTAgent style) was not tried. It is a follow-up.

## 5. What would close the rest of the gap

1. Grid cells. The proxies give endpoints only, so the bank's grids need either the banker's model (not public) or a
   computed DCF from the projections. That means a deterministic tool that writes receipts, not the model doing arithmetic.
2. A render probe and the role guide on by default in v2. Catch "Not disclosed" panels (a labelled-panel version of the `n.a.` rule).
3. Renderer: auto-fallback to horizontal bands, notes that flow into two columns instead of over the footer, and strip collision handling.
4. Draft experiment: `docs/research/protocols/H27-draft.md`.

## Limits

8 tasks and one model. The objective measures are density and empty space, not judged quality, and there are no human
ratings. The images were rendered by LibreOffice. The projections code changed slightly after the first-sample run (Codex
fixes). The `recheck` column re-validates every spec against the current facts with 0 problems, so the comparison is
unaffected. Most v2 strip cells come from receipts. Their arithmetic is checked, but the choice of base (current vs
unaffected) is the role issue above.
