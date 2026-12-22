# House-style profile (schema 1)

A house-style profile records a bank's typographic *taste*: type sizes, weights, colours, rules, layout geometry and density. It never records identity. No logo, wordmark, bank name or branded lock-up is drawn. The logo position is kept as a reserved block, which stays blank or carries the deck's fictional firm name. Pass a profile to `render_pptx.render(spec, out, size, style=...)` as a dict, a JSON path, or a bundled slug (`src/firm_memory/styles/<slug>.json`). `style=None` (the default) renders byte for byte as before (`tests/fixtures/render_golden.json`).

Units: vertical sizes and positions are fractions of page height (H), horizontal ones fractions of page width (W). Type sizes are the em size (cap height / 0.716 for Arial-class faces) as a fraction of H. Using H keeps a 4:3 and a 16:9 page consistent, because the renderer always draws 13.33 in wide. Colours are 6-digit hex. Rules are `[colour, pt]`, or `null` for no rule.

Every run the renderer writes carries its own typeface, size, bold, italic and colour. Nothing depends on paragraph or master defaults (see the shared checkout's `docs/research/protocols/Mask-slide-style.md`: defaults change measured type coverage).

| field | meaning |
|---|---|
| `slug`, `schema`, `measured_from` | name; schema version (1); the pages it was measured on (data labels only) |
| `font` | `{title, body, render_substitute, width_scale, generic}`. `title` and `body` are the bank's real families: every run and the theme's major (title) and minor (body) fonts name them, so Office with the real face shows it. `render_substitute` is the open face our LibreOffice render draws instead (one name, or `{family: face}`); the pptx records it in a custom document property that only `to_png` / `to_pdf` read (a LibreOffice replacement table). Fitting uses the drawn face's advance widths (`render_pptx._FACES`: Arial, Liberation Sans, Helvetica, Carlito, Work Sans, Cabin, Nunito Sans, Lato; anything else measures as Arial) times `width_scale` (default 1; set above 1 when the real face is wider than the substitute). Runs carry `pitchFamily` 34 (sans; 18 with `generic: "serif"`) so Office falls back to a face of the same kind. A face whose own line is taller than 1.2 em is set at exactly 1.2 em. A plain string is still accepted and drawn as named (the old behaviour). Sizes stay Arial ems. See `docs/research/2026-12-23-wave3-n-type.md` |
| `font_observed` | the bank's face as observed, classified (grotesque / humanist / geometric / serif), with how it was identified. When it differs from `font`, the family is an explicitly unmatched item |
| `margin` | side margin (W). Sets the content width |
| `palette` | overrides `THEME` keys: `primary`, `primary_mid`, `accent`, `accent_light`, `tint` (highlight fill), `text`, `grey_dark`, `grey`, `grey_light`, `grey_faint` |
| `families` | football-field method families `[[bar, marker], ...]`, cycled over non-reference groups. The group band takes the bar colour |
| `reference_family` | `[bar, marker]` for "reference" groups |
| `bar_height` | football-field bar height as a share of the row pitch (default 0.3 in cap) |
| `logo` | reserved block `{x, y, w, h, text: "firm" or null, color}`. `"firm"` writes the deck's fictional firm name if it fits; `null` leaves the block blank |
| `tag` | optional small mark `{text, x1, y, size, color, spacing}` (letter spacing in 1/100 pt), e.g. a generic "CONFIDENTIAL" |
| `rules` | header rules at fixed positions `[{y, x0, x1, color, pt}]` |
| `title` | `{size, bold, italic, color, case: "as-is" or "sentence" or "upper", top (cap-top, H), x, x1 (W), max_lines}` |
| `subtitle` | `{size, bold, italic, color, gap (H, below the title box), max_lines, rule}. Optional rule follows the last title line above an explicit subtitle. Omit a fixed header rule at that boundary.` |
| `content_top` | content never starts above this (H) |
| `body` | `{size, row_pitch, air, justify}`. `row_pitch` is the one-line table row height / type size. `air` is extra spare per row in em (0 = bank-tight). `justify` (em, optional) is how far rows and grid rows may stretch into spare height so the page fills to the notes; it also drops the fixed pad above the notes |
| `table` | `{subtotal_fill (optional tint behind subtotal rows), header_color, header_fill, header_rule, row_rule, last_rule, highlight_rule, key_color, key_fill}`. `key_color`: text colour of bold key rows (subtotal, highlight), e.g. Citi blue. `key_fill`: highlight-row fill; absent = `palette.tint`, `null` = none. Optional: `header_bold` (default true); `corner` `{italic, underline, color}` for the top-left header cell ("$ in millions", Goldman); `spanner` `{color, bold, rule_color, rule_pt, dash}` (Citi: dotted); `max_stretch` (a table is drawn at most this times its natural width) and `align` (`"left"` or `"center"` in its slot; `center` also centres grids, Goldman) |
| strip | a styled football-field strip takes `table.header_rule` and `table.row_rule` |
| `numbers` | `{space, hang_parens}`. `space`: figure spacing in table, grid and football-field values ("$ 5,722", "9.3 %", "6.8 x"; Goldman). `hang_parens`: in a column with parenthesised negatives, positives hang by the width of ")" so digits align |
| `badge` | spec v2 badges: `{x (W), title_x (W), size (H), row_size (H)}`. Slide badge left edge, where the title then starts, its diameter, and the football-field row badge diameter. Colour: the family a letter (A = first) or number (1 = first) names |
| `bars` | `{emphasis_color}` for emphasis lines on the spec v2 `bars` layout |
| `grid` | `{base_fill, base_bold}`. The sensitivity-grid base-case fill (`null`: none) and whether it is bold (default true) |
| `panel_title` | `{size, bold, color, align, rule, sub}`. `align`: `"center"` (Goldman, Citi). `rule`: `[colour, pt]` under the title across the panel (Goldman). `sub` `{size, bold, color}`: a trailing bracketed phrase with words in it ("($MM, unless otherwise noted)") becomes a regular second line (Morgan Stanley); "(1)" stays |
| `fit` | Optional, opt-in (wave 4 Q). `{body, notes}`: shares of the house body and notes size down to which type may shrink before a page "does not fit" (default: body − 2 pt, notes − 1.5 pt; never under 5 pt). `header_lines`: lines a table column header may wrap to (default 2). `frame: "notes"`: the body runs down to this page's own notes and ignores `content_bottom`. `house.teardown(profile)` sets them. |
| `notes` | `{size, color, italic, run_on, columns (1 or 2), bottom (H), x0, x1 (W), max_h (H)}` |
| `content_bottom` | content never ends below this (H), e.g. above a footer rule that the notes sit under |
| `footer` | `{rule: {y, color, pt} or null, band: {y, color} or null, text: "firm" or "none", y, size, color, page_x1, page_bar: "left" or "right" or false}` |
| `reference_line` | `{color, emphasis_color, pt, dash}` for football-field reference lines and their labels |

Bundled profiles: `morgan-stanley`, `goldman-sachs`, `jp-morgan`, `citi`. Each field's measurement (page, pixels) is in `docs/research/2026-12-22-house-styles.md`.

Limits: one typeface for the whole page. Title tracking is not a field: Morgan Stanley's spaced title, set in Arial unspaced, already spans the bank's measured width (0.744 W vs 0.743 W on slide 9), so tracking would overshoot. No left-column title (PJT). Badges, callouts and cross-reference marks are spec v2 fields (docs/design/slide-spec.md); the profile only places and sizes badges. A rule under the heading is never crossed: a wrapped title shrinks within its 4 pt floor, else the rule and the content move down. When notes below a footer rule would cross it, they move above it (Goldman img008). The style is process-global while `render` runs (module constants are swapped and restored), so it is not thread-safe.
