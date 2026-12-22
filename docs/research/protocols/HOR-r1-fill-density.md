# HOR-r1 fill-density: fill short pages the way banks do (registered)

Registered 22 December 2026 on branch `hor-r1-fill-density`, which is reset onto `research/benchmark-validity`
(b39a471, which contains e8ce98b). This is before any fill call to a model, any "after" page and any density
number for an after page. Owner answers in `firm-memory-human-pairs/` are not opened by this experiment.

- Code under test: the generator's fill step (`firm_memory.generate.fill_prompt / check_fill / add_fill /
  make_fill`), added test-first in the commits after this file. Renderer, fit, collide and chart code are not touched.
- Driver: `<workspace>/firm-memory-hor/r1-fill-density/hor_r1.py` (outside the
  repo: the brief limits the repo edits to the generator, its tests and the two documents). Outputs in the same folder.
- Model: `claude-sonnet-5-5` through `firm_memory.llm.ask`, at most 150 calls in total, every call logged.
- Renders run with `FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf`.

## Hypothesis

Our pages run at about 0.7x the ink of real pages, and the owner rejects unfilled space (board 3). Centring only
moves the band (AD, AG). Adding the elements banks carry on short pages, each drawn from the source filing, raises
ink density on short pages to within 0.9 to 1.1 of the same filing's real pages. It also rescues the frames
centring would have rescued, without an empty band under the title and with 0 invented numbers.

## Arms

- **best**: AG's best configuration (`wave5_ag.ARMS["best"]`: calibration, anchor, wide, `balance="stretch"`,
  `tables=True`, conventions; no centring), re-run today on the 478 frames of `wave3_k.contents()` (drift control
  against AG's recorded 214 / 164 / 129).
- **fill**: the same configuration, with each content's slide replaced by `add_fill(slide, fill)`, where `fill`
  is the checked reply of one model call (plus at most one repair) on that content and its source filing.
- **policy** (the arm the bar is judged on): per frame, the fill arm's picks if the frame is in the short-page set
  or has zero valid picks under best, and the fill arm has at least one valid pick there; otherwise best's picks.

Centring stays off in every arm.

## Content types allowed (the fill)

Only these, each placed in a spec field the renderer already draws. Every item carries a verbatim quote from the
source facts.
1. **Commentary column**: a `bullets` panel of 2 to 5 short points on method, basis or assumptions (the Morgan
   Stanley left column, Goldman "Comments", Citi "Assumptions"). The composer places it (side column or first row).
   Football fields get it as a right `side` column, only when the slide has no strip and no reference group.
2. **Assumption box**: a `labelled` panel of up to 6 label / value rows (selection criteria, WACC range, valuation
   date, share count basis; Evercore's "Transaction Selection Criteria").
3. **Methodology footnotes**: up to 3 extra `footnotes`.

Not allowed: "key takeaway" or summary callouts (already banned by `spec.check`, an AI tell in the literature),
numbers that are not in the item's own quote, any bank name, new tables of data, and new charts.

## Facts, numbers and filler

- Facts: `spec.v2_facts(task, proxy.txt)` of the content's filing (the bank's opinion section plus management's
  projections). Content-to-filing map: SOHO*, MS9, MS18, MS19 to 0001140361-25-035726; GS5, GS6 to
  0001104659-26-043531; CITI14* to 0001193125-26-362085; swarm C contents to their swarm C task; G contents to
  their wave 2 G task. Bank names are scrubbed to "the Advisor" after the check, as the content was.
- `check_fill` (registered rules): each quote must occur in the facts (whitespace and quote marks normalised);
  every number in an item's text must occur among the numbers of its own quote; no two items may share more than
  60% of their words (Jaccard), and no item may repeat a string already on the slide at that overlap; titles may
  not match the takeaway ban; text lengths are capped (point 160, footnote 220, label and value 40 characters).
- On drawn pages: AG's `foreign(page, source)` check on every pick of the fill arm against the augmented slide, and
  every fill number against the facts. **Unmatched numbers must be 0.**

## Short-page set (fixed now)

- **The 8 centring-rescue frames** (best zero-valid, best+centre valid in AG's sweeps): SOHO2.3@6, SOHO2.1@0,
  MQ-DCF-v1@6, SOHO3.1@0, SOHO3.1@2, SOHO3.1@8, SOHO3.1@6, CV-DCF-v1@0.
- **Plus K frames with a short best page**: frames where best (re-run today) has at least one pick, and the first
  pick's body fill is below 0.85. Body fill = the share of the 32 rows of `compose.rule_values`'s occupancy grid
  (content box from the first body block down to the notes floor) holding any body block, on the pick as drawn in
  its own style. If fewer than 12 frames qualify, the 12 lowest-fill frames are taken; if more than 40, the 40
  lowest (ties by content id, then frame).

## Measures

- **Density ratio** (primary): `fidelity.measure(png)["ink"]` of the page, over the median ink of the same
  filing's real pages of the content's bank (`fidelity_validate.template_pages(corpus, accession, bank, cap=400)`,
  which drops cover, divider, contents and disclaimer pages). The page is the first pick, rendered by LibreOffice at
  the frame's width. Before = best's first pick; after = the policy arm's first pick. Frames where neither arm draws
  are listed and left out of the median. Secondary: `fidelity.features(png)["row_fill"]`, same ratio.
- **K counts** on all 478 frames for best, fill and policy: zero-valid, at least 2 picks, choice of page form.
- **Rescue**: for each of the 8 centring frames, whether the policy arm has a valid, non-framed pick, and by my eye
  whether it has an empty band under the title.
- **Filler**: every added item is listed in the write-up with its quote; I mark any that only restates the page.

## Success bar (registered)

All must hold:
1. On the short-page set, the median density ratio after is within 0.9 to 1.1 (before is expected near 0.7).
2. At least 5 of the 8 centring-rescue frames get a valid page under the policy arm with no empty band under the
   title by my eye check.
3. No added item is redundant filler: each states a distinct source fact (listed).
4. 0 unmatched numbers.
5. The golden byte-identical renderer test stays green; the full suite passes.
6. Policy K counts no worse than AG best: zero-valid at most 214, at least 2 picks at least 164, choice of form at
   least 129 (and no worse than today's best re-run).

Partial results are reported as partial. Negatives are reported.

## Proxy-ready set

For each short-set frame with an after page: the after page and, where the filing has one, a real page of the same
filing and kind (slide_type keyword match: premia, precedent, comparable/peer, DCF, summary/football, transaction
overview/terms), masked and resampled as board 4 (`wave5_ag_board.prepared`, JPEG q85), saved as
`pairs/<page>/{ours.jpg,real.jpg}`, plus single masked pages in `singles/`. No judge is run here.
