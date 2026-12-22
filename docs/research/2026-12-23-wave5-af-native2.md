# Wave 5 AF: native extraction, second confirmatory test

Protocol: `docs/research/protocols/AF-native2.md`, committed in `3f2077e` before its profiles were generated.
Extractor frozen at `80d7412`. Harness: `scripts/wave5_af.py`, which reuses `scripts/wave5_ac.py`. Outputs are
outside the repo, in `<workspace>/firm-memory-wave5-af/`:
- `heldout-profiles/`, `heldout/`: the 5 confirmatory profiles and their decks;
- `native/`: the external decks.

No model calls. The external decks stay in `firm-memory-native-decks/` and are not committed.

## Summary

1. **Confirmatory test: passed.** On 5 new random profiles (seed 20261224; 431 exercised fields), pooled recovery
   is **0.933** against a target of ≥ 0.90. Every profile is ≥ 0.85; the lowest are 0.878 and 0.882, so the margin
   is small.
2. **Development and spent sets.** AC's 9 development profiles went from 0.954 to **0.975**. AC's 3 spent profiles
   went from 0.864 to **0.969**; I fixed against those 3, so that second number is not a test.
3. **Byte-identical re-render (secondary): mixed, and worse on the new profiles.**
   - Confirmatory set: 0 of 58 pages are byte-identical.
   - AC development set: 25 of 97 (AC: 12 of 97).
   - Spent set: 0 of 30, and 1 page the recovered profile cannot draw.

   I found one cause after the freeze. It is a defect, described under "Defects found after the freeze".
4. **External decks.** Furniture on the master and layout is now read: rules, picture logos, slide numbers and
   tags. The rendered Kestrel page improved on 3 of 7 decks (UKCES, World Bank, Natural England). UKCES went from
   unreadable to fair. Natural England is still poor.
5. **Renderer crash fixed.** A chart panel in the stacked fallback raised `KeyError: 'rows'`. Fixed in `1efe7d9`,
   with a test.

## What changed

**`render_pptx` (`1efe7d9`).**
- `_stack` and `_column` weigh a chart panel as a mid-size table, because it has no rows.
- Test: `test_a_chart_panel_stacks_under_a_wide_table`. It failed with KeyError before the fix.
- Only the fallback was touched.

**`style_extract`, AC's named overfits (`dbf59be`).** Test: `test_round_trip_reads_the_fields_wave5_ac_overfit`.
- **Panel titles that are not bold** are accepted when the box spans the table.
- **Ratio rows** are found by a label that starts with "%", so an indent of 0 and `ratio_italic: false` are written.
- **Subtotal rows** are classified by "same rule as the header", so `subtotal_bold` is written even when no row
  shows it.
- **Currency:** only a leading `$` counts.
- **Row pitch** is read from the header row and **justify** from the row surplus. They are no longer confounded.
- **Other:** card tint; the table width cap and centring; a blank logo becomes null.

**`style_extract`, furniture and robustness (`80d7412`, the freeze).** Test: `test_master_furniture_gives_rules_logo_and_tag`.
- **Master and layout shapes** are read, honouring `showMasterSp`: lines, pictures (geometry only) and text.
  Placeholders inherit their fill.
- **Slide numbers** come from the `sldNum` placeholder.
- **Tags:** "Confidential / Draft / Restricted …" text that repeats on half the slides or more, at most 40 characters.
- **Picture logos:** a small picture at the same spot on half the slides gives `logo.text: "firm"`. The fictional
  firm's name is drawn there, never the picture.
- **Table styles** are read from an embedded `tableStyles.xml`: header and band fills and ink.
- **Colour modifiers:** `lumMod`/`lumOff` are applied.
- **Guards for decks that are not Firm Memory decks:**
  - a small kicker above a larger headline gives the headline as the title;
  - a body frame is not a subtitle;
  - a light title on a dark band takes the band's colour and the page margin;
  - the margin must be ≤ 0.12, the row pitch ≤ 2.5, and a light key ink on a dark key fill is dropped.

## Part 1: confirmatory test (as registered)

Decks: AC's 45 pages, split as in AC. Pages that the random profile cannot fit are dropped, as in AC.

| profile | exercised | exact | tol | miss | absent | recovery |
|---|---|---|---|---|---|---|
| random-1 | 82 | 73 | 6 | 1 | 2 | 0.963 |
| random-2 | 90 | 74 | 5 | 4 | 7 | **0.878** |
| random-3 | 93 | 72 | 10 | 3 | 8 | **0.882** |
| random-4 | 84 | 78 | 4 | 2 | 0 | 0.976 |
| random-5 | 82 | 75 | 5 | 1 | 1 | 0.976 |
| **pooled** | 431 | 372 | 30 | 11 | 18 | **0.933** |

No generated profile equals one of AC's three. Both targets are met: pooled ≥ 0.90, and each profile ≥ 0.85.

**Misses and absences (29 cells):**
- `notes.run_on` (4): true in the source, false recovered.
- `content_bottom` (3, absent), `content_top` (3, wrong by 0.02).
- `numbers.hang_parens` (2, absent).
- random-2:
  - the logo block was not found (5 cells);
  - `footer.text` came back "firm" instead of none, and `page_bar` came back "right";
  - `notes.max_h` is absent.
- random-3:
  - a thin 1.1 pt content rule was not found (5 cells);
  - `table.max_stretch` and `table.align: center` are absent;
  - `notes.bottom` is off by 0.044.
- random-4: `row_pitch` 1.02. This is below the renderer's floor, so 1.2 is written. It draws the same, but the
  judge counts it.

random-2 and random-3 carry most of the losses. Each fails in one structural place (the logo, a content rule) that
costs about 5 cells.

## Part 1b: other sets (not confirmatory)

| set | AC frozen | AF frozen |
|---|---|---|
| AC development (9 profiles, 646 fields) | 0.954 | 0.975 |
| AC spent confirmatory (3 profiles, 257 fields) | 0.864 | 0.969 |

On the development set the remaining misses are:
- `row_pitch` below the floor;
- `content_bottom`, `max_stretch`, `notes.run_on` and `reference_line.pt` when every row is emphasised;
- GS `bar_height` and `align`;
- `notes.bottom` on auto-GS.

**End to end (identical slide XML, held-out pages re-rendered with `renderable(recovered)`):**

| set | AC | AF |
|---|---|---|
| development | 12 / 97 | 25 / 97 (MS 11+11, GS 3; citi 4 → 0) |
| spent | n/a | 0 / 30, 1 recovered failure |
| confirmatory | n/a | 0 / 58 |

## Defects found after the freeze (not fixed, per protocol)

- **`content_top` fallback.** When a deck's table pages give no content top, AF reads it from the other pages. On
  citi this writes 0.20 where the source had 0.15. The field is idle in the ablation, so it does not cost
  recovery, but every re-rendered page moves 0.02 in. This is why citi's identical pages went from 4 to 0, and it
  is probably the source of the `content_top` misses above. Fix: keep the fallback only when no table pages exist.
- **A table fill (E0F0F8) on citi rows that are unfilled in the source.** I did not trace it; it is probably the
  new card or key tint reaching a table through `renderable`.

I did not diff the confirmatory pages one by one. The 0 / 58 may have further causes.

## Part 2: external native decks (my look, not the owner's; in-sample)

I tuned the role rules while looking at these 7 decks, so this part says nothing about other decks.

**What I looked at:**
- each deck's sketches of 3 slides (`native/<deck>-source-s<i>.png`), which now include master and layout
  furniture, pictures as grey boxes and the slide background;
- the Kestrel page (`native/<deck>-kestrel-1.png`);
- AC's Kestrel pages, for comparison.

**The scale:**
- close: a reader would take the page for the deck's house;
- fair: the main voice (title, colour, rules) is right but something visible is wrong;
- poor: it does not look like the deck.

| deck | AC | AF | reasons |
|---|---|---|---|
| OTS webinar | close | **close** | Purple title at left. The thick purple header rule and the thin footer rule are both read from the master, and a logo block sits at bottom left where the deck has its picture logo. The purple page number is right. |
| EC Horizon | fair (a body frame became a large grey subtitle) | **close** | The false subtitle is gone. Magenta bold title, grey table header, logo block at bottom right where the deck has its logo. |
| PIU data insights | close | **close** | Dark title, page number at left, Arial Nova drawn in a fallback serif. The deck's left cream panel and teal corner block are not representable. |
| World Bank | poor (margin 0.33 pushed panels right) | **fair** | The margin is guarded and the table reads well, but the title is still the deck's Office-default blue, and it sits lower than the deck's banner. |
| UKCES | poor (white title on white, empty subtotal row) | **fair** | The title takes the band colour (navy) at the margin. The navy key rows come from the deck's table style. The row pitch is guarded. The band itself is not drawn (no schema field), and the header ink comes out black on navy because the extractor reads `tableStyles.xml` header ink as dark. One empty subtotal row is still drawn. |
| Natural England | poor | **poor** | The title is now right: black, at the headline's height, with the kicker rule applied. The grey top rule is read from the layout, and the logo is at bottom left. But the panel title is unreadable pale pink (a theme accent), the header ink is olive, the cream background and green side panel are not representable, and Open Sans falls back to a serif. |
| Microsoft | n/a (pictures only) | **n/a** | All 21 slides are full-page pictures. Only the theme (font, palette) is read, and the page is drawn from defaults. |

**Unrecoverable by the schema:**
- title bands;
- slide backgrounds;
- side panels;
- kicker text colour;
- picture logos as pictures (by design: never copy a logo).

**Unrecoverable by the reader:**
- built-in table styles that the file does not embed;
- anything inside pictures.

## Not checked

- The owner has not looked at any of this. The ratings in Part 2 are mine.
- None of the 7 decks is a banking deck. No banking `.pptx` has been tested.
- I did not open the decks in PowerPoint, so the sketches are my only view of the source.
- The confirmatory profiles come from AC's generator, which redraws the four bundled profiles' structure; a house
  with a structure unlike all four is not covered.
- Fonts that are not installed (Arial Nova, Open Sans) were drawn in a fallback, which makes the pages look less
  like their decks than the profiles would on a machine that has them.
