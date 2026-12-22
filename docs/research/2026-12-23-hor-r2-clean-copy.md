# HOR-r2 clean copy: remove machine-copy tells from generated text

- **Protocol:** [protocols/HOR-r2-clean-copy.md](protocols/HOR-r2-clean-copy.md), committed in adfc8a7 before any after spec existed.
- **Code (opt-in, test-first):**
  - `firm_memory.generate`: `copy_check`, `copy_repair`, `copy_guard`, `copy_prompt`, `clean_copy` and `clean_fill`, with 7 tests in `tests/test_generate.py`;
  - `firm_memory.spec`: `schema_v2(copy=True)`, `spec_prompt_v2(copy=True)` and `make_spec(copy=True)`, with 1 test in `tests/test_spec.py`.
  - The default prompts and outputs are unchanged, and the golden test passes.
- **Driver and outputs:** `<workspace>/firm-memory-hor/r2-clean-copy/`.
  - The driver is `hor_r2.py`.
  - The real pages there carry bank marks, so the folder stays local.
- **Model:** `claude-sonnet-5-5` through `llm.ask`. 11 calls of a 150-call budget, $0.33 as logged in `usage.jsonl`. No judge was run.
- **Owner answers:** not opened.

## Short version

The copy pass removes the tells: **708 primary tells on 275 pages fall to 5 (−99.3%), and 273 of 275 pages are left with none. There are 0 invented numbers.** It costs frames, so the registered bar **fails on criterion 3**.

| registered criterion | result | |
|---|---|---|
| 1. Primary tells fall ≥ 80% on the pages that had any | 708 → 5 (−99.3%); 273 / 275 pages cleared (99%) | **PASS** |
| 2. 0 invented numbers | 0 foreign tokens on 687 after pages (cbest + cfill picks, against r1's source slides); 0 fill numbers outside the facts; every cleaned fill passes `check_fill` | **PASS** |
| 3a. Clean policy no worse than r1 policy (169 / 192 / 135) | **175 / 189 / 135**: 8 frames lost, 2 gained | **FAIL** |
| 3b. cbest no worse than AG best (214 / 164 / 129) | **219 / 158 / 129**: 9 frames lost, 4 gained | **FAIL** |
| 4. Eye check on 20 seeded pages: ≤ 3 with a visible gap from a removal | 1 gap (2 if a borderline page is counted); 3 pages read emptier | **PASS** |
| 5. Golden test and full suite | golden test green; full suite 1335 passed, 7 skipped, after merging `research/benchmark-validity` (cbdd99d) | PASS |

**Overall: not supported as registered.** The text fix works and is safe, but it loses 6 net frames under the policy. An exploratory re-sweep (section 3) shows that most of the loss is structural, not the longer firm name.

## 1. Tells before

These are measured on the first pick of each frame under r1's policy arm, which has 309 frames with a page.
- **283 pages carry a primary tell: 751 tells in all.**
  - placeholder ("the Advisor") 508
  - admits missing data 111
  - boilerplate 71
  - all-n.a. line 55
  - one-row box 6
  - lone n.a. cells, secondary: 893
- **The checker was also run on the 20 board-4 transcriptions as a control.** These are the banks' own content, so every tell on them is a false positive.
  - Only 2 of 20 carry a primary tell, one each: a JPM note "where not available" and a Citi boilerplate keyword.
  - 5 of 20 print lone NA or NM cells, 79 of them on Kroll's comps page. That is why lone n.a. cells were registered as secondary: banks print them too.

## 2. What the pass did

**Rules first, on all 55 contents.**
- "the Advisor" becomes "Kestrel Lane Advisory".
- All-n.a. lines and n.a. card fields are dropped. Examples:
  - SOHO2.1's "Offer Price per Share: n.a. – … not stated in the source" field;
  - GS-DCF-v2's bridge cards, which all read "Not disclosed";
  - KR-COMPS's all-NA peer rows.
- One-row boxes are dropped.
- Number-free notes that admit missing data or are boilerplate are dropped. Example: SOHO2.1's "Note: Offer price per share, implied equity value and Unaffected Date are not given in the source and are shown as n.a."

**Then the model, once each, on the 11 contents where primary tells remained.**
- All 11 replies passed the guard: no new number, every panel kept, no new shape problem.
- Typical edits:
  - "(3) Unaffected Price derived from the $6.38 implied value at a 30% premium (and $7.86 at 60%); not separately stated in the source materials." loses the final clause.
  - "Healthcare services deals deemed relevant by professional judgment; none directly comparable." becomes "Selected healthcare services transactions announced between 2015 and 2026." (both years are already on that slide).
  - "Pricing date n.a. in source." is dropped from a KR source line.

**Fills.** `clean_fill` drops r1 fill items that admit missing data or are boilerplate, and one-row assumption boxes.

**What is left after:** 5 tells on 2 pages.
- SOHO1.1@5: 4 all-n.a. rows. The composer's pick re-cuts a table, so a row that was mixed in the content becomes all n.a. on the page.
- G:MQ-FF@0: a one-row "Reference prices" box that the composer builds.

Both come from compose transforms, which the copy pass does not see.

## 3. Frame counts (K's 478 frames)

| arm | zero-valid | ≥2 picks | choice of form | lost / gained |
|---|---|---|---|---|
| AG best / r1 best | 214 | 164 | 129 | |
| **cbest** (clean slides) | **219** | **158** | 129 | 9 / 4 vs r1 best |
| r1 policy | 169 | 192 | 135 | |
| **clean policy** | **175** | **189** | 135 | 8 / 2 vs r1 policy |

**Frames lost under the clean policy:**
- CITI14.a@6
- GS-FF-v2-s2@6
- EV-PREC-v2@1 and @7
- MQ-DCF-v1@2
- KR-COMPS-v1@5
- SOHO1.1@6 and @7

**Gained:** MS-FF-v2-s4@7 and SOHO1.3@1.

**Why.**
- **The guess was the firm's name.** For three of the losing contents (CITI14.a, EV-PREC-v2, GS-FF-v2-s2), the base slide changed only by the name, and "Kestrel Lane Advisory" is 21 characters against 11 for "the Advisor".
- **Exploratory, not registered (`explore-targeted.json`).** I re-swept the 13 lost frames with the short name "Kestrel Lane" (12 characters). **Only 3 came back:** GS-FF-v2-s2@6, SOHO1.1@6 and SOHO1.1@7.
- **So the name is a minor cause.** The rest are structural:
  - KR-COMPS-v1 (4 frames), MQ-DCF-v1@2, MO-DCF-v1@1 and SOHO2.1@3 lost their only valid page after something was dropped:
    - KR-COMPS-v1: rows;
    - MQ-DCF-v1: an n.a. row and a note;
    - MO-DCF-v1: one boilerplate footnote;
    - SOHO2.1: a card field.
  - The changed shapes then fail fit, orphan or ragged rules. Even dropping one note changes where the notes block ends.
  - EV-PREC-v2@1, @7 and CITI14.a@6 are fill frames. After `clean_fill` removed boilerplate commentary, the augmented slide no longer composes validly.
- **Next fix.** The shorter firm name is a cheap partial fix. The larger one is to re-plan the layout after a removal, through the composer's `probe` or a re-compose with the removal as a candidate, rather than only dropping.

**One frame unfinished.** MS19@4 did not finish in the clean-fill sweep, as in r1. It counts as best, which is conservative; it is zero-valid under both.

## 4. Eye check (20 seeded pages, `sheet-sample-01…05.png`)

The 20 frames come from the 144 whose first pick changed beyond the firm's name. I read each after page alone first (`eye-after-only-1…5.png`), then before beside after.

- **Visible gap from a removal: 1.**
  - EV-PREC-v1@9: the left methodology column drops from 3 bullets to 1, two of them boilerplate "professional judgment" items. It leaves an empty column beside the deal table.
- **Borderline: SOHO2.1@3.**
  - Its first pick changed form: methodology bullets, cards and two tables, where before there was a key-terms box and a bar chart.
  - It has a small band under the methodology bullets. That band comes from the stretch, not from the removed field.
- **Read emptier: 3.**
  - EV-PREC-v1@9.
  - SOHO2.1@3, which lost the chart.
  - KR-COMPS-v2@0: the first pick no longer carries the revenue bar chart, so the cards run full width.
- **The rest are the same page with cleaner text**, or fuller (GS6@5 gains a methodology column).
  - GS-DCF-v2@6 loses its "Not disclosed" bridge cards. Its assumption box takes the space, with no band.
- **Pre-existing bands are not counted.** CV-DCF-v1@0, GS-FF-v1@3 and SOHO1.1@3 show the same band before and after.

**Still visible and not a primary tell:**
- lone "n.a." cells, such as SOHO1.1's VWAP reference prices and the n.a. terminal-year revenue on the GS DCF pages;
- a fill bullet saying "Projections were not audited", which the keyword list misses because its key is "not been audited".

## 5. Proxy set for round 3

- **`manifest.json`:** 17 entries as `{page, ours_png, real_png}`. Our page is `pages/<frame>/ours.png`, unmasked, and the real page is the one in r1's `proxy-index.json`.
- **`sheet-proxy-01…05.png`:** before | after | real.
- **On SOHO2.1@0:** the "n.a." offer field, the n.a. note and the one-row "Key Assumptions" box are gone. The premiums table, the cards and the chart are unchanged.

## What failed, and what I did not check

**Failed:**
- Criterion 3: −6 net frames under the policy and −5 under cbest.
- About 5 copy tells remain, from compose transforms.
- The keyword list misses paraphrases such as "were not audited".

**Not checked:**
- Owner or proxy scores (round 3's job).
- Faces (`pdffonts`).
- Pages beyond the first pick, and continuation pages.
- Whether naming "Kestrel Lane Advisory" in source lines, such as "summary of Kestrel Lane Advisory financial analyses", reads as natural to a banker. Every page was already "prepared by" the fictional firm.
- The opt-in `make_spec(copy=True)` path ran in unit tests only, not on live generations.
- The eye check is mine and not truly blind: I saw the after page alone first, but I knew it was the after page.
