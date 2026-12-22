# HOR-r2 clean copy: remove machine-copy tells from generated text (registered)

Registered 22 December 2026 on branch `hor-r2-clean-copy`: `research/benchmark-validity` (30ed350) with
`hor-r1-fill-density`, `hor-r1-board4-tells`, `hor-r1-bank-chart` and `hor-r1-owner-proxy` merged in. The code
under test (commit fdc1475) is written and unit-tested. This file is committed before any "after" spec exists: no
`copy_repair` or model copy call has run on a K content, a fill or a board-4 spec. Owner answers are not opened.

- **Code** (opt-in; the default prompt and output are unchanged):
  - `firm_memory.generate`: `copy_check`, `copy_repair`, `copy_guard`, `copy_prompt`, `clean_copy`, `clean_fill`;
  - `firm_memory.spec`: `schema_v2(copy=True)`, `spec_prompt_v2(copy=True)` and `make_spec(copy=True)`.
- **Driver:** `<workspace>/firm-memory-hor/r2-clean-copy/hor_r2.py`, outside the
  repo, with every output.
- **Model:** `claude-sonnet-5-5` through `llm.ask`. At most 150 calls, each logged with its cost.
- **Renders:** `FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf`.

## Hypothesis

A generator-side copy pass clears the copy tells on at least 80% of the affected pages. It keeps 0 invented
numbers and loses no frames.

The tells come from judges and verifiers on boards 3 and 4 and from r1:
- an "n.a." enterprise value;
- the lowercase placeholder "the Advisor";
- "Offer Price per Share: n.a. — … is not stated in the source";
- an all-n.a. column;
- boilerplate fill;
- one-row assumption boxes.

## Tell list (`copy_check`, exactly as coded in fdc1475)

**Primary tells** (counted by the bar):

| tell | fires on |
|---|---|
| `na-field` | a labelled (card) row whose value is n.a.; a football-field line whose value is n.a. |
| `na-line` | a table or grid column, or a row, whose every value is n.a. (a table's first column is its labels); one tell per line |
| `placeholder` | any text with `the Advisor` / `The Advisor`, or `Party`, `Bidder`, `Company`, `Sponsor`, `Buyer`, `Acquiror` or `Target` followed by a single capital A–H |
| `admits` | text (not a whole-cell value) matching `not [separately or publicly] stated / disclosed / provided / available / given / specified`, `in / from / by the source`, `in / from / by the facts`, `source [materials] does / do not`, `the facts`, or an embedded `n.a.`, `n.m.`, `n/a` or `n/m` |
| `boilerplate` | text outside table and grid cells containing any of the registered keywords below |
| `one-row box` | a labelled panel with exactly one row |

**n.a. value:** a whole string matching `n.a.`, `na`, `n.m.`, `nm`, `n/a`, `n/m` (any case, dots optional), or
`not stated / disclosed / provided / available / given / meaningful`. Dashes are not n.a.

**Boilerplate keywords** (case-insensitive substrings):
- professional judgment
- inherently uncertain
- inherently subject
- not been audited
- no company is identical
- no company or transaction
- not necessarily indicative
- does not purport
- do not purport
- reasonably prepared
- best currently available
- for illustrative purposes
- should not be relied
- subject to significant uncertaint

**Secondary, reported but not in the bar: `na-cell`.** This is a lone n.a. inside a table or grid whose row and
column hold other values.
- **Deviation from the brief, stated before any after data.** The brief lists n.a. cells as tells. The control below
  shows that bank pages print NA and NM in dense tables: 5 of the 20 board-4 transcriptions do, and Kroll's comps
  page has 79 such cells.
- Forcing them out would gut peer tables, not make them more bank-like. So lone cells are counted, but they are
  neither sent to the model nor counted in the bar.

**Not a tell: "the Company".** It is the filings' defined term, and the bank pages and their footnotes use it. Its
count is not tracked.

## Repair

1. **`copy_repair`**, rule-based. It adds nothing, so it cannot add a number. It:
   - replaces `the Advisor` with "Kestrel Lane Advisory";
   - drops every all-n.a. table or grid column and row (and fixes `align`, `spanners` and a grid's `base`; a table
     with cell `marks` is left as is);
   - drops n.a. card fields and n.a. football-field lines;
   - drops labelled panels left with at most one row, but never a slide's last panel;
   - drops footnotes that admit missing data or are boilerplate, but only when they carry no number
     (`spec.numbers_in` is empty).
2. **`clean_copy`.** If primary tells remain after step 1, it makes one model call per content with the findings
   (`copy_prompt`). The reply is kept only if `copy_guard` finds nothing:
   - the same layout;
   - every number the reply shows (`numbers_in`) is among the numbers on the slide before;
   - every panel title is kept;
   - no new `spec._check_v2` problem;
   - no more tells than before.

   Otherwise step 1's result stands. At most one call per content, never a second.
3. **`clean_fill`** on r1's checked fills. It drops commentary and footnote items that admit missing data or are
   boilerplate, assumption rows with an n.a. value, and an assumptions box left with one row. The augmented slide is
   then `copy_repair(add_fill(clean slide, clean fill))`.

## Frame set

- **K's 478 frames** (`wave3_k.contents()`, 55 contents, bank names scrubbed as in K and r1).
- Every content is cleaned once (`clean`). Fills come from r1-fill-density's `fills/` (54 valid).
- **r1-fill-density's 17 proxy frames** (`proxy-index.json`) are a subset of these frames. They are rendered,
  contact-sheeted and listed in `manifest.json`, paired with the same real pages as in r1.
- **Board-4 specs.** The 20 Q transcriptions in `firm-memory-wave4-q/<page>/spec.json` are the bank's own content,
  copied exactly. They are run through `copy_check` only, as a false-positive control, and are not repaired.
  - Measured before any after spec: 2 of 20 have a primary tell, 1 tell each. One is a footnote with "where not
    available"; one is a boilerplate keyword.
  - 5 of 20 have lone NA/NM cells.
  - Board 4's extra-stratum G/L pages are K contents (`G:*`) and are covered by the K set.

**Arms**, each run on the 478 frames with the AG best configuration, as in r1:
- **cbest:** the clean slides.
- **cfill:** the clean augmented slides, on the frames in r1's short set or zero-valid under cbest.
- **clean policy:** r1's rule. A frame takes cfill's picks if it is in the short set or zero-valid under cbest, and
  cfill has at least one pick; otherwise it takes cbest's picks.

**Unchanged contents reuse r1's row**, because compose is deterministic (r1's drift control reproduced AG exactly).

## Measures and baseline

- **Tells per page:** `copy_check` on the first pick of each frame.
  - Before: r1's policy arm (`sweep/best.jsonl` and `fill.jsonl`).
  - After: the clean policy.
- **Baseline, measured before registration:**
  - 309 frames have a page, and 283 of them carry a primary tell: 751 tells in all.
  - By tell: placeholder 508, admits 111, boilerplate 71, na-line 55, one-row box 6 (lone na-cell 893).
- **The bar counts only pages with a primary tell before.** A page that has no pick after is listed, and it counts
  against criterion 3, not criterion 1.

## Success bar (all must hold)

1. **Tells fall.** On pages with any primary tell before, the total of primary tells after is at most 20% of the
   total before, a fall of at least 80%. Reported alongside: the share of those pages left with zero primary tells
   (the hypothesis says ≥ 80%) and lone na-cells before and after.
2. **0 invented numbers.**
   - `wave5_ag.foreign(pick, r1 source slide)` is 0 on every pick of cbest and cfill, against the r1 slide the
     content came from: the clean pass only removes or rewrites text.
   - Every number in a clean fill is among the facts' numbers.
   - Every clean fill still passes `check_fill` against the facts.
3. **K counts** (zero-valid, at least 2 picks, choice of form):
   - the clean policy is no worse than r1's policy arm: 169 / 192 / 135;
   - cbest is no worse than AG best on frames that do not use the fill: 214 / 164 / 129.
4. **The eye check.**
   - The sample: 20 frames, seeded (`random.Random(20261224)`), drawn among frames whose first pick changed
     beyond the firm's name (a panel, row, column, footnote or bullet went, or another text changed).
   - Before and after are drawn as PNGs, and I read each one.
   - I look at the after page first, on its own, and ask whether a removal left a visible gap or a new empty band.
     Then I compare it with before and ask whether it reads emptier.
   - **Fail if more than 3 pages show a visible gap from a removal.** The count of emptier pages is reported.
5. **Tests.** The golden test is green and the full suite passes, after merging `research/benchmark-validity` again.

The budget is 150 model calls; the cost is logged. Results are appended below this line only. Negatives are
reported.

## Outputs

These sit in `firm-memory-hor/r2-clean-copy/`:
- `before.json`, `clean/<content>.json` (with the model log), `sweep/`, `stats.json`;
- `pages/<frame>/{before,ours}.png`, unmasked;
- contact sheets `sheet-proxy-*.png` and `sheet-sample-*.png` (before | after | real);
- `manifest.json` as `[{page, ours_png, real_png}]` for round-3 scoring with the graded scorer. Real pages are as in
  r1's `proxy-index.json`.

## Results (appended 22 December 2026; the rules above are unchanged)

Full write-up: [../2026-12-23-hor-r2-clean-copy.md](../2026-12-23-hor-r2-clean-copy.md). 11 model calls, $0.33.

| criterion | result | |
|---|---|---|
| 1 | 708 → 5 primary tells (−99.3%); 273 / 275 pages cleared | PASS |
| 2 | 0 foreign tokens on 687 after pages; 0 fill numbers outside the facts; `check_fill` clean | PASS |
| 3 | clean policy 175 / 189 / 135 (vs 169 / 192 / 135); cbest 219 / 158 / 129 (vs 214 / 164 / 129) | **FAIL** |
| 4 | 1 page with a visible gap from a removal (2 counting a borderline page); 3 read emptier | PASS |
| 5 | golden test and full suite green | PASS |

**Not supported as registered:** criterion 3 fails.
