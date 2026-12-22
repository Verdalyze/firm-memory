# HOR-r1 board4-tells: removing renderer tells on board 4's pages

Protocol: [protocols/HOR-r1-board4-tells.md](protocols/HOR-r1-board4-tells.md), committed before any "after" page was drawn. Code (all opt-in, default off) is in `src/firm_memory/render_pptx.py`, with tests in `tests/test_render_pptx.py`.

The driver and every image sit outside the repo, in `firm-memory-hor/r1-board4-tells/`, because the images include bank pages:
- the driver: `hor_r1.py`;
- the opt-in keys used: `tells.json`;
- renders: `pages/<page>/{before,after}/`;
- contact sheets (before | after | real): `sheets/`;
- the proxy set: `pairs/<page>/{ours.jpg,real.jpg}`;
- logs: `after.log`, `numbers.json`, `kstats.json`, `ksweep.log`.

No judge was run. Owner labels were not opened.

## Short version
- **Tells removed on 10 of the 17 board-4 base pages** (bar ≥ 5): **pass.**
- **New defects on the 20 pages: 0.** This holds for the amended reflow rule (D1). The registered first version shrank type on two pages; the details are below.
- **Golden test and full suite green:** 1277 passed, 6 skipped, after merging `research/benchmark-validity` (6acfa24). **Pass.**
- **Invented numbers: 0.** There are 0 foreign number tokens on the 19 drawn pages, before and after, and 0 on the 590 pages of the K sweep. **Pass.**
- **K's 478 frames:** 214 zero-valid, 164 with ≥2 picks and 129 with a choice of form, the same as AG best. No frame was gained or lost. **Pass (no worse).**

## What changed (opt-in keys)

| key | fixes | where it was switched on |
|---|---|---|
| `labels.dedupe` | A line, marker or bars label that already shows its value is drawn alone ("Median: 40%", not "Median: 40%: 40%"; no second value line under "Offer Price: $9.00"). Numbers are compared at the value's printed precision. | all pages, K sweep |
| `notes.reflow` | Note columns break only between whole notes. Fewer columns than the profile's are used only when the block is no taller (D1). The notes' right edge is clamped to the body's right margin. | all pages, K sweep |
| `notes.hang` | Labels such as "Source:", "Note:", "(1)" and "1." are set in their own column, with the text wrapped beside them, as CV and MO print them. | CV, MO (read by eye from their real pages) |
| `fit.head_widths` | Spare table width goes first to a header that would otherwise wrap past `header_lines`, before the type shrinks. | all pages (it acts only on CV-COMPS and CV-PREC) |
| `fit.header_lines: 3`, MO `notes.columns: 2, x1: 0.84` | House readings taken by eye from the real pages. | CV; MO |

A `fit.wrap_text` option (letting text columns other than the first wrap) was tried before the after render. It gained nothing on CV-PREC, KR-COMPS or CV-COMPS, so it was deleted rather than shipped.

## Per page: what I saw on the before | after | real sheets

**Changed and better (10 base pages):**
- **CITI-PREM:** "Median: 40%: 40%" now reads "Median: 40%". The note no longer breaks mid-sentence across two columns: it is one full-width block, as on the bank page.
- **GS-FF:** "Offer: $ 16.50: 16.50" now reads "Offer: $ 16.50".
- **GS-PREC:** all three median labels are deduplicated ("Rehab Median: 8.9 x" and the others). The LTAC label now sits beside its line instead of being stacked.
- **MS-FF:** the four line labels lose their second value line, and "Average: $7.17: 7.17" and "1M Unaffected VWAP: $4.92: 4.92" are deduplicated. The rest is identical.
- **JPM-FF:** "Offer price: $8.50: 8.50" now reads "Offer price: $8.50".
- **CV-COMPS:**
  - The type rises from 0.62 to 0.81 of house size, now at scale 1.0. The table fills the width, as the bank's does.
  - The notes hang their "Source:", "Note:", "(1)" and "(2)" labels, as on the bank page.
- **CV-PREC:** the type rises from 0.75 to 0.82, and the notes hang "Source:" and "(1)".
- **CV-DCF:** the notes hang "Source:" and "Note:", matching the bank page. Nothing else changed.
- **MO-PREM:**
  - The notes are now two columns with hanging labels, ending at about 0.84 of the width.
  - Before, they were one run to the page number. That matches the bank's layout.
  - Table type is unchanged.
- **MO-DCF:** the notes hang their labels and end at about 0.84 of the width. They stay in one column: two columns would be taller under D1.

**Unchanged (byte-identical PNGs), 7 base pages:**
- EV-PREM, GS-DCF, JPM-COMPS, JPM-DCF and KR-COMPS: no targeted tell applies.
- MS-DCF and MS-PREC: their notes already broke between whole notes, so reflow leaves them as drawn.

**Outside the 17 base pages:**
- CITI-FF: the labels are deduplicated and the notes are one column. The two reference-line labels still overlap (4 collisions, the same as before), so it stays broken.
- EV-DCF: identical to before.
- CITI-DCF: still does not draw.

**New-defect checks (after, all 20 pages):** against before, there is no change in collisions, collisions with tables, overflow or wrapped cells. Type share and least share are equal or higher on every page, and scale is equal or higher. On the sheets I saw no clipping, overlap or unreadable type that was not there before.

## Registered first version and deviation D1 (reported, not hidden)
The registered reflow rule took the fewest columns that fit `max_h`. In that first "after" render (kept in `pages-registered-v1/`), two pages got a taller single-column notes block, and their body type shrank:
- MS-DCF: least share 0.74 → 0.68, with wrapped cells 2 → 1.
- MS-PREC: least share 1.00 → 0.95.

On the sheet, MS-DCF's sensitivity grid visibly shrank. Under the registered success bar, that is 2 new defects, so the registered version **fails criterion 2**.

D1, applied after seeing those data: fewer columns are taken only when the block is no taller than at the profile's column count. With D1 there are 0 new defects. The cost is that MS-DCF and MS-PREC keep their two note columns, while the bank prints one. Every result above is for D1.

## Remaining tells I could see (not addressed)
- **Type, on pages where height binds:**
  - KR-COMPS stays at 0.85; its bank page looks smaller still, so the house size may be mismeasured.
  - MO-DCF 0.73, MO-PREM 0.82, MS-DCF 0.74 and EV-DCF 0.52 are unchanged.
  - EV-PREM draws at a mismeasured house size of 18pt, so its type is larger than the bank's.
- **Chart design:** JPM-FF, MS-FF and CITI-PREM (legend and colours against the bank's single colour and dashed median).
- **Other furniture:**
  - logos as text (GS-PREC, JPM-COMPS);
  - GS-FF's missing A–D badges and its duplicated "Public Market Perspectives" label (the bank merges these);
  - CV's green headers, against the bank's black;
  - MO-PREM's mixed table type sizes and repeated headers;
  - very small notes type on CITI-PREM.

## What this does not show
- **Whether the owner, or the owner-proxy, now tells the pages apart less often.** The proxy set is built (17 pairs, board-4 masking) but not scored. That is round 2's job.
- The eye check is mine alone, and it is not blind.
- The house readings for CV and MO (hang, columns, x1, header_lines) were set by eye from the same real pages they are compared with. A style extractor does not produce them yet, so the CV and MO gains are in-sample.
- The K sweep checks layout counts and spec-level numbers. It does not render K's pages, so dedupe and reflow are not seen there.
- AG's best sweep had continuation pairs on 141 frames, and this one has none. The registered counts (zero-valid, ≥2 picks, choice of form) do not use them.
