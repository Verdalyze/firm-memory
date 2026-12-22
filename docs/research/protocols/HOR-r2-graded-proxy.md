# HOR-r2 graded-proxy: a single-page tell count that moves when we fix tells

Registered 22 December 2026 on branch `hor-r2-graded-proxy`, before any panel call of this experiment. The images were
staged and looked at (crops checked on contact sheets) before this file was written; no model has seen them. Results
are appended at the end; nothing above the results heading is edited once data exists.

## Why
HOR-r1's pairwise panel picked the real page on 17/17 pairs and 120/120 views, so its fool-rate is 0 everywhere and
gives no graded reward. Its tells were partly provenance marks we must not copy (stamps, hand-drawn circles, client
logos), partly a masking giveaway (a grey box from the real page's logo position covering our table), and partly our
own defects (duplicated labels, plain "(1)" footnotes, "n.a.", "the Advisor", notes layout).

## Hypothesis
A model panel that sees ONE page at a time, cropped to the exhibit body with marks erased rather than boxed, and lists
the visible tells, gives a graded score that (a) drops on pages where HOR-r1 board4-tells removed tells, (b) stays put
on byte-identical pages, (c) is lower on real bank pages than on ours without being degenerate, and (d) is repeatable.

## Presentation (code: `scripts/hor_proxy.py`, `prepare`, `CROPS`, `EXTRA_REAL_MARKS`, `DROP_REAL`)
- Every image is resampled to 1400 px wide (Lanczos), then marks are erased, then cropped, then saved as JPEG q85.
  Our pages (PNG) and the real pages (JPEG) thus go through the same final encoding.
- **Crop.** One registered (top, bottom) pair of page fractions per page key, the same for our before page, our after
  page and the real page (`CROPS`). Top is just under the lowest title or subtitle line of any of the three versions;
  bottom is the page bottom, or (EV-PREM 0.915; MS pages 0.935) just above a footer row that holds only marks (logo,
  project name, page number). Notes stay in: several HOR-r1 fixes are in the notes. Values were set by eye on gridded
  sheets and checked on contact sheets of the cropped images. Known residue: MS-FF's crop at 0.197 clips the top of
  two real chart labels; CITI-PREM, GS-DCF and others keep a thin page-number bar of ours.
- **Erasing, not boxing.** A mark is removed by filling its box (+2 px) with the median colour of a thin ring around
  it, so no grey box is left for a judge to notice. Each image erases only its own marks:
  - our pages: our logo, page number, page bar and Kestrel footer boxes, read from the page's pptx (`our_boxes`);
  - real pages: the board-4 mark boxes (`wave5_ag_board.MASKS`) plus GS-FF's A–D badge circles
    (`EXTRA_REAL_MARKS`), all set by eye before any data.
  An erase box is never applied to an image where it would cover that image's content: cross-applying a box to the
  other side is not done, since an erased blank area is invisible anyway. This replaces board 4's "same grey boxes on
  both sides" rule, whose box on our table was itself a giveaway.
- **Dropped real items** (marks that cannot be erased without erasing content; the before/after pages of these keys are
  still scored):
  - GS-PREC: client logos stand in for acquirer and target names;
  - JPM-COMPS: client logos stand in for company names;
  - JPM-FF: client logos (an oval company mark, a tower-company logo) and a "for reference only" stamp inside the chart;
  - MS-DCF and MS-PREC: hand-drawn red circles around values.
  So the real set (c) has 12 pages. Kept on real pages, as house furniture rather than marks: KR-COMPS's green corner
  triangle, MS-FF's numbered badges, the dashed boxes of MS-FF.

## Panel
- Model `claude-opus-5-5` via `firm_memory.llm.ask(prompt, cwd=<temp dir holding only page.jpg>, tools="Read")`.
  Each call is a fresh session in a fresh temp folder. 3 independent judges per image.
- **Prompt (verbatim, `PROMPT_TELLS`):**
  > Read the image page.jpg in this folder. It is the body of one slide from an M&A board book: the title band and
  > page footer are cropped away, and logos may have been erased. List every concrete, visible defect on it that
  > suggests the page was NOT produced by an investment bank's own presentation team, i.e. anything a bank's graphics
  > team would not let through. List only flaws you can point to on the image, not matters of taste and not facts you
  > cannot check. For each give one tag from: labels and text, notes and footnotes, placeholder or wrong content, type
  > and fonts, table style, chart design, colours, spacing and alignment, density and fill, rules and lines, other; a
  > box [x0, y0, x1, y1] as fractions of the image width and height (0,0 is the top-left corner) around the flaw; and
  > a short description. Then give bank_made: your 0-100 confidence that a bank's own team produced this page. Answer
  > only JSON {"tells": [{"tag": "...", "box": [x0, y0, x1, y1], "what": "..."}], "bank_made": 0-100}. An empty list
  > is a valid answer.
- A reply without a `tells` list is retried once (each retry counted). Unknown tags become "other"; unreadable boxes
  become the whole image.

## Scores (fixed now)
- **Primary: consensus tell count** of an image. Two tells from different judges match if they have the same tag and
  either their boxes overlap with IoU ≥ 0.1 or their centres are within 0.08 of the image. Matching tells are linked
  (union-find over all tells of the 3 judges); each linked group that holds tells from ≥ 2 distinct judges counts 1.
  The page score is that count (the "mean" over pages is taken in the bars).
- **Secondary: bank_made**, the mean of the judges' 0–100 confidence (higher = more bank-like). Reported beside the
  primary for every bar, with the direction flipped; it decides nothing.

## Validation sets
- (a) **Sensitivity.** HOR-r1 board4-tells' 10 changed pages (CITI-PREM, CV-COMPS, CV-DCF, CV-PREC, GS-FF, GS-PREC,
  JPM-FF, MO-DCF, MO-PREM, MS-FF) and 7 byte-identical pages (EV-PREM, GS-DCF, JPM-COMPS, JPM-DCF, KR-COMPS, MS-DCF,
  MS-PREC), before and after (`r1-board4-tells/pages/<key>/{before,after}/best.png`). The identical pages' before and
  after images are byte-identical after preparation too, but are judged by separate calls.
- (b) **Test-retest.** The 17 after images judged a second time (run `retest`), 3 fresh judges each.
- (c) **Real pages.** The 12 kept real pages (raw pages from the wave 4 Q folder, erased and cropped as above).
- (d) **Exploratory.** Board-4 owner misses (3) against hits (14), read from the private key and answers only at
  scoring time. Board 4 showed the before pages. Reported as aggregates: mean before-score, real-score and
  (before − real) on misses vs hits, with n. Nothing is decided by (d).

Calls: 46 images × 3 (main) + 17 × 3 (retest) = 189, plus retries; hard cap 300. Cost logged per call.

## Success bar (all four must hold; primary score)
1. after < before (strictly) on ≥ 7 of the 10 changed pages;
2. median |after − before| over the 7 byte-identical pages ≤ 0.5 tell;
3. mean real-page score < mean after-page score over the same 12 keys, AND at least 3 of the 12 real pages score
   within [min, max] of those 12 after-page scores (the score is not degenerate);
4. Spearman (mid ranks) between the main and retest after-page scores over the 17 pages ≥ 0.6.

If all four hold, `hor_proxy.py tells` is recommended as the round-3 reward. If any fails, that is the result.

## Checks before claiming
- Contact sheets of the cropped and erased inputs (done before this file) and of a sample of flagged tells, read by eye.
- At least 15 consensus tells spot-checked against the images; the count visibly true is reported.
- Headline numbers recomputed by a second, separately written script from the raw panel logs.
- Raw panel JSON and every image stay in `firm-memory-hor/r2-graded-proxy/`; only aggregates enter the repo.

## Round-3 command
`env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run --with pillow python scripts/hor_proxy.py tells MANIFEST OUT_DIR [JUDGES]`
with MANIFEST a JSON list of `{"page": key, "ours_png": path, "real_png": path}` (optional `crop`, `erase_ours`,
`erase_real`). Writes `OUT_DIR/scores.json`.

## Results
(appended below after the data)

### Results (appended 22 December 2026, after all 190 calls were on disk)
- 190 calls (138 main, 51 retest, 1 retry); 0 invalid replies; $13.77 reported by the CLI.
- Primary (consensus tell count): (1) 6/10 changed pages lower — **fail**; (2) median |Δ| on identical pages 1.0 —
  **fail**; (3) mean real 3.92 < mean ours 5.92 over 12 pages, 8/12 real pages inside our range — pass; (4) retest
  Spearman 0.870 — pass. **Registered bar not met; the primary is not adopted as the round-3 reward.**
- Secondary (bank_made, reported only): 8/10; median |Δ| 2.3 points; 56.3 real vs 37.3 ours; Spearman 0.929.
- Recomputed by a separately written script from the raw replies; all numbers match.
- Write-up: `docs/research/2026-12-23-hor-r2-graded-proxy.md`.
