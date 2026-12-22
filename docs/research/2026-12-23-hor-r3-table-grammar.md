# HOR-r3 table grammar: per-book table style read from the book's other pages

Protocol: `docs/research/protocols/HOR-r3-table-grammar.md` (registered in f9f3287 before any after render; the
results are appended there). Arm: table design. Verdict: **not supported** (+1.15 of 7, where the bar was +2.0).

## Question
Can the renderer draw a page's tables more like the bank's own tables if it learns the table grammar of the page's
book (header band, header text, header rule, body separation, summary rows, number alignment) from that book's OTHER
table pages, never from the page itself?

## What was built
- `src/firm_memory/table_style.py`, opt-in and shaped like `chart_style`:
  - `grammar_for(page)` finds the book (exhibit folder) a corpus page belongs to;
  - `profile(prof, g)` sets the `STYLE['table']` keys the renderer already reads;
  - `post(pptx, g)` edits the written table XML to draw one header rule per column, remove the rule above summary rows
    or box them, and centre numbers.
  - With no grammar, every function returns its input unchanged, and the golden byte-identical test stays green.
- `GRAMMARS` holds 10 books, each read by eye from up to 4 training pages, with colours sampled from pixels. Every
  value cites its pages in a code comment. A test checks that no training page is one of the 20 Q test pages.
- `tests/test_table_style.py` gained 5 tests, written red first.

## Result (author, 7 attributes on 13 board-4 table pages)
- Before 55/91 (4.23), after 70/91 (5.38): **+1.15**.
- 8 of 13 pages gain (62%, against a bar of 70%).
- Gains: CV-PREC +5, MO-DCF +4, and +2 on JPM-COMPS, CV-DCF, EV-DCF and KR-COMPS.
- Losses: GS-DCF −2 and JPM-DCF −2.
- MS-DCF and MS-PREC do not change: their book has one plain table among its training pages, and that table already
  matched.
- Defects: none new. Collisions (also against tables), overflow, wrapped cells and type share are identical before and
  after. There are 0 foreign number tokens, and the drawn-number counts are identical.
- Second rater (Opus, blind):
  - +0.46 (4.38 to 4.85); 6 pages gain;
  - agreement 75.3% and kappa 0.44 over 182 cells;
  - it scored two byte-identical MS-DCF renders differently, so its noise is at least one attribute per page.
  - Both raters agree on the direction and that the gain is below the bar.

## Why it fell short
1. **Variation within a book is the limit, not the extraction.**
   - GS's book centres numbers and rules body rows on its other tables (img014, img002). The DCF page does neither, so
     the grammar costs it two attributes.
   - JPM's book rules body rows on its comps pages, and its DCF page does not. Its comps header rule is black, and the
     DCF page's rule is grey (798881, sampled).
   - A grammar per book is a majority vote. Pages of a different kind in the same book (comps vs DCF) disagree with it.
   - This matches the wave 4 Z warning. The obvious next cut is a grammar per book **and page kind** (DCF / comps /
     precedents), which needs at least 2 training pages of the same kind per book. Many books do not have 2.
2. **Summary boxes are drawn on only one book.**
   - The real CV-COMPS and CV-DCF outline their summary rows in a box, but CV1's training pages tie on the box cue
     (g07 fill, g10 box, g05 rule), so the grammar keeps "rule above". EV-PREM is the same case.
   - The box code exists, but only CV2 uses it, and there it scores (CV-PREC 7/7).
3. **Some attributes are not table grammar at all.**
   - KR's light grey header band, MO-PREM's navy spanner band and its vertical rules, and EV-PREM's blue header
     segments come from things the training pages tie on, or that only this page does. A grammar cannot learn them
     without seeing the page.

## Bug found and fixed before scoring
On the first after render, "segments" had set `header_rule` to null. The renderer draws the rule above subtotal rows
in the header rule's colour, so EV-DCF's black total rules came out blue (the theme colour). Now:
- the profile keeps the grammar's colour and weight;
- the post-pass alone clears the header cells' border.

There was one fix and one re-render, both before any score was written. The test was updated to match.

## Renderer hooks recorded, not built (out of scope: render_pptx.py was not edited)
- Per-attribute subtotal rule colour (`subtotal_rule`): today it is tied to `header_rule`.
- Header text italic (CV-DCF's real header is bold italic).
- Summary label colour separate from the body (KR's real Mean/Median are green).
- Vertical rules between column groups (MS-DCF, CV-DCF, MO-PREM).

## Files
- Code: `src/firm_memory/table_style.py`; tests: `tests/test_table_style.py`.
- Outputs (outside the repo): `<workspace>/firm-memory-hor/r3-table-grammar/`
  - `r3.py` is the driver;
  - `pages/<KEY>/{before,after}/` holds the renders;
  - `sheets/` and `zoom/` hold the image sheets;
  - `train/` holds the training sheets;
  - `check.json`;
  - `author.json` and `rater.json`, with `rater.py`;
  - `manifest.json` covers 12 pages: EV-DCF has no r1 real-image pair. It was not scored.

## Not checked
- The bank-made reward scorer was not run on `manifest.json`.
- The grammar's effect on non-table pages was not checked: the pass touches only frames named "Table: ...", and only
  the 13 table pages were drawn.
- No human (owner) rating; the owner's labels were not opened.
