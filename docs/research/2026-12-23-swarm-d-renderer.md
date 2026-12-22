# Swarm D: closing the renderer's design gaps against bank pages

23 December 2026. No model calls. Reproduce with `env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/swarm_d.py OUTDIR --corpus <checkout>/corpus`. Outputs (PNG, PPTX, `metrics.json`) are in `<workspace>/firm-memory-swarm-d/`. Renders from the code before this work are in `before-old-code/` there.

## Summary

A perfect spec in a house style now draws most of what the page-anatomy study found missing: italic ratio rows, coloured key rows, Goldman's figure spacing, hanging parentheses, section badges, a callout, cross-reference circles, sub-bullets with a divider, Goldman's three-column football field and Goldman's precedent column chart. Vertical justification fills dense pages down to the notes. Every change is opt-in, through a spec v2 field or a profile field. Default output stays byte-identical: the golden test is green and 752 tests pass after merging swarms B and C.

Side by side with the real pages, GS6 (DCF) and GS8 (precedent bars) now differ from the bank's pages mainly in logo and typeface. GS5 (three-column summary) and MS18 (comps with rationale) match in structure and density.

## What was built (`src/firm_memory/render_pptx.py`; tests in `tests/test_render_bank_forms.py`)

| item | spec v2 field | profile field | bank page |
|---|---|---|---|
| ratio rows: italic, label indented | row `style: "ratio"`, or a label starting "%" when the row has no style | — | GS img006, Citi p14 |
| key rows: bold coloured text, own fill | — | `table.key_color`, `table.key_fill` (null = none) | Citi p14: blue, no fill |
| figure spacing `$ 5,722`, `9.3 %`, `6.8 x` | — | `numbers.space` | GS img005, 006, 008 |
| hanging parentheses: positives indented by the width of ")" | — | `numbers.hang_parens` | GS img006, Citi p14 |
| slide badge by the title | slide `badge` | `badge.{x, title_x, size}` | GS A and C, MS 1 and 2 |
| football-field row badges | row `badge` | `badge.row_size` | MS9 A–C and 1–4 |
| callout box with pointer | row `callout` | — | MS9 margin sensitivity |
| cross-reference circles plus note | panel `marks`, `mark_note` | — | MS18, MS19 |
| sub-bullets, divider rule | bullets row `level: 2`, panel `divider` | — | MS18, MS19 |
| Methodology / bar / Comments football field | slide `columns`, row `comments` | — | GS img005 |
| precedent column chart with median lines | layout `bars` | `bars.emphasis_color` | GS img008 |
| vertical justification | — | `body.justify` (cap per row, in em) | all dense pages |
| grid base case left plain | — | `grid.base_bold` | GS img006 |
| notes move above a footer rule they would cross; notes that would cover the page number raise "notes do not fit" | — | automatic in styles | GS img008; swarm C bug |
| spanner labels shrink to one line instead of wrapping into their rule | — | v2 spanners | swarm B finding |

The letter or number on a badge picks the family colour: A or 1 is the first family. With Goldman's measured families, A is navy, B light blue, C red and D orange, as on img005. In the three-column football field the row badge also colours the bar, because Goldman colours each method differently.

`spec.check` accepts `bars` only in v2 and does not count badge text as a number. The new fields are documented in `docs/design/slide-spec.md` and `docs/design/house-style.md`.

**Title tracking (item 6) was not built.** Set in Arial without tracking, Morgan Stanley's title already spans the bank's measured width on slide 9: 0.743 W against 0.744 W. The bank's face is narrower and tracked, so adding tracking to Arial would make the title too wide.

## Results

`dark` is the share of the page covered by text, rules and solid bars. `gap` is the tallest empty band, as a share of page height. Each cell reads real / before / after.

| page | dark | gap | what changed, by eye |
|---|---|---|---|
| GS6 DCF | 0.094 / 0.069 / 0.075 | 0.041 / 0.049 / **0.041** | ratio rows, figure spacing, hanging parentheses, badge A, plain base case, page filled |
| MS9 football field | 0.090 / 0.062 / 0.066 | 0.034 / 0.040 / 0.040 | A–C and 1–4 badges, callout |
| MS19 precedents | 0.044 / 0.028 / 0.030 | 0.032 / 0.040 / **0.032** | badge 2, en-dash sub-bullets, red circles with "High / Low shown on p. 9" |
| CITI14 DCF | 0.036 / 0.058 / 0.059 | 0.007 / 0.051 / **0.033** | blue key rows without fill, italic ratio rows, taller grids |
| GS5 three-column (new) | 0.066 / 0.113* / 0.062 | 0.028 / 0.018* / 0.024 | pills, A–D badges in A–D colours, "For Reference" band, offer line labelled underneath |
| GS8 bars (new) | 0.169 / 0.018* / 0.190 | 0.023 / 0.459* / 0.018 | the chart itself: columns by group, values, legend, three median lines, deal rows |
| MS18 rationale (new) | 0.044 / 0.023* / 0.025 | 0.032 / 0.154* / 0.032 | rationale column with divider, rows stretched to the page as the bank does, circles |

\* For the new forms, "before" is the closest page the old renderer could draw: a standard football field, a deal table, and a table that does not fill the page.

The heading measures are unchanged: title height ratio 0.91–1.06 and top position within 0.008 H. Badges do not disturb them. The `justify` caps are 3 em for Morgan Stanley (slide 18 stretches its rows about 3x), 0.15 em for Goldman (its build-table row height already matches) and 0.5 em for Citi.

## Codex

**Plan.** Codex critiqued the plan before any code was written. It recommended four things, all adopted:

- gate new fields on v2 where each slide is drawn;
- let an explicit row style beat auto-detection;
- keep justification out of the minimum-height search;
- give the three-column football field and the bars chart their own functions.

**Diff review.** Codex found five bugs, all now fixed with tests:

- all-zero bars divided by zero;
- an unbreakable legend name could overflow silently;
- unfitted header-pill text could overflow silently;
- out-of-range or negative marks crashed or circled the wrong cell;
- the three-column field dropped the known end of an n.a. range.

Its finding that `side` and `below` had been removed was an artefact of diffing against the base from before the merge. The merge keeps both swarm B's and swarm D's features.

## Remaining gaps, ranked

1. **Typeface.** Arial stands in for every bank's face: a Frutiger-like face at Morgan Stanley, an Arial-like one at Goldman and a geometric one at Citi. This is the largest visible difference left on every page.
2. **Goldman's two-line title header.** When the title wraps (GS5, GS8), the subtitle sits on the header rule. The bank keeps the rule fixed and tightens the title's line spacing.
3. **Spanning layouts.** Citi's bridge should sit right of a 2x2 block of grids. Swarm B's `side` column may now express this; it is untested here.
4. **Table header grammar.** Goldman sets "$ in millions" in italic and underlined, with rules round its spanners. Morgan Stanley uses filled spanner pills (blue and teal) and pastel row fills by section.
5. **Panel titles.** Goldman centres grid titles over a rule. Morgan Stanley pairs a bold title with a regular second line.
6. **Ink density.** Dark ink is 0.7–0.8x the bank's on GS6 and MS9, because our bars are thinner and LibreOffice draws text lighter.
7. **Narrow tables in house styles still stretch to fill their slot** (swarm B's finding). Not fixed here. The smallest fix would be a `table.fill: false` profile field.
8. **Logos in deal rows** (GS8) are drawn as names, by design.

Not verified: rendering in PowerPoint, since every render here came from LibreOffice. The oracle values were transcribed by eye.
