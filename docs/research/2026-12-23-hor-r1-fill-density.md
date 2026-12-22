# HOR-r1 fill-density: fill short pages with source-backed material

- **Protocol:** [protocols/HOR-r1-fill-density.md](protocols/HOR-r1-fill-density.md), committed in 9e1eec3 before any fill call, after page or after-page density number.
- **Code:** `firm_memory.generate.fill_prompt / check_fill / add_fill / make_fill`, added test-first with 8 tests in `tests/test_generate.py`. The feature is opt-in: nothing calls it by default.
  - The renderer, fit and collide code were not touched.
  - The golden byte-identical test passes.
- **Driver and outputs:** `<workspace>/firm-memory-hor/r1-fill-density/` (`hor_r1.py`). The driver sits outside the repo because the brief limits repo edits to the generator, its tests and these two documents.
- **Model:** `claude-sonnet-5-5` through `llm.ask`.
  - 75 calls of a 150-call budget: 1 pilot, 55 first asks and 19 repairs.
  - Cost $8.21 as logged in `usage.jsonl`.
  - No judge was run.
- **Owner answers:** not opened.

## Short version

The fill rescues frames and adds variety, but it does not bring short pages to real-page ink. **The registered bar fails on 2 of 6 criteria (density and rescue), is partly met on filler, and passes on numbers, tests and frame counts.**

| registered criterion | result | |
|---|---|---|
| 1. Median ink ratio on the short set within 0.9–1.1 | **0.626 after** (n = 18), from 0.486 before (n = 12). On the 12 frames with both pages: 0.486 → 0.578, higher on 10 of 12. Only 3 of 18 after pages are in the band. | **FAIL** |
| 2. At least 5 of the 8 centring-rescue frames get a valid page with no empty band under the title | 6 of 8 get a valid, non-framed page. By eye, 4 are clean. The other 2 keep visible mid-page bands. | **FAIL (4/8)** |
| 3. No added item is redundant filler | 0 repeats and 0 restatements of the page (enforced by the check). But by my reading, about 58 of 421 items (14%) are generic disclaimer or "professional judgment" boilerplate, and 7 assumption boxes have a single trivial row. | **partly** |
| 4. 0 unmatched numbers | 0 foreign tokens on 152 fill-arm pages; 0 fill numbers missing from the facts | PASS |
| 5. Golden test green; full suite passes | golden test green; full suite 1286 passed, 6 skipped (after merging research/benchmark-validity at 30ed350) | PASS |
| 6. Policy frame counts no worse than AG best (214 / 164 / 129) | **169 / 192 / 135**: 45 frames gained, 0 lost | PASS |

**The drift control matches AG exactly.** Today's re-run of AG best gives 214 / 164 / 129, AG's recorded numbers.

## 1. What banks put on short pages (catalogue)

I read 44 real pages by eye:
- all 24 analysis pages of the Morgan Stanley Soho book (`catalogue/ms-soho-book.png`);
- the 20 Q pages from 9 banks (`catalogue/q-real-1.png`, `-2.png`).

**Commentary column** (bullets on method, basis and assumptions, about 20–25% of the width, left or right):
- In the Soho book it appears on 16 of 24 pages. It is Morgan Stanley's default way to fill a page.
- Among the Q pages it appears on 5 of 20: Citi FF "Assumptions", Goldman FF "Comments", and MS DCF, PREC and FF.

**Subtitle message line** (units, valuation date or a one-line finding): on about 21 of 24 Soho pages and most Q pages.

**Footnotes:** on 19 of 20 Q pages, 2–10 lines, about 4–10% of the page height.

**Boxed criteria or assumption block:** 1 of 20 Q pages (Evercore premiums, "Transaction Selection Criteria", about 20% of the height). In the Soho book, one "Key information reviewed" box plus small boxed notes on 3 pages.

**Takeaway boxes:** none as such. The one numbered "observations" page in the Soho book is a text page in its own right. This agrees with the existing takeaway ban.

The fill was built from these findings: a commentary column, an assumption box, and up to 3 methodology footnotes. Each item must quote the filing, and each number in an item must appear in its own quote.

## 2. The fill

- **Generated:** 55 contents; 54 passed the check, 1 failed after its repair.
- **The failure, MQ-DCF-v1:** the model wrote "Q4 FY2025" where the quote says "fourth quarter". The registered number rule rejected the "4". This is the check working as designed, and it costs one of the 8 rescue frames.
- **Items:** 421 in total (198 commentary points, 140 assumption rows, 83 footnotes). All are listed in `fill-items.md`; each fill with its quotes is in `fills/<content>.json`.
- **Pilot deviation:** after the first pilot call (SOHO3.1), the prompt gained one sentence: items must concern this page's exhibit. Commit 1b9a254, before any after page. The pilot had put DCF assumptions on a transaction-overview page. Its fill is kept in `pilot/` and was not used.
- **Football fields** get the commentary column only when they have no strip and no reference group, as registered. In practice this excludes almost every valuation-summary content in K's set. Those pages received footnotes only.

## 3. Frame counts (K's 478 frames)

| arm | frames | zero-valid | ≥2 picks | choice of form | gained / lost vs best |
|---|---|---|---|---|---|
| best (today) | 478 | 214 | 164 | 129 | |
| fill, everywhere | 237 of 478 run | 171 of 237 | 45 | 16 | 45 / 6 |
| **policy** (fill on short or zero-valid frames, else best) | 478 | **169** | **192** | **135** | **45 / 0** |

**The fill-everywhere arm did not finish.** Augmented slides have more panels and many more arrangements, so frames ran 10–60 times slower. I put the policy's frames first. The fill arm reached 237–239 of 478 frames, and its row is partial and not comparable to best. It also shows the cost: on 6 dense frames (KR-COMPS-v2, GS-DCF-v2, GS6) the added panels cost every valid pick. That is why the fill is policy-gated.

**Two policy frames were still unfinished** (MS19 frames 4 and 7, zero-valid under best). They count as best, which is conservative.

**Where the gains come from:**
- MO-DCF-v1 (9 frames), SOHO1.4, SOHO1.1, SOHO3.1, CV-DCF-v1 (5 each), SOHO1.3 (4), and others.
- Mostly pages "as written" with a commentary column (67 picks), then cards.
- I rendered a seeded sample of 8 gained frames (`sheet-gained.png`). Seven look like finished bank pages: precedents with an MS-style methodology column, and full DCF pages. One (SOHO1.1@5) has a thin commentary column with empty space under it.

**No pick is framed.** Centring stays off.

## 4. Short-page set and density

- **Set:** AG's 8 centring-rescue frames plus 12 K frames. Only 9 frames had a best page with body fill under 0.85, so the registered fallback took the 12 lowest. Body fill of best's first picks: median 1.00, 10th percentile 0.91.
- **Density:** ink share over the median ink of the same filing's real pages for that bank (`density.json`). Real-page medians:
  - Morgan Stanley Soho 0.145, Macquarie 0.153, Centerview 0.175, Evercore 0.135;
  - Goldman Select Medical 0.169, **Goldman Bumble 0.312**: its pages are filled yellow and grey, which counts as ink. That alone puts the 4 GS-FF frames near 0.3–0.47 whatever we draw.

| | before (best) | after (policy) |
|---|---|---|
| median ink ratio | 0.486 (n = 12) | 0.626 (n = 18) |
| same 12 frames | 0.486 | 0.578 (higher on 10 of 12) |
| median row_fill ratio | 0.489 | 0.645 |

**Where it works:**
- CV-DCF-v1@6: 0.44 → 0.68.
- CV-DCF-v1@7: 0.34 → 0.56.
- SOHO3.1 pages reach 1.07–1.13.
- SOHO2.1@0 reaches 1.01.

**Where it does nothing:** the valuation-summary contents (SOHO1.2, SOHO2.2, SOHO3.2, GS-FF ×4). They redraw as a ranges table or chart that cannot take a side column under the registered rule, so only footnotes are added (+0.02 to +0.04). This is the main reason criterion 1 fails.

**Outlier:** SOHO3.1@8 (J.P. Morgan frame) reads 2.14 because that house's grey footer band counts as ink.

**Before ratios are lower than the expected 0.7.** The "0.7x" from the research map was measured on other pages.

## 5. The 8 centring-rescue frames, by eye (`sheet-01.png`, `sheet-02.png`, full pages in `pages/`)

| frame | policy | eye |
|---|---|---|
| SOHO2.1@0 | 4 picks | **clean**: methodology row, key terms beside premiums, benchmark bars, one-row assumption box. A full page with no band. |
| SOHO3.1@0 | 2 picks | **clean**: gaps of about 6% between rows, no band under the title |
| SOHO3.1@2 | 4 picks | **clean, dense** |
| CV-DCF-v1@0 | 4 picks | **clean**: methodology bullets, inputs table, evolution table, assumption box |
| SOHO3.1@6 | 1 pick | **fails**: two mid-page bands of about 7–8% (after the methodology row and after the cards) |
| SOHO3.1@8 | 1 pick | **fails**: the same two bands |
| SOHO2.3@6 | none | no valid page (the fill did not cure the orphan and fit rejections) |
| MQ-DCF-v1@6 | none | the fill failed its number check, so there is no augmented content |

**4 of 8 are clean (bar: 5). The criterion fails.**

The two failures share a cause. The commentary is placed as a full-width first row: two short lines that stretch across the page. The row-stretch step then spreads the rest down the page. A side column would fit these pages better, but the composer ranked the first-row arrangement higher.

## 6. Filler audit

- **The check passes:** no item shares more than 60% of its words with another item or with the page.
- **Boilerplate by my reading:** a keyword screen flags 58 of 421 items as generic disclaimer or judgment language:
  - "selected using professional judgment";
  - "Projections have not been audited";
  - "no company is identical";
  - "inherently uncertain".

  These are true statements from the filing, and banks do print them, but they are low-information and some look like padding.
- **Trivial single-row boxes:** 7 assumption boxes have one row. Example: EV-PREC "Share count source: Company management". On EV-PREC-v2.a@1 and @3 this box is the only addition, because the page already had a commentary panel. Those pages still end about 25% short of the notes. I flag both as padding.
- **The strongest items** are page-specific method facts:
  - the selection criteria of the precedent set (16 all-cash, public-target, controlling-stake deals since 2004);
  - the closing-price window;
  - cash tax rate, SBC treatment, NOL basis;
  - de novo assumptions.

## 7. Proxy-ready set (not judged)

- **17 after pages** (every short frame where the policy used the fill), each paired with a real page of the same filing and kind, in `pairs/<frame>/{ours.jpg,real.jpg}`.
  - Masking and resampling as on board 4: `wave5_ag_board.prepared`, JPEG q85.
  - Masks were set by eye on gridded real pages (`masks/grid-*.png`), and a sample of pairs was checked after masking (`masks/check-pairs*.png`).
- **Singles:** the same 17 pages in `singles/` for a yes / fix / no panel. The index is `proxy-index.json`.
- **Pairing caveats:**
  - SOHO2.1 and SOHO3.1 pair with the MS "Summary of the Proposal" page, which is typed as a transaction overview.
  - The CV-DCF pages pair with Centerview's 5-year DCF build.
  - The Evercore real page is a precedents bar page.
- **Masking caveat:** the MS logo box is real-page-only, because on our default-house page it would cover our title. That asymmetry is a possible tell.

## What failed, and what I did not check

**Failed:**
- The density bar: the fill cannot reach summary and football-field contents under the registered placement rule.
- The rescue bar: 4 of 8, because of the first-row commentary placement.
- MQ-DCF-v1's fill was rejected by the number check.
- The fill-everywhere arm did not finish: it is too slow on dense pages.

**Not checked:**
- **The other 160 fill-arm picks on gained frames:** I looked at 8 of 45 gained frames, the 20 short-set frames and their pairs.
- **Faces:** no `pdffonts` check this round (`FONTCONFIG_FILE` was set for every render).
- **The deck-level selector:** not run.
- **Owner-proxy scores:** none (round 2's job).
- **Item relevance and boilerplate:** judged by eye and by a keyword screen, not blind.

## Renderer hooks that would help (recorded, not built)

- A football-field `side` column alongside a strip or reference group: today the slide's own side column is replaced by the strip or reference column. That would let summary pages carry the commentary banks print there (Goldman "Comments", Citi "Assumptions").
- A composer preference for a side commentary column over a full-width first row when the bullets are short. This belongs to compose ranking, not the renderer.
