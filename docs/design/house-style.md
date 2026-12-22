# House-style profile (schema 1)

A house-style profile records a bank's typographic *taste*: type sizes, weights, colours, rules, layout geometry and density. It never records identity. No logo, wordmark, bank name or branded lock-up is drawn. The logo position is kept as a reserved block, which stays blank or carries the deck's fictional firm name. Pass a profile to `render_pptx.render(spec, out, size, style=...)` as a dict, a JSON path, or a bundled slug (`src/firm_memory/styles/<slug>.json`). `style=None` (the default) renders byte for byte as before (`tests/fixtures/render_golden.json`).

Units: vertical sizes and positions are fractions of page height (H), horizontal ones fractions of page width (W). Type sizes are the em size (cap height / 0.716 for Arial-class faces) as a fraction of H. Using H keeps a 4:3 and a 16:9 page consistent, because the renderer always draws 13.33 in wide. Colours are 6-digit hex. Rules are `[colour, pt]`, or `null` for no rule.

Every run the renderer writes carries its own typeface, size, bold, italic and colour. Nothing depends on paragraph or master defaults (see the shared checkout's `docs/research/protocols/Mask-slide-style.md`: defaults change measured type coverage).

| field | meaning |
|---|---|
| `slug`, `schema`, `measured_from` | name; schema version (1); the pages it was measured on (data labels only) |
| `font` | the face drawn. It must be installed and metric-known: Arial, Helvetica or Times New Roman. Text fitting uses Arial advance widths |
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
| `subtitle` | `{size, bold, italic, color, gap (H, below the title box), max_lines}` |
| `content_top` | content never starts above this (H) |
| `body` | `{size, row_pitch, air}`. `row_pitch` is the one-line table row height / type size. `air` is extra spare per row in em (0 = bank-tight) |
| `table` | `{header_color, header_fill, header_rule, row_rule, last_rule, highlight_rule}` |
| `grid` | `{base_fill}`. The sensitivity-grid base-case fill; `null` means none |
| `panel_title` | `{size, bold, color}` |
| `notes` | `{size, color, italic, run_on, columns (1 or 2), bottom (H), x0, x1 (W), max_h (H)}` |
| `content_bottom` | content never ends below this (H), e.g. above a footer rule that the notes sit under |
| `footer` | `{rule: {y, color, pt} or null, band: {y, color} or null, text: "firm" or "none", y, size, color, page_x1, page_bar: "left" or "right" or false}` |
| `reference_line` | `{color, emphasis_color, pt, dash}` for football-field reference lines and their labels |

Bundled profiles: `morgan-stanley`, `goldman-sachs`, `jp-morgan`, `citi`. Each field's measurement (page, pixels) is in `docs/research/2026-12-22-house-styles.md`.

Limits: one typeface for the whole page. Tracking on the title is not supported (it would break fitting), and neither are a left-column title (PJT), badges or callouts. The style is process-global while `render` runs (module constants are swapped and restored), so it is not thread-safe.
