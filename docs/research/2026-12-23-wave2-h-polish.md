# Wave 2 H: polishing the native renderer's visible defects

23 December 2026. No model calls. Reproduce with
`env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/swarm_d.py OUTDIR --corpus <checkout>/corpus`.
Outputs: `<workspace>/firm-memory-wave2-h/` (`*-after-1.png`, `metrics.json`;
wave 2 G's CV-FF variants re-rendered in `wave2-g/`). The swarm D renders in `firm-memory-swarm-d/` are the "before".
Every change is opt-in: a spec v2 field, a profile field, or a styled or v2 path. The golden test stays byte-identical.

## What changed

| # | defect | fix | test |
|---|---|---|---|
| 1 | GS8: median lines strike "6.4 x" and "7.7 x" | bars: a value a line would cross goes under the line if the column leaves room, else over it; each line label slides left along its line, then below it, then a tier up, until it clears values, columns, other lines and labels | `test_collide.py` |
| 1 | MS9: reference and grid lines strike marker labels ("1M VWAP: $4.92") and alt labels ("2025E consensus …") | in v2 or styled football fields, value, marker and alt labels get a white ground and are drawn after the lines (a knockout, as banks do) | same |
| 1 | no way to test for it | `src/firm_memory/collide.py`: `collisions(slide_xml)` lists text struck by a line, text on text and dark text on a foreign dark fill. Ink is the cap-to-baseline band of each line at Arial widths; a filled text box drawn after a line knocks it out | 3 unit tests + all 7 oracles render clean |
| 2 | Goldman two-line title puts the subtitle on the header rule | a rule under the heading is a floor: the title shrinks in 0.5 pt steps within its 4 pt floor; if that is not enough the rule and content move down | 2 tests |
| 3 | narrow tables stretch to their slot | `table.max_stretch`, `table.align` (`center` also centres grids). Set for Goldman only (1.5, centre: img006 grids sit centred under centred titles); MS, Citi and JPM tables fill their slots on the measured pages | 1 test |
| 4 | Citi bridge beside the 2x2 grids | swarm B's `side` does **not** solve it: it spans every row, squeezing the build to 70% width, and the page then does not fit. Added `side.from` (rows before it run full width) and `side.divider` (Citi's dashed rule). Styled grids may now tighten to the house row pitch when a slot is short, which is what made the page fit | 1 test; CITI14 oracle now uses it |
| 5 | spanner, header and panel-title grammar | profile fields, measured (below) | 2 tests |
| 6 | ink density | strip rules follow the house table rules (MS dark hairlines); causes analysed below | 1 test |

From the controller (wave 2 G and I):

- A table under a football field was set at body size, about 1.6x the chart's type. Panels below or beside a football field now use its 8 pt type.
- Spec v2 panel rows share one body size: the smallest any panel needs. A dense table no longer sits beside a 9 pt neighbour at 7.5 pt (`test_panels_on_one_page_share_one_body_size`). Limitation: `render_charts` panels do not report the size they settle on. They are capped at the shared size, but they are not matched to it if they shrink further.
- Range labels overprinted by reference lines (CV-FF v2) are fixed by item 1. The re-rendered CV variants report no collisions.
- A footnote that starts "Source:" now joins the source line, in the default and styled notes.

## Measurements for item 5 (pixels on the real pages, native width)

| bank | spanner | header row | corner cell | panel title |
|---|---|---|---|---|
| Goldman img006 | navy label, rule under, 193042 (y 205) | as before | "$in millions": navy 1C2E44, italic, underlined | centred, navy, rule 384359 under it (y 627) |
| MS slides 18, 19 | blue label 3A8DB8, rule 49879C under | **blue, regular** (dark core 458C9C to 4F91A7; the profile said black bold) | — | bold blue title, then the bracketed units as a regular black second line |
| Citi p11, p14 | blue 2D50A8 bold, **dotted** rule (7F90BC) | — | "($ in millions)" italic blue | centred |
| JPM c3 img006 | black bold, dark rule 35363B | — | — | — |

The swarm D doc said Goldman has "rules round its spanners". The pixels show a single rule under the label: the line above it is the page's header rule. Morgan Stanley fills its spanners on slide 18 (01A0E1 and 3AC3A2, white text) but underlines them on slide 19. The profile keeps the underline, because one profile cannot hold both. A per-spanner `fill` would be a spec field, and it was not added.

## Results (real / swarm D / now)

| page | dark | gap | style % vs same filing (D → now) |
|---|---|---|---|
| MS9 | 0.090 / 0.066 / 0.065 | 0.034 / 0.040 / 0.040 | 71.6 → **88.2** |
| GS6 | 0.094 / 0.075 / 0.070 | 0.041 / 0.041 / 0.041 | 110.5 → 110.1 |
| MS19 | 0.044 / 0.030 / 0.024 | 0.032 / 0.032 / 0.032 | 91.6 → 90.7 |
| CITI14 | 0.036 / 0.059 / **0.040** | 0.007 / 0.033 / 0.033 | 65.3 → 61.6 |
| GS5 | 0.066 / 0.062 / 0.061 | 0.028 / 0.024 / 0.024 | 86.5 → 84.7 |
| GS8 | 0.169 / 0.190 / 0.188 | 0.023 / 0.018 / 0.018 | 85.0 → **90.7** |
| MS18 | 0.044 / 0.025 / 0.023 | 0.032 / 0.032 / 0.032 | 62.6 → 58.4 |

Style % is from `scripts/fidelity_validate.py folder`, scored against every page of the same filing. Heading measures are unchanged except on GS5 and GS8: their height ratio falls (0.91 → 0.83 and 1.00 → 0.90) because the two-line title now shrinks to clear the rule. The top position is unchanged. By eye, every page has lost its overlaps:

- GS8: no line crosses a value.
- MS9: the knockouts break the dashed lines where labels sit.
- GS5 and GS8: the subtitle clears the rule.
- CITI14: the bank's arrangement (build full width, 2x2 grids, bridge right, dashed divider).
- MS19: the bank's title and units lines and its blue regular headers.

The MS pages lose a little dark ink because their headers are now regular, as on the bank's pages.

## Item 6: where the missing ink is (GS6, MS9; dark = pixels with min channel < 128)

- **Text itself is not lighter.** In GS6 the body type has the same cap height as the bank's (8 px), and the dark pixels per table row are within 5%. The deficit is in other places.
- **GS6 logo block:** 3,559 dark px of 20,681 missing (17%). The bank's mark is a solid square, and we never draw it (by design).
- **GS6 grids:** 10,028 px (48%). The bank's grid rows are 28 px with a 30 px header pill; ours are 20.5 px and 21 px. Panel rows share the spare height in proportion to their least height, so the build table takes it: its pitch is 19 px against the bank's 16 px. Not fixed: the fix is a change to the allocation that affects every bank. The candidate is to give the spare to grids first, or to cap a table's stretch at its house pitch.
- **MS9 strip:** 5,600 px (30%). The bank rules every strip row with a 1 px black line. Now the profile's `row_rule` is drawn, but at 0.5 pt LibreOffice anti-aliases it to grey above the dark threshold, so dark barely moves (0.066 → 0.065). Thin rules rendered light by LibreOffice are a general cause: every 0.5–0.75 pt rule reads lighter than the bank's 1 px black rule.
- **MS9 bars:** the bank's bars are 36 px in a 57 px pitch (0.65). Ours are 32 px (0.59), because the bar is capped to leave a text line above and below for marker and alt labels. The bank sets those labels beside the bar or in free space. Not fixed (layout work).
- **MS9 label column:** 7,300 px. The bank's labels carry bullet lists and underlined titles; ours carry one basis line.

## Not done, and risks

- Goldman tightens a two-line title's leading instead of shrinking it. We shrink within the floor. A `title.leading` field would match better, but LibreOffice and PowerPoint disagree on proportional line spacing, so it was left out.
- `collide.py` does not check table cells (graphicFrame) or rotated text.
- Citi grids still use filled navy header pills. The bank sets "Perpetuity Growth Rate" as navy text over a rule.
- All renders are LibreOffice; PowerPoint was not checked.
