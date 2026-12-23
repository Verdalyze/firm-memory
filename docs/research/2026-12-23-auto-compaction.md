# AUTO-compaction: a compaction ladder for pages that do not fit at house type

Protocol: [AUTO-compaction](protocols/AUTO-compaction.md). It was registered before any arm data. Amendment 1 was
written before data and Amendment 2 after the dev runs; both came before any held-out arm data.
- **Benchmark:** [AUTO-bench](2026-12-23-auto-bench.md). Its baseline run ("best") is reused unchanged.
- **Outputs:** `firm-memory-auto/compaction/` (outside the repo):
  - `fit95/`, `compact/` and `qw/`;
  - `sheets/`, holding the contact sheets and their legends;
  - `analyse-*.json`.
- **Spend:** no model calls ($0).

**Verdict: partial.** H1 (more frames at house type) and H3 (information kept) hold on held-out. H4 fails on one
guard: 4 more pages with a collision. H5 fails: on the 20 real-content pages the strict count went from 11 to 12,
against a bar of 13.

On held-out, almost all of the gain is coverage, not type. 22 of the 23 frames gained over the control were frames
with no page at all whose heading did not fit. Only 1 was a drawn page brought up to house type.

## What was built (opt-in; nothing in the default pipeline calls it)
- **`firm_memory.compact`** (stdlib): four rungs, each a pure function `slide -> (slide, log)`, walked cheapest first
  on the source frame. Removed text always goes into a disclosed note line.
  1. **abbreviate:** 35 short forms.
     - Each entry needs ≥ 5 annotated EDGAR pages that show the short form. Unaff., Amort., Cos. and Term. were
       left out for too few pages.
     - "mm" or "MM" follows the frame's own spelling.
     - Applied to labels, headers, panel titles, spanners, football-field labels and bases, and the subtitle. Never
       to the page title, values or prose.
  2. **qualify:** parenthetical qualifiers of labels and headers go to one "Label qualifications: …" note.
     - Kept in place: footnote markers, units ("(RMB mm)"), signs ("(Less)"), and any qualifier whose removal would
       make two labels identical.
     - A spanner that repeats the subtitle is dropped.
  3. **columns:** a table column with no values (blank, n.a., --) is dropped with a "Not shown (no values)" note. A
     column with one repeated value is dropped with a "<header>: <value> for all rows" note. At least two columns
     always stay.
  4. **heading:** runs only when the renderer's error names the heading.
     - The subtitle moves to a "Basis: …" note.
     - If the title still does not fit, its tail after " – " becomes the subtitle.
  - **`kept(src, out)`** checks that every distinct number value survives (set containment, Amendment 1), and that
    every word survives either as itself or as a dictionary long form whose short form is shown.
- **`scripts/auto_compaction.py`:** the benchmark generator hooks, the analysis, the 20 Q/W pages and the sheets.
  - **Hooks:** `fit95_generator` (the control) and `compact_generator` (the arm).
  - **Rung 0 = fit95:** the baseline's own candidates, read from `bench/best/gen.jsonl` and not recomputed, kept to
    those at ≥ 95% of house type when any are.
  - **Rungs 1–4:** run only when no candidate fits. Each runs the baseline generator, or the fallback, on the
    compacted frame.
  - **Acceptance:** a compacted candidate counts only if it is at ≥ 95% of house type and, from Amendment 2, has no
    static overflow.
- **Not built** (named in the protocol):
  - merging rows: no frame has spacer or duplicate rows;
  - width rebalancing: the renderer already rebalances;
  - a new type step-down: the renderer's existing one stays the last resort;
  - continuation pages: the benchmark draws one page per frame.
- **Tests:** 11 in `tests/test_compact.py`.
  - Full suite: 1408 passed, 8 skipped.
  - The golden renderer test passes; the renderer is not touched.

## Results

F95 is the number of frames whose chosen page draws at ≥ 95% of house type with no overflow and no collision. As in
the benchmark's ok95, football fields never count, because they record no body size.

| Measure | Dev best | Dev fit95 | Dev compact | Held-out best | Held-out fit95 | Held-out compact |
|---|---|---|---|---|---|---|
| Frames | 224 | 224 | 224 | 216 | 216 | 216 |
| **F95 (frames)** | 130 | 145 | **160** | 112 | 116 | **139** |
| Missing pages (no page at all) | 22 | 22 | 9 | 40 | 40 | **3** |
| Pages drawn / fallback pages | 202 / 81 | 202 / 81 | 215 / 85 | 176 / 61 | 176 / 61 | 213 / 73 |
| Share of pages ≥ 95% house type | 0.653 | 0.728 | 0.753 | 0.636 | 0.659 | 0.653 |
| Type sizes per page (median) | 6 | 6 | 6 | 7 | 7 | 7 |
| Smallest type (pt) | 4.55 | 4.55 | 4.55 | 5.5 | 5.5 | 5.5 |
| Fill (median) | 0.722 | 0.708 | 0.704 | 0.752 | 0.746 | 0.750 |
| Cover (median) | 0.562 | 0.568 | 0.565 | 0.508 | 0.507 | 0.508 |
| Pages with band > 0.15 | 31 | 31 | 36 | 15 | 15 | 19 |
| Pages with a mid gap | 32 | 33 | 40 | 37 | 38 | 55 |
| Collision / overflow pages | 0 / 7 | 0 / 7 | 0 / 7 | 14 / 0 | 14 / 0 | **18** / 0 |
| Distinct forms per deck (mean) | 2.63 | 2.58 | 2.71 | 2.33 | 2.33 | 2.46 |
| Graph pages | 66 | 60 | 63 | 86 | 84 | 101 |
| Invented numbers | 0 | 0 | 0 | 0 | 0 | 0 |

**Compact against the others:**

| | Dev | Held-out |
|---|---|---|
| F95 against best | +30 (15 decks up, 0 down; p < 0.001) | **+27 (12 up, 0 down; p = 0.0002)** |
| F95 against fit95 | +15 (8 up, 0 down; p = 0.004) | **+23 (8 up, 0 down; p = 0.004)** |
| Frames lost against either | 0 | 0 |

**Where the gain comes from.** Counted against fit95, by whether fit95 drew the frame and which rung fixed it:

| Split | Frames with no page before | Drawn pages made to fit |
|---|---|---|
| Dev | 11 (heading rung 7, abbreviate 4) | 4 (abbreviate 2, columns 1, qualify 1) |
| Held-out | 22 (heading rung 16, abbreviate 6) | 1 (abbreviate) |

- The missing frames are almost all letter-size pages whose subtitle or title does not fit its one or two lines:
  Goldman letter above all, then Morgan Stanley and Citi letter.
- Shortening the subtitle (abbreviate), or moving it to a note (heading), lets them draw.

**Rungs reached** (frames):

| Split | Fit at rung 0 | abbreviate | qualify | columns | heading | No rung fits |
|---|---|---|---|---|---|---|
| Dev | 174 | 6 | 1 | 1 | 9 | 24 failed, 9 missing |
| Held-out | 172 | 13 | 0 | 0 | 25 | 3 failed, 3 missing |

- The 24 dev frames that fail every rung are dense, height-bound pages: CITI14.a (6), SOHO2.4 (4), SOHO3.4 (3),
  CITI14 (3) and others. None of the label moves gives them enough room.
- A continuation page would be the next rung, and it is not built.

## Pass bars (held-out, run once)
| Bar | Result |
|---|---|
| H1: F95 ≥ best + 10, ≥ fit95 + 5, sign test p ≤ 0.05 | **Holds:** +27, +23, p = 0.0002. |
| H2: missing ≤ 20 (reported, not in the verdict) | **Holds:** 40 → 3. |
| H3: 0 invented; spec check on every compacted frame; drawn number retention ≥ 0.95 | **Holds:** 0 invented; 38 of 38 frames pass; retention 0.9865. |
| H4 guards (type sizes, fill, forms, collisions, overflow) | **Fails on collisions:** 14 → 18 pages. The other guards hold: sizes 7 = 7, fill 0.750 against 0.752, forms 2.46 against 2.33, overflow 0 = 0. |
| H5: Q/W 20 real-content pages ≥ baseline + 2, none lost | **Fails:** 11 → 12 (CV-COMPS gained, none lost). |

- **H3, drawn retention.** The 0.9865 matches the baseline's own pages exactly (0.9864 over all held-out pages
  drawn). The tokens not drawn are the football-field axis min, max and step. These are drawn as ticks, and the
  tick rule removes ticks from the count. No data value is missing.
- **H3, repeated values.** On dev, a constant column collapsed 8 repeated tokens into its note, as Amendment 1
  allows. On held-out the count was 0.
- **H4, collisions.** All 4 extra collision pages are Goldman football fields of the bumble group (GS-FF-v2-s2,
  -s3 and -s4). They had no page before, and the same frames collide in every other house in the baseline. The arm
  adds no collision to a page that already existed. The guard is still failed as registered.
- **H5.**
  - On CV-COMPS, moving "(% of Sales)" out of a header and "(October 17, 2025)" out of a section label lets the
    table draw at 0.96 of house type instead of 0.62 (sheet `qw-CV-COMPS.png`). Before the move, the header wrapped
    past 2 lines and dragged the whole table's type down.
  - The other 8 pages that fail are height-bound (MS-DCF, KR-COMPS, CV-PREC), set by design at 0.7 for side grids
    (MO-DCF, MO-PREM), or do not draw at all (CITI-DCF, EV-DCF, CITI-FF). Label moves do not reach any of them.

## What the pages look like (sheets read)
I read the sheets in `firm-memory-auto/compaction/sheets/`: before | after, with grey where there was no page.
These are dev-01 to dev-05, heldout-01, -04 and -05, and qw-CV-COMPS; the legends list each row's moves.
- **Pages that are better:**
  - **CV-COMPS (Q/W):** the before page is set in tiny type; the after page is set at full size and reads as a real
    comps page.
  - **SOHO1.4 and KR-PREC:** abbreviations ("Prem. Paid", "Avg.", "EV / Rev.") are standard banker shorthand and
    read naturally.
  - **Recovered pages:** most recovered Goldman-letter pages are complete, dense pages, e.g. the bumble football
    fields and ranges tables, and the EV-PREC table with its chart.
- **Pages that are worse, or not better:**
  - **A sparse recovered page.** EV-PREC-v1 on Goldman 16:9 (heldout-01, row 3) is a small table at the top with
    most of the page empty. It counts in F95 at full type, but the owner rejects unfilled space. Mid-gap pages rose
    from 37 to 55 on held-out, and band > 0.15 from 15 to 19, mostly on recovered fallback pages. Two recovered
    dev pages (GS-DCF-v1 and SOHO3.1 on Goldman letter) also leave the lower half empty.
  - **The subtitle in a note.** When the heading rung runs, the page loses its subtitle: it reads "Precedent
    Transactions" with the qualifier in a "Basis:" note line. That is disclosed, but the reader now has to look at
    the notes for what the page covers.
  - **A chart dropped for a table.** On SOHO2.5 (Citi letter) the fitting candidate is a table-only page, where
    before it was a column chart over a table at 0.88. Variety drops for that frame.
  - **Qualifiers that carry meaning.** "Unaffected (October 17, 2025)" becomes "Unaffected", with the date in the
    note. The note is correct, but a reader of the table loses the date.
- The dev sheet found one qualifier bug: "Plus / (Less)" became "Plus /". It was fixed before held-out (Amendment 2)
  and is checked on the final dev sheet.

## Known weaknesses
1. **The held-out gain is mostly a heading fix.** The arm's real effect on held-out is coverage: subtitles that do
   not fit. Only 1 held-out frame gained by compacting a drawn page. Held-out has only 8 drawn pages with measured
   type below 95%; the rest are football fields, which record no type.
2. **F95 cannot see football fields.** 71 held-out compact pages are football fields and never count, in either
   direction.
3. **Recovered pages can be sparse.** Recovering a frame as written can produce a half-empty page. The arm has no
   fill rule; it relies on the generator's own checks.
4. **No continuation page.** Dense, height-bound DCF and precedent pages (24 dev frames) fail every rung.
5. **The dictionary is cross-bank, not per house.** It was attested on the whole EDGAR corpus. Whether a given firm
   writes "Mgmt." or "Management" is not learned.
6. **Fit95 alone gives about a third of the dev gain** (+15 of +30) by preferring a fitting candidate. That costs
   a little fill (0.722 to 0.708 on dev) and a few graph pages (66 to 60).
7. **Deviations:**
   - The constant-column and repeated-spanner moves needed Amendment 1: the number check became set containment.
   - Amendment 2 came after dev data.
   - The baseline candidates are reused from the benchmark's run and not recomputed; the generator is
     deterministic, but this was not re-checked.

## How to run
```
cd <repo or worktree>
E="env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf"
$E uv run python scripts/auto_compaction.py run fit95 heldout     # control (needs bench/best from AUTO-bench)
$E uv run python scripts/auto_compaction.py run compact heldout   # arm
$E uv run python scripts/auto_compaction.py analyse heldout       # F95, sign tests, information, rungs
$E uv run python scripts/auto_compaction.py qw w; $E uv run python scripts/auto_compaction.py qw compact
$E uv run python scripts/auto_compaction.py qwscore               # the 20 real-content pages
$E uv run python scripts/auto_compaction.py sheet heldout         # before | after sheets + legend
```

## Verifier (23 December 2026, adversarial check)
**Verdict: partly holds.** The numbers reproduce exactly and the protocol was honoured. But the held-out gain is
mostly coverage from moving subtitles, and about half of the gained pages are sparse table pages. It is less of an
improvement in space and variety than F95 suggests.

**What was checked:**
- **Order of commits.**
  - The protocol, `263adf5`, came before the module, tests and Amendment 1 (`59888a0`).
  - The arm driver and Amendment 2 (`d5436b4`, `c192b41`) followed, then the results, `e4d9555`.
  - The pass bars are in `263adf5` and were not edited later; both amendments are dated sections.
  - One caveat: held-out fit95 control data existed when Amendment 2 was written, as the doc states. The control's
    code is unchanged.
- **Held-out re-run.** I re-ran fit95, compact and the analysis into `firm-memory-auto/compaction-verifier/`. The
  results match the doc to the frame:

  | | Worker | Re-run |
  |---|---|---|
  | F95, best / fit95 / compact | 112 / 116 / 139 | 112 / 116 / 139 |
  | Missing pages | 3 | 3 |
  | Decks against best (up / down / same), sign p | 12 / 0 / 12, p = 0.0002 | 12 / 0 / 12, p = 0.0002 |
  | Gain and loss against fit95 | +23, 0 lost | +23, 0 lost |
  | Spec check | 38 of 38 pass | 38 of 38 pass |
  | Drawn number retention | 0.9865 | 0.9865 |

- **H5 re-run.** On the 20 Q/W pages the strict count goes from 11 to 12 (CV-COMPS gained, none lost), as reported.
- **Tests.**
  - Full suite: 1408 passed, 8 skipped.
  - The golden renderer test passes (`tests/test_render_pptx.py`, 58 passed).
  - The branch adds only `src/firm_memory/compact.py` under `src/`, and no `src` module imports it, so the change is
    opt-in.
- **Numbers.**
  - 0 invented numbers.
  - The `kept()` set containment passes on every compacted frame.
  - The 1.35% of tokens not drawn are football-field axis endpoints and steps: 2 or 3 per FF page, the same pattern
    as the baseline.

**Renders read** (before and after: 10 held-out pages and the CV-COMPS Q/W sheet):
- **Good:**
  - **CV-COMPS.** The before page is in unreadable tiny type. After the move it is a full-size comps table. This is
    the one clear, visible case of compaction doing what the protocol meant.
  - **G:LE-DCF on Goldman letter** is a complete, dense DCF page. "Mgmt. Projections incl. M&A, UFCF Build" reads
    as banker shorthand.
  - **EV-PREC-v1 on Morgan Stanley letter** is a full table, chart and side panel page.
- **Bad: the only drawn page "made to fit" on held-out**, EV-PREC-v2 on JP Morgan letter.
  - Before, it was a rich page: bullets, a table, a 6-bar chart with mean and median lines, and two summary tables.
    It drew at 0.84 of house type.
  - After, it is a table-only page. The bar chart is gone, and there is an empty band under the bullets. Fill fell
    from 0.83 to 0.51.
  - What made it fit was choosing a different, lower-variety candidate, not compacting the page. This runs against
    the alternation goal.
- **Bad: sparse recovered pages.** These have a large empty lower half or middle band, which the owner rejects:
  - EV-PREC-v1 on Goldman 16:9 (fill 0.38);
  - MQ-DCF-v1 on Goldman letter (0.41);
  - G:EV-COMPS on Goldman letter (0.39).
  - The same frame, EV-PREC-v1, gets a chart on Goldman letter but none on Goldman 16:9.
- **Bad: visible collisions.** GS-FF-v2-s2 on Goldman letter, recovered, shows overlapping labels in the bottom
  strip: "5.88"/"6.05" print over each other and so do the two percentage cells. The bench counts 3 collisions, so
  H4's failure is real and visible, not a counting artifact.
- **Mixed: subtitles moved to a "Basis:" note.** The pages lose their subtitle, and some "Basis" lines read oddly,
  e.g. "Basis: the Advisor Analysis for the Independent Committee – UFCF, …".

**The 23 frames gained against fit95, measured from the re-run:**
- 16 of the 23 come from the heading rung.
- 19 are table-only, 4 mixed, and 4 have a graph.
- Median fill is 0.586, against 0.651 for all F95 pages.
- 13 have fill below 0.6, and 6 below 0.45.
- F95 has no fill or empty-band term, so it scores these sparse pages as wins.

**Reasons for the verdict:**
1. H1, H2 and H3 hold as stated and reproduce. H4 (collisions) and H5 fail as stated. The worker's "partial" is the
   correct verdict under the registered rule, and it was reported honestly.
2. The headline +23 against fit95 is mostly the heading rung turning missing frames into pages. That is a
   coverage fix for subtitles longer than the house's one-line limit, not content compaction. Only 1 held-out page
   that already drew was "made to fit", and it got worse visibly: it lost its chart and its fill.
3. About half of the gained pages are sparse, so on space quality the gain is roughly half of what F95 shows.
4. The gained pages are nearly all tables, so the arm does not help visual-type alternation. If anything, rung 0
   (fit95) and the acceptance rule favour chart-less candidates: graph pages went 86 → 84 under fit95.
5. **What to do next:**
   - Add a fill or empty-band gate to the arm's acceptance rule.
   - Prefer a candidate whose form matches the frame's pre-compaction form.
   - Shorten subtitles rather than moving them to a note.
   - Keep the qualifier rung: it is the real, visible win (CV-COMPS).
