# Swarm A: learning a house style automatically from a firm's pages

22–23 December 2026. No model calls. Module: `src/firm_memory/style_extract.py` (stdlib, `sips` decode). Tests: `tests/test_style_extract.py`. Reproduce:

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
      uv run python scripts/style_extract_eval.py all --corpus <checkout>/corpus

Outputs (JSON, PNG, PPTX) go to `<workspace>/firm-memory-style-extract/`: `insample.json`, `heldout.json`, `render.json`, `survey.json`, `auto-*.json`.

## Summary

- `extract(pages)` returns a schema-1 profile plus `confidence` per field (the share of pages that agree with the median). `renderable(profile)` merges it onto a plain base so `render(style=...)` accepts it, and lists borrowed fields under `from_base`. `extract_pptx(path)` reads theme colours and fonts, the title placeholder and the master title style.
- **The title is reliable.** On the hand profiles' own pages, auto agrees with hand within 0.0006 H on title top, 0–10% on size and ≤0.046 on colour, with bold right 4/4. On held-out pages of the same filing, across 8 banks, it predicts title top within 0.005 H on 13 of 16 pages, size within 1.0 ± 0.1 on 12 and colour within 0.07 on 13. The three misses are PJT's left-column title (2 pages) and a Citi page where the truth detector itself fails.
- **Usable with a human check:** header and footer rules, footer band, margin, body size and row pitch, notes bottom, subtitle size and colour, and palette primary, accent and tint.
- **Needs a human:** subtitle gap, notes x0/x1/columns/size, content_top on some pages, the tint when the key-row fill appears on one page only, and accent roles. Also left-column titles (PJT) and short titles left of 16% of the width (Citi p15).
- MS subtitle dispute: the automatic glyph-interior median is **1C99CC on all five Cherry Tree books** and **1D97C9 on the five Soho books**. Spread within a deck is ≤0.043. The two colours are 0.023 and 0.016 from the hand 1E90C8, and 0.071 and 0.077 from Codex's 009FD9. It is not deck-to-deck variation. See the section below.

## 1. In-sample: auto vs hand, field by field (same 3 pages)

Errors are auto − hand, in fractions of H or W. Colour distance is RGB Euclidean / 441.67.

| field | MS | GS | JPM | Citi |
|---|---|---|---|---|
| title.top | 0.0000 | −0.0006 | −0.0002 | −0.0004 |
| title.size (rel) | 0% | **+10%** | 0% | +1% |
| title.x | −0.001 | −0.001 | +0.003 | 0.000 |
| title.color dist | 0.008 | 0.016 | 0.005 | 0.046 |
| title.bold | ok | ok | ok | ok |
| subtitle.size | 0% | 0% | 0% | not found (hand has one) |
| subtitle.color dist | 0.017 | 0.009 | 0.024 | – |
| subtitle.gap | +0.003 | **+0.035** | +0.001 | – |
| margin | −0.003 | +0.001 | +0.003 | +0.001 |
| content_top | **+0.045** | +0.008 | +0.015 | 0.000 |
| body.size (rel) | −7% | **+25%** | 0% | −2% |
| body.row_pitch (rel) | +2% | **−15%** | +2% | +1% |
| notes.bottom | −0.002 | −0.014 | +0.002 | +0.003 |
| notes.size (rel) | +1% | **+38%** | +7% | **+33%** |
| notes.columns | **1 vs 2** | **2 vs 1** | ok | **1 vs 2** |
| header rule | y .109 ADADAD vs .109 A8A8A8 | y .197 4C4C4C 1.7 pt vs .197 484848 1 pt | y .060 785A42 2.9 pt vs .062 8C6A44 2.9 pt | none, as hand |
| footer | rule .9265 vs .926 | rule .933 vs .932 | band .941 F6F7F9 = hand | none, as hand |
| palette.primary dist | 0.007 | 0.007 | 0.013 | **0.42** |
| palette.tint dist | 0.033 | **0.20** | 0.036 | 0.012 |
| hand colours within 0.08 of an auto colour | 4/5 | 5/8 | 7/8 | 7/8 |

Notes:
- GS title +10%: the bold descenders pass the baseline test (rows with ≥25% of peak ink), so the cap reads 1–2 px tall.
- GS subtitle gap: two-line titles ("…Financial / Analyses") are not always counted as two lines.
- GS tint: the yellow key row FFFF99 appears on 1 of 3 pages, so the median is wrong and confidence is 0.33–0.67.
- Citi primary: the hand primary 081030 has saturation 40, at the edge of the chromatic cut. Auto picks the bar blue 285AD9. Hand accent 2058E0 is 0.07 from it.

## 2. Held-out: fit on 3 pages, predict the title on 2 other pages of the same filing

Same filing, as swarm E advises: style is stable within a book (AUC 0.91), not across a bank's deals (0.69). Truth is `measure_page` on the held-out page, checked by eye on contact sheets. The hand profile's own prediction is given where one exists.

| bank | page | top err | size ratio | colour dist | x err | hand: top / size / colour |
|---|---|---|---|---|---|---|
| MS | Soho s10 | 0.000 | 0.999 | 0.006 | −0.001 | 0.000 / 1.002 / 0.003 |
| MS | Soho s12 | 0.000 | 0.999 | 0.006 | +0.001 | 0.000 / 1.002 / 0.003 |
| GS | img004 | −0.001 | 1.091 | 0.007 | 0.000 | −0.001 / 0.995 / 0.013 |
| GS | img007 | 0.000 | 1.000 | 0.005 | −0.028 | +0.001 / 0.912 / 0.021 |
| JPM | img008 | 0.000 | 1.001 | 0.000 | 0.000 | 0.000 / 0.999 / 0.005 |
| JPM | img010 | 0.000 | 1.001 | 0.000 | 0.000 | 0.000 / 0.999 / 0.005 |
| Citi | p15 | (−0.059) | 0.956 | 0.125 | +0.003 | same miss: *truth is wrong*, the short title sits left of the 16% search window and a table header was taken |
| Citi | p16 | 0.000 | 1.001 | 0.003 | −0.002 | 0.000 / 0.990 / 0.049 |
| Centerview | img010 | 0.000 | 0.960 | 0.003 | −0.002 | – |
| Centerview | img011 | 0.000 | 1.000 | 0.003 | 0.000 | – |
| Perella | img16 | 0.000 | 1.001 | 0.004 | 0.000 | – |
| Perella | img18 | 0.000 | 1.001 | 0.003 | 0.000 | – |
| Evercore | img35 | 0.000 | **1.271** | 0.064 | 0.000 | – |
| Evercore | img31 | +0.005 | 0.999 | 0.061 | 0.000 | – |
| PJT | p24 | no title found | | | | – |
| PJT | p27 | **−0.108** | **2.33** | 0.164 | | – |

- The GS x error on img007 (−0.028) is real. On that page a badge sits before the title, so the title starts later.
- Evercore: a small navy "Financial Analysis" kicker sits above a larger subtitle-like line. The fit pages disagree (title.size confidence 0.33), and the confidence flags it.
- PJT puts its title in a left column with the body to the right. The detector looks for a wide title at the top and fails. Confidence on PJT's title fields is 0.33, so it says so. It needs a human, or a column-title detector.

**Cross-deal (secondary):** MS profile from the Soho filing, applied to Cherry Tree img004 and img015: top +0.0013, size 0.949, colour 0.004 (hand: the same). The Cherry Tree title is about 5% larger. GS profile from Select Medical, applied to a 2025 GS book (img007): size 0.775, x +0.086 (hand: 0.706). That book uses a different template, which matches swarm E.

## 3. Rendering the four renderer-ceiling oracles: auto profile vs hand profile

`heading_match` against the real page (h-ratio = ours / real title height):

| page | profile | h-ratio | top diff | colour dist | dark | gap |
|---|---|---|---|---|---|---|
| MS9 | hand | 1.00 | +0.003 | 0.000 | 0.063 | 0.04 |
| | auto | 1.00 | +0.003 | 0.000 | 0.033 | 0.06 |
| GS6 | hand | 0.91 | +0.003 | 0.015 | 0.069 | 0.05 |
| | auto | 1.00 | +0.003 | 0.007 | 0.053 | 0.04 |
| MS19 | hand | 1.00 | +0.003 | 0.000 | 0.030 | 0.04 |
| | auto | 1.00 | +0.003 | 0.000 | 0.024 | 0.06 |
| CITI14 | hand | 0.94 | +0.007 | 0.000 | 0.057 | 0.05 |
| | auto | 1.00 | +0.004 | 0.064 | 0.046 | 0.03 |

PNGs: `{MS9,GS6,MS19,CITI14}-{hand,auto}-1.png` in the output folder. Side by side by eye:

- The heading block is indistinguishable: size, weight, colour, position and subtitle. It is as good as hand, or better on GS6, where hand was 9% short.
- Auto pages are lighter (dark 0.5–0.8x of hand). Measuring does not yield the table micro-style (header colour and rules, row rules, panel-title colour), so it comes from the neutral base. On Citi, panel titles come out in the light accent 86B9F3 where hand has navy.
- There is no logo block or fictional firm name: logo position is not measured (by design). GS auto keeps the left indent where the logo tile was, which looks odd without it.
- On MS9 the football-field family order is teal first, then navy. This is the auto cluster order, close to the page's colour use but not to the reference/method roles.

## 4. MS subtitle colour across books (controller question)

Median of solid glyph interiors (ink pixels with ink on all four sides), per subtitle line, then per deck. Only cyan-blue subtitles are kept (b − r ≥ 80).

| book | n pages | median | max spread | dist to 1E90C8 | dist to 009FD9 |
|---|---|---|---|---|---|
| Cherry Tree cv | 12 | 1C99CC | 0.038 | 0.023 | 0.071 |
| Cherry Tree cvi | 12 | 1C99CC | 0.041 | 0.023 | 0.071 |
| Cherry Tree cvii | 12 | 1C99CC | 0.041 | 0.023 | 0.071 |
| Cherry Tree cviii | 12 | 1C99CC | 0.007 | 0.023 | 0.071 |
| Cherry Tree cix | 12 | 1C99CC | 0.007 | 0.023 | 0.071 |
| Soho cii | 20 | 1D97C9 | 0.020 | 0.016 | 0.077 |
| Soho ciii–cvi | 20–21 each | 1D97C9 | 0.015–0.043 | 0.016 | 0.077 |

The two books differ by 0.008. That is not deck-to-deck variation, and the readings agree within a page, a deck and across books. The 009FD9 estimate is 0.07 away. The most-saturated fifth of subtitle pixels on Soho s18 reads 169AD3, still with R ≈ 22. If the source colour is 009FD9, JPEG chroma subsampling would have to add about 25 of red to every stroke. That is plausible for 3-px strokes, but it cannot be shown from JPEGs. Recommendation: keep about 1D97C9 as the *rendered-page* match. Treat 009FD9 as a hypothesis about the source file that only a native .pptx can settle.

## 5. Native .pptx

`extract_pptx` was run on all 241 .pptx under `corpus/research`, with 241 parsed and none failing. Theme palette and fonts were read on 241. A title placeholder was found on 163, with size and colour (from the run, or the master `titleStyle`) on all 163, and cap-top on the 73 that anchor at the top. The test reads back a styled render exactly: Arial, 2B2D33, regular, size within 0.002, x within 0.003. Faces that are not metric-known (Inter, Aptos) are recorded in `font_observed` and drawn in Arial. **Not tested on a real bank template:** none is in the corpus. Theme colours are declared, not necessarily used, so their confidence is 0.6.

## Reliable automatically vs needs a human

| automatic (confidence ≥0.67 and validated) | check by a human | human |
|---|---|---|
| title top, size, colour, x, bold | header-rule colour and weight (double rules merged) | logo or fictional-firm block position |
| subtitle presence, size, colour, bold | margin (a badge or edge frame can pull it) | table micro-style: header colour, row rules, panel-title colour |
| header and footer rule position | body size and row pitch (bold tables read 25% big) | subtitle gap, notes columns and x-extent, notes size |
| footer band position and colour | palette primary and accent *roles*; tint when on one page only | left-column titles (PJT), short titles left of 16% W |
| notes bottom | content_top | family order (reference vs method) |

## Not verified

- Ground truth for held-out pages is the same detector on those pages, checked by eye on contact sheets only. Citi p15 shows the detector can be wrong on both sides.
- Rendered only through LibreOffice. No PowerPoint check, no human judgement of "looks like the house".
- `extract_pptx` has not been tried on a real firm's template.
- Constants (0.17 bold stroke ratio, cap/0.716, the 0.93 text-height factor) were set on the hand pages, the in-sample set.
