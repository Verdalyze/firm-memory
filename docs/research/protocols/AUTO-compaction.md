# AUTO-compaction: a cost-ordered compaction ladder for pages that do not fit at house type

Registered 23 December 2026. The arm's code does not exist yet, and no arm output has been produced.
- **Benchmark:** [AUTO-bench](AUTO-bench.md) with its Amendment 1, the frozen split and its measures. The benchmark's
  three commits were cherry-picked onto this branch; the bench branch's base predates the path-scrub commit.
- **Seen before registration:**
  - the baseline results doc (`2026-12-23-auto-bench.md`);
  - dev-split diagnostics of the baseline run:
    - all 22 dev missing pages fail in the heading: 21 subtitle or title does not fit on Goldman Sachs, plus one
      table that does not fit;
    - 70 dev pages are below 95% of house type: 50 table pages and 20 football fields, whose type is not recorded;
  - two dev renders (MS9 on Citi letter, CITI14.a on Citi letter).
  - Nothing of the held-out split was looked at beyond the baseline doc.
- **Outputs:** `<workspace>/firm-memory-auto/compaction/` (outside the repo).
- **Spend:** no model calls ($0).

## Question
When a frame's content does not fit at the house type, can content-level compaction moves make it fit at ≥ 95% of
the house body size? It must never drop a number silently, and must not add type sizes or empty space.

## The ladder (cost-ordered, cumulative; opt-in, `firm_memory.compact`)
The ladder is applied to the **source frame**, before the generator. Each rung is applied on top of the previous
ones, and the ladder stops at the first rung at which the frame fits (definition below). Every rung records what it
changed, and every removed string goes into a disclosed note line in the frame's `footnotes`.

1. **Abbreviate.** House-convention abbreviations of labels and units.
   - **Fixed dictionary:** e.g. Enterprise Value → EV, Depreciation & Amortization → D&A, Share Based Compensation
     → SBC, Unlevered Free Cash Flow → UFCF, Last Twelve Months → LTM, in millions → mm, and → &.
   - **Corpus test:** an entry is used only if its short form appears on ≥ 5 annotated EDGAR pages. The count is
     recorded in the code.
   - **Units:** "mm" or "MM" follows the frame's own usage.
   - **Where:** row and column labels, panel titles, spanners, labelled-row labels, grid headers, football-field row
     labels, bases and reference-line labels, and the subtitle.
   - **Not touched:** the page title and body cells that hold values or prose (labelled values, bullets, notes).
   - No entry contains a digit.
2. **Qualifications to notes.**
   - **What moves:** a parenthetical in a label or header that holds a letter and is not a footnote marker, e.g.
     "(Fully Diluted)" or "(based on 52-week year)".
   - **Where it goes:** one note line, "Label qualifications: <short label>: <qualifier>; …".
   - **Skipped** when removing it would make two labels of the same panel identical.
   - A spanner whose text repeats the subtitle is dropped, since the page still shows it.
3. **Low-information columns.**
   - **Empty columns:** a table column whose body cells hold no digit (blank, n.a., n.m., --) is dropped, with a note
     "Not shown (no values): <header>".
   - **Constant columns:** a column whose body cells are one repeated value is dropped, with a note
     "<header>: <value> for all rows". The number moves to the note and is still drawn.
   - At least two columns always stay.
4. **Heading.** This rung runs only when the frame's error names the subtitle or the title.
   - The subtitle moves into a note line ("Basis: <subtitle>").
   - If the title still does not fit, its tail after " – " or ": " becomes the subtitle.

**Not built in this arm (named):**
- **Merging rows:** the 55 frames have no spacer or duplicate rows to merge.
- **Width rebalancing:** the renderer already rebalances column widths and wraps labels to 3 lines.
- **Type step-down:** the renderer's own existing step-down to the house floor is unchanged and stays the last
  resort inside every rung.
- **Continuation pages:** the benchmark draws one page per frame, and adding pages would change what it measures.

## Fit, per candidate
- `least` = smallest body size drawn ÷ house body pt (the benchmark's `least`).
- A candidate **fits** if `least` ≥ 0.95.
- A football field records no body size (`least` None). It counts as fitting for the ladder's stopping rule if it
  renders, and as not-ok95 in the benchmark's measures, as before.
- **A frame needs compaction** if neither the generator nor the fallback returns a candidate, or every candidate has
  a measured `least` < 0.95.

## Configs (benchmark generator hooks; chooser = baseline `deck.choose` for all)
- **best:** the baseline. The existing run in `firm-memory-auto/bench/best/` is reused as is.
- **fit95 (control):** the baseline generator, keeping only candidates that fit when any do. Otherwise it behaves as
  the baseline. This separates "prefer a fitting candidate" from compaction.
- **compact (the arm):**
  - rung 0 is fit95;
  - if the frame still needs compaction, rungs 1–4 are tried in order, each running the baseline generator, and
    the fallback when the generator returns nothing, on the compacted frame;
  - the first rung that yields a fitting candidate returns its fitting candidates;
  - if no rung does, the arm returns rung 0's result, so it is never worse than fit95 by construction on that frame.

## Measures
All benchmark measures (unchanged), plus:
- **F95 (frame level):** frames whose chosen page draws with `least` ≥ 0.95, no overflow and no collision.
  Football fields never count, as in the benchmark's ok95. Counted out of the split's frames (dev 224, held-out 216).
- **Missing pages:** frames with no page.
- **Information retained.** Both checks run on every frame the ladder changed.
  - **Spec level:** the multiset of number tokens of the source frame must be contained in the compacted frame's
    strings. Every removed word must be either in a disclosed note or the long form of a dictionary entry whose
    short form is present.
  - **Drawn level:** the share of source number tokens (multiset) found in the drawn text.
  - **Words:** the share of source word tokens drawn, or represented by an abbreviation that is drawn.
- **Rung reached:** how many frames stop at each rung.

## Hypotheses and pass bars (held-out, run once)
- **H1 (primary).** F95, arm against baseline: at least +10 frames on held-out, and arm against fit95 at least
  +5 frames.
  - One-sided sign test on per-deck F95 differences, arm against baseline, over the 24 held-out decks: p ≤ 0.05,
    ties dropped.
- **H2.** Held-out missing pages are at most half the baseline's 40 (≤ 20).
- **H3 (information, a must).**
  - 0 invented numbers.
  - The spec-level check passes on every compacted frame.
  - Drawn-level number retention on compacted held-out pages is ≥ 0.95 pooled.
- **H4 (guards: must not hold worse on held-out).**
  - The median of type sizes per page is not above the baseline's.
  - The median fill is not below the baseline's minus 0.02.
  - The deck mean of distinct forms is not below the baseline's minus 0.2.
  - Collision pages and overflow pages are not above the baseline's.
- **H5 (the 20 real-content pages of waves 4 Q and W).**
  - Draw each page with W's calibrated profile (`wave4_w_fit.calibrated`), with the ladder applied to its spec under
    the same stopping rule (fits at profile scale 1.0 with every panel ≥ 0.95).
  - W's strict primary (every panel ≥ 95% house type, scale 1.0, no overflow, no collision, gap ≤ 0.15) must rise
    from the baseline, re-run on this branch, to at least baseline + 2, with no page lost.
  - These pages are a second test set: the ladder is not tuned on them, and they are run once.

## Verdict rule
- **Supported:** H1, H3, H4 and H5 hold.
- **Partial:** H3 holds, and H1 or H5 holds.
- **Not supported:** otherwise.

H2 is reported but is not part of the verdict.

## Development
- Rungs and the dictionary are developed on the **dev** split only, with any number of runs.
- Held-out and the 20 pages are run once, after the code and tests are committed.
- Any change after held-out data exists goes in a dated amendment below and is reported as post hoc.

## Look at the pages
- Build a before/after contact sheet of compacted pages, dev and held-out, under the outputs folder.
- I read the sheet before claiming anything about how the pages look. I note any page where an abbreviation or a
  moved qualifier makes the page harder to read.

## Amendment 1 (23 December 2026, before any arm data, from unit tests only)
- **Problem.** As registered, the spec-level check (number tokens kept as a multiset) contradicts two registered
  moves.
  - A constant column becomes one note "<header>: <value> for all rows".
  - A spanner that repeats the subtitle is dropped.
  - Both reduce the count of a repeated number without losing any value, and both are disclosed.
- **Change: number check.** The spec-level number check is now **set containment**: every distinct number value of
  the source frame must still be in the compacted frame. The multiset shortfall is reported per frame and may come
  only from these two moves.
- **Change: word check.** Single letters ("n.a.") are not counted as words.
- Nothing else changes.

## Amendment 2 (23 December 2026, after dev runs, before any held-out arm data)
- **Data at this point.** The fit95 control had already been run on held-out, and its code is unchanged. No
  held-out compact data existed.
- **What dev showed:**
  - the compacted frames are dev F95 159 against 130 for best and 145 for fit95;
  - one recovered page, SOHO2.1 on Goldman letter, drew with a static overflow;
  - overflow pages went from 7 to 8.
- **Change.** A candidate from a compacted frame (rungs 1–4) is accepted only if it also has no static overflow
  (`wave4_w_fit.overflow`, the bench's own check). Rung 0, which is fit95, is unchanged.
- **Dev-only fixes to the qualifier rule** (from reading the dev sheet, before held-out):
  - "(Less)" and "(Plus)" are signs, not qualifiers;
  - a currency unit ("(RMB mm)") stays in its label;
  - a label with no qualifier is left exactly as is (an indent was being stripped);
  - "(US$ in millions)" now becomes "(US$mm)".
