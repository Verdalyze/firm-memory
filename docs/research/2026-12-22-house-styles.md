# House styles: measured profiles for four banks, and what they change

22 December 2026. No model calls. Reproduce with `env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/house_style.py --corpus <checkout>/corpus`. Outputs (PNG, PPTX, PDF, `metrics.json`) go to `<workspace>/firm-memory-house-style/`. Schema: `docs/design/house-style.md`. Profiles: `src/firm_memory/styles/*.json`.

## Summary

- Four profiles were measured, each from three real pages: Morgan Stanley (Soho House slides 9, 18, 19), Goldman Sachs (Select Medical img005, 006, 008), J.P. Morgan (IHS img005, 006, 007) and Citi (Ulysses p11, p14, p18). They capture type, colour, rules, geometry and density, never a mark. The logo position is a reserved block holding the fictional firm name, or left blank.
- `render(..., style=)` is opt-in. With `None` the output is byte-identical (golden test green; 700 tests pass).
- On the four oracle pages, the styled title matches the real title's height to within 0–9% and its position to within 0.3% of page height. It matches colour to within 0.015 (RGB distance / 441). Before, with the navy theme, height was off by 6–30%, position by up to 5.2% of page height and colour by up to 0.27. **This is in-sample:** the profiles were measured partly on these same pages.
- Ink density (`dark`) rises on three of four pages. It is now 0.6–0.7x the bank's, up from 0.3–0.4x, because the table text and rules are darker and the bars thicker and more saturated. Citi overshoots (1.6x). The empty band (`gap`) worsens slightly (0.02→0.04 on MS). Tight bank row pitch leaves room at the bottom that the oracle content does not fill.
- Cross-style check: the Morgan Stanley football field in the J.P. Morgan profile reads as a different house at a glance. It has a short brown top rule, a large regular-weight sentence-case title, an italic brown subtitle, teal bars and a grey footer band holding run-on notes. Against a J.P. Morgan page (IHS img005) its title has height ratio 1.09, top offset +0.003 and colour distance 0.049. So the profile, not the spec, drives the look.

## Method

Pixel probes on the filing JPEGs (`sips` to BMP, stdlib). For each field:

- run lengths of ink rows and columns in a chosen window;
- the dominant colour of the darkest pixels in a region, which reads a stroke's core colour rather than its anti-aliased edge.

Cap height is measured on a capital without descender (S, D, P, U, V). Em = cap / 0.716 (Arial class). All figures are in page pixels. H and W are the page height and width.

## Measurements behind each profile field

### Morgan Stanley (1056 x 816; slides 9, 18, 19)

| field | value | evidence |
|---|---|---|
| margin | 0.056 | header rule and footer rule run x 59–997 on all three slides |
| logo | x .056 y .067 w .115 h .022 | wordmark ink x 59–180, y 55–72 on all three; the block holds the fictional firm name |
| rules[0] | y .109, A8A8A8, 0.75 pt | 1 px rule at y 89, colour A8A8A8, all three slides; it sits *above* the title |
| title | em .036, bold, 000000, as-is, top .125 | cap "S"/"P" y 102–122 (21 px) on s9 and s19; core colour 000000 |
| subtitle | em .024, bold, 1E90C8, gap .006 | cap y 143–156 (14 px) on s19, 138–150 on s9; core 1890C0–2090C8 |
| content_top | .21 | content starts y 168 (s9), 185 (s18, s19) |
| body | em .0129, row pitch 1.5 | s19 deal table: digit cap 8 px, pitch 17 px (1.6x); s9 strip pitch 16 px (1.35x) |
| table | header rule 000000; row rule 404040 0.5 pt | s19 rule under header at y 249, colour 000000; row hairlines colour 404040 |
| panel_title | em .017, bold, 3A8DB8 | s19 "Premiums Paid…" cap 10 px, core 3090B8–4088A8 |
| palette / families | navy 0058A0, teal 3CC0A0, tint C3E8F8 | s9: reference bars and band 0058A0; method bars and band 38C0A0; strip highlight C0E8F8 |
| reference_line | 6A6A9A, offer A02020 | s9 dashed unaffected lines (purple-grey); dotted offer line core 582828–B88880 |
| notes | em .0098, 2 columns, bottom .925 | s19 note cap 5–6 px; s9 notes in two columns ending y 753 |
| footer | rule y .926 A8A8A8; text y .936, em .0135 | rule at y 756 (x 57–998); "PROJECT …" cap 766–773 (8 px) |
| bar_height | .65 | s9 bars about 37 px in a 57 px row pitch |

### Goldman Sachs (1100 x 849; img005, 006, 008)

| field | value | evidence |
|---|---|---|
| margin | .045 | header rule x 50–1049 |
| logo | x .045 y .072 w .062 h .082 | blue square block x 50–118, y 61–131 on all three (not drawn; fictional name instead) |
| rules[0] | y .197, 484848, 1 pt | 2 px rule at y 167–168, colours 484848 over B0B0B0, all three |
| title | em .036, bold, 0A3055, top .083, x .134 | cap "D" y 71–92 (img006), "S" 70–93 (img005); x 147 (img005; 178 after the badge on 006/008); core 003058 |
| subtitle | em .028, bold, same navy | "(" y 107–128 on img006; core 083050 |
| content_top | .215 | content at y 182 (006), 193 (005) |
| body | em .0132, pitch 1.43 | img006 build table: digit cap 8 px, 21 rows in 319 px (16 px pitch) |
| table | no row rules; key rows FFFF99 with black rules | img006 key rows F8F898, rules 202000 |
| palette / families | 1C386A, 7399C6, A80000, F08820 | img005 A–D badges and bars |
| notes | italic, em .011, below the footer rule | img006 "Source" cap y 797–806, under the rule at 791 |
| footer | rule y .932 484848; page number x1 .954 with a bar | rule y 791–792; "5" at x 1043–1049, bar at 1054 |
| grid base_fill | none | img006 grids: centre case not filled |

### J.P. Morgan (1333 x 749; img005, 006, 007)

| field | value | evidence |
|---|---|---|
| margin | .047 | brown rule and table start x 63; tables end about x 1270 |
| rules[0] | y .062, x .047–.189, 8C6A44, 2.9 pt | rule at y 45–48 (4 px), x 63–252, colour 906840/986840, all three |
| tag | "CONFIDENTIAL", spacing 300, em .013 | spaced caps cap 41–47 (7 px), right edge x 1267. A generic word, not a mark |
| title | em .0447, regular, 2B2D33, sentence case, top .091 | cap "P" y 68–91 (24 px) on all three; core 282830; sentence case on all |
| subtitle | em .0224, italic, 806650, gap .003, 2 lines | "V" cap y 108–119 (12 px) on img007; core 807060 |
| content_top | .18 | content at y 136 (005), 140 (006), 150 (007) |
| body | em .0131, pitch 1.2 | img007 table: digit cap 7 px, pitch 11.7 px |
| table | grey header rule A8B0B0, no row rules, green key rows D3EADB | img007 key-row fill D0E8D8; TV header fill 308058 |
| families | 1A7A9A, D86C24, 001A40, 9A54A2 | img005 method header boxes and bars |
| notes | run-on paragraph, em .012, 6E6E78, x .105–.94 | img007 4 lines, pitch 10–11 px, y 709–747, to the right of the logo |
| footer | band from y .941, F6F7F9; logo block bottom-left | band y 705 to the page bottom (img009: F6F7F9); wordmark x 63–135 |

### Citi (1200 x 675; p11, p14, p18)

| field | value | evidence |
|---|---|---|
| margin | .025 | ink bbox x 29/30 to 1172 |
| logo | x .886 y .941, blank | mark x 1063–1105, y 635–660; too small for the fictional name, left blank |
| rules | none | no header rule on any of the three |
| title | em .043, regular, 2D55B9, top .11 | cap y 74–94 (20–21 px) on all three; core 1840A8–2048B0 (heading measure 2D55B9) |
| content_top | .15 | p14 content at y 100; p11 at 88 |
| body | em .017, pitch 1.15 | p14 table: pitch 11–12 px, digit cap 9 px; p11 bullets pitch 12 px |
| palette / families | 2058E0, 081030, 70C0F8, 485058, 388840 | p11 bars; p18 bars 081030 and 2058E0, median 78B8E8, tint E0F0F8 |
| notes | two columns, em .012, to x .86 | p14 notes in two columns, pitch 9 px, y 625–673 |
| footer | page number x1 .968, bar to its left | bar x 1126, number x 1149–1161 |

## Fonts (none substituted; family unmatched for Citi)

PDFs exported with `soffice` under `FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf`, using a fresh `-env:UserInstallation` per export. `pdffonts` shows only ArialMT, Arial-BoldMT and Arial-ItalicMT embedded for all four styled renders (`…/firm-memory-house-style/pdf/`). So the requested face was drawn, not substituted.

- Morgan Stanley, Goldman Sachs, J.P. Morgan: grotesque sans of the Arial/Helvetica class, identified by letterforms (R leg, G spur, flat terminals) in the title and table text. Matched, though Morgan Stanley's title tracking is not reproduced.
- Citi: a geometric sans (round o and C, wide caps), a proprietary face. Drawn in Arial. **Family unmatched.** The Citi heading match covers size, weight, colour and position only.

Cross-check against the coordinator's independent fits: Goldman title at x 145, Arial Bold 22 pt, #003457. Ours: x 147 (img005), em 30.7 px = 22.1 pt on an 11 in page, core 003058. J.P. Morgan at x 63, Arial 24.5 pt regular. Ours: x 63, em 33.5 px = 24.1 pt on a 13.33 in page, regular. All agree within 2 px or 0.4 pt.

## Results (heading match and density, styled vs navy)

`dark` and `gap` as in the ceiling study (`fidelity.measure`). Heading match (`fidelity.heading_match`): the first tall title line in the top 30% of the page, between 16% and 75% of the width. It reports title-line height ratio (ours/real), top offset (fraction of H) and core-colour distance. It says nothing about the typeface.

| page | render | dark | gap | title h-ratio | top offset | colour dist |
|---|---|---|---|---|---|---|
| MS9 | real | 0.090 | 0.03 | | | |
| | navy | 0.028 | 0.02 | 0.76 | −0.052 | 0.214 |
| | **morgan-stanley** | 0.062 | 0.04 | 1.00 | +0.003 | 0.000 |
| GS6 | real | 0.094 | 0.04 | | | |
| | navy | 0.039 | 0.06 | 0.70 | −0.010 | 0.020 |
| | **goldman-sachs** | 0.069 | 0.05 | 0.91 | +0.003 | 0.015 |
| MS19 | real | 0.044 | 0.03 | | | |
| | navy | 0.014 | 0.02 | 0.76 | −0.052 | 0.214 |
| | **morgan-stanley** | 0.028 | 0.04 | 1.00 | +0.003 | 0.000 |
| CITI14 | real | 0.036 | 0.01 | | | |
| | navy | 0.048 | 0.03 | 0.94 | −0.036 | 0.269 |
| | **citi** | 0.058 | 0.05 | 1.06 | +0.002 | 0.000 (title colour set to the measured core) |
| MS9 → JPM style | vs MS9 | 0.071 | 0.03 | 1.29 | −0.031 | 0.157 |
| | vs JPM img005 | | | 1.09 | +0.003 | 0.049 |

PNGs: `MS9-morgan-stanley-1.png`, `GS6-goldman-sachs-1.png`, `MS19-morgan-stanley-1.png`, `CITI14-citi-1.png`, `MS9-in-JPM-jp-morgan-1.png` (navy versions `*-navy-1.png`) in the output folder.

## By eye, beside the real page

- **GS6:** the closest. It has the navy bold two-line heading right of a reserved block, the double-weight rule, yellow key rows with black rules, the navy grid headers and the italic source under the footer rule. Differences: italic ratio rows ("% Growth"); the real grids have centred titles with a rule under them; the "A" badge; the real title is about 9% taller.
- **MS9:** black bold title under the grey top rule, blue subtitle, navy reference and teal methodology bands and bars, red offer line, two-column notes, all as on the page. Differences: the title tracking; the circled A–C/1–4 badges; the callout box; real bars are still thicker; the strip's header row is not bold black as on the page.
- **MS19:** heading, rule, black table rules and blue panel titles match. The commentary has no en-dash sub-bullets or bold-underlined emphasis. The two-column notes break mid-sentence.
- **CITI14:** a large blue title with no rule, thin margins, navy grid headers, two-column notes and a page bar. Differences: the geometric typeface (unmatched); Citi's bold blue key-row text (we tint the row instead); the bridge placement (v2 rows cannot span); dense rows leave a 5% band at the bottom.
- **MS9 in JPM style:** clearly a different house. The real JPM football field is a different chart form (column headers per method, vertical bars), and the profile does not change chart form.

## Remaining design gaps, ranked

1. **Typeface family** for houses with proprietary faces (Citi; any humanist or geometric house). Only Arial, Helvetica and Times are metric-known to the fitter. The fix would be advance-width tables for an installed humanist and geometric face.
2. **Row-level typography:** italic ratio rows (GS, JPM, Citi) and coloured bold key-row text (Citi). Not in spec v2.
3. **Badges, callouts and cross-reference circles** (MS, GS): not expressible.
4. **Chart form per house:** JPM's per-method column headers and GS's Methodology | bar | Comments layout. A profile changes style, not structure.
5. **Leftover space:** bank-tight row pitch leaves 4–5% empty bands, because the oracle content is shorter than the page. Banks fill it with more content, not air.
6. **Title tracking** (MS) and exact bar thickness.

## Not verified

- Profiles are fitted to 3 pages per bank, from a single deck each, and the heading match is in-sample for all four oracle pages. A held-out page per bank (for example GS img007 from another 2025 deck, which uses a different template) is untested. One bank can have several templates.
- Colours are read from JPEG cores, so thin strokes read lighter than the source colour.
- The PNGs are from LibreOffice only. Nothing was opened in PowerPoint.
- No human has judged whether the styled pages "look like" the house.
