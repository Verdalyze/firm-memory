# Wave 5 AC: house style from native .pptx

23 December 2026. Branch `wave5-ac`. Protocol, registered before any extraction: `docs/research/protocols/AC-native.md`
(commit 1ac47b6). Extractor frozen for the confirmatory run at dc7c549. No model calls.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave5_ac.py \
      decks | ablate | measure --label L | misses --label L | genheld | e2e --label L | native   [--held]

Outputs are in `<workspace>/firm-memory-wave5-ac/`:
- `dev/` and `heldout/`: per profile, the decks, the source profile, `recovered-<label>.json`, `ablation.json`,
  `measure-<label>.json` and `e2e-<label>.json`;
- `sheets/`: source against recovered PNGs;
- `native/`: external decks: recovered profiles, geometry sketches, thumbnails and Kestrel Lane pages.

Downloaded decks are in `<workspace>/firm-memory-native-decks/`, with
`SOURCES.json` (URLs and terms). They are not in the repo.

## Summary

1. **Primary: supported.** On our own round trip, 9 development profiles and 646 exercised fields, recovery went
   from **0.192** (swarm A's `extract_pptx`) to **0.954**: 611 exact and 5 within tolerance. The target was ≥ 0.90.
2. **Confirmatory: not supported.** On 3 random profiles drawn after the freeze (257 exercised fields), recovery is
   **0.864**, against a target of ≥ 0.90. The extractor overfits the 9 profiles in four places:
   - panel titles that are not bold;
   - an indent of 0;
   - ratio and subtotal flags when no row carries them;
   - row pitch confounded with justify.

   Details are below.
3. **End to end is close but not byte-identical.** Re-rendering held-out pages with `renderable(recovered)` gives
   identical slide XML on 12 of 97 pages. I looked at the GS and JPM sheets:
   - GS is the same page to the eye, with rows about 1 px apart;
   - on JPM's bridge page the chart runs about 30 px lower, because `content_bottom` was not recovered.
4. **External native decks are a different problem.** There are 7 decks, from GOV.UK (4), the EC, the World Bank
   and Microsoft. The new reader resolves placeholder inheritance and gets plausible titles, palettes and footers.
   It fails on:
   - furniture drawn on the master or layout;
   - picture-only decks (Microsoft's 21 slides are each one full-page PNG);
   - roles that our heuristics assume, such as the first text under the title being a subtitle;
   - mapping theme slots to palette roles.

   None of the 7 is a banking deck.
5. A **content leak** was found by looking at the PIU deck, and fixed. A one-off header text box was read as a
   "tag", which copied a sentence of the source deck onto the new page. A tag must now be at most 40 characters and
   repeat on half the slides. A test covers it.

## Part 1: round trip

**Set-up (as registered).**
- 45 content pages: 35 bench pages, the `summary` and `bridge` pages written for this wave, and 8 wave 4 V
  redraws (ranges table, peer columns, peer strip, premia columns, cards, columns, bridge, bridge beside).
- Extraction deck: 31 pages. Held-out deck: 15 pages.
- Exercised fields come from single-leaf ablation: 42 to 93 per profile. Idle fields are listed in
  `dev/ablation.json`, e.g. `title.max_lines`, `badge.*`, `grid.*`, `table.spanner.*`, `families.1-3` for some
  profiles, and `body.air`.

**What `extract_pptx` reads now (stdlib, OOXML semantics only; renaming every shape changes nothing, tested):**

| section | how |
|---|---|
| fonts | theme major/minor; runs carrying `pitchFamily` give the `{title, body}` form |
| palette | theme slots as render_pptx writes them; text from table body runs; tint from key rows or a full-width light strip; grey_dark from axis tick labels |
| title | placeholder (or largest top text); size = largest seen on 2+ slides; top = box + inset + ascent; x, x1, weight, colour, case |
| subtitle | next text flush with the title within 2.2 title lines, smaller; gap from the title box |
| header rules | horizontal lines above the content at one y on ≥ half the slides (accent bars ≥ 5% wide count) |
| logo, tag | rect centred text boxes in the heading band or recurring at one spot; tags need a `spc` run, ≤ 40 chars, on ≥ half the slides |
| footer | page number = the slide's own number low on the page; text beside it; page bar; rule (≥ 50% wide, y > 0.85); band |
| notes | the lowest wide block of ≤ 9.5 pt text; blocks pushed above the footer rule are not used for `bottom`; run-on from line starts |
| tables | header colour, weight, fill, rule, corner cell; last, row and highlight rules; subtotal and highlight rows by top rule, fill, weight and colour; band fill; ratio indent and italic |
| numbers | parens / minus, `$` on first and total rows only, figure spacing, hanging parentheses |
| body | largest table body size; tightest one-line row / size; any surplus is `justify` |
| football field | gridlines vs reference lines; bands → families in order, reference groups by label colour; alt outlines → second family colour; bar height / row pitch; content bottom from the axis |
| charts | legend swatches give later family colours |
| panel titles | bold text box right above a table: size, weight, colour, alignment, rule under it, units line |
| margin, content top | mode of left edges; first content below the heading when that is lower than heading + 0.1 in |
| inheritance (post hoc, for real decks) | placeholder frame and `defRPr` from layout, master and master text styles; `a:fld` runs |

**Recovery by section (exact or within tolerance / exercised cells).**

| section | dev baseline | dev frozen | held-out random (frozen) |
|---|---|---|---|
| title | 61/65 | 65/65 | 22/22 |
| subtitle | 0/40 | 40/40 | 15/15 |
| rules | 0/37 | 37/37 | 7/7 |
| footer | 11/81 | 81/81 | 26/26 |
| notes | 0/66 | 64/66 | 22/23 |
| palette | 29/75 | 74/75 | 28/30 |
| font | 3/15 | 15/15 | 6/6 |
| margin | 0/9 | 9/9 | 3/3 |
| content_top | 0/8 | 6/8 | 1/1 |
| content_bottom | 0/5 | 0/5 | 1/3 |
| body (size, row_pitch, justify, air) | 0/27 | 17/27 | 3/9 |
| table (existing fields) | 6/78 | 74/78 | 34/36 |
| table, wave 4 Z fields | 0/9 | 8/9 | 5/13 |
| numbers (space, hang_parens) | 0/5 | 5/5 | 2/2 |
| numbers, wave 4 Z (negative, dollar) | 0/3 | 3/3 | 3/5 |
| panel_title | 0/31 | 31/31 | 6/14 |
| logo | 1/29 | 28/29 | 13/15 |
| tag | 5/11 | 11/11 | 3/3 |
| families, reference_family | 8/24 | 24/24 | 10/10 |
| reference_line | 0/22 | 20/22 | 10/11 |
| bar_height | 0/6 | 4/6 | 2/3 |
| **pooled** | **124/646 (0.192)** | **616/646 (0.954)** | **222/257 (0.864)** |

Per development profile (frozen): auto-citi 0.952, auto-GS 0.962, auto-MS 0.981, Citi 0.948, GS 0.920, GS+zA 0.914,
JPM 0.951, MS 0.987, MS+zB 0.988. Held out: random-1 0.854, random-2 0.892, random-3 0.841.

## Fields that cannot be recovered, or were not, and why

- **`body.row_pitch` below ~1.25.** The renderer floors row padding at 0.01 in, and cell margins at 0.003 in.
  Every pitch below about 1.2 + 0.01 in / size draws the same table, so this affects the three auto profiles
  (1.16–1.21) and random-1. This cannot be recovered from any deck.
- **`body.row_pitch` vs `body.justify`.** When every table has spare room (GS on every page), only their sum
  (1.58) shows. A short table with no spare would separate them, and the bench content has none.
- **`body.air`.** Only `max(air, justify)` is visible. It is idle in most profiles.
- **`reference_line.pt` when only emphasised lines appear** (GS: every reference line is emphasised). The base
  weight is then 1/1.5 of what is seen, and nothing on the page says the line is emphasised.
- **`content_bottom`.** It shows only when a football field ends above the notes, or on a page without notes. Our
  notes always reached it, except on the summary pages.
- **`table.max_stretch`, `table.align`, `table.max_width`.** These need the panel width and each column's natural
  width. That could be done with `text_w` per cell, but it was not built (5 cells).
- **`logo.text: null` against `""`.** This is representational: both draw a blank block.
- **`notes.run_on` with no `(n)` markers.** It is undecidable from the lines.
- **Held-out misses specific to the frozen code:**
  - non-bold panel titles are skipped;
  - `table.indent: 0` writes nothing, because no row has a marL;
  - `subtotal_bold` and `ratio_italic` are absent when the content has no such rows drawn distinguishably;
  - `numbers.dollar` is absent when every key row also lacks `$`.

  These are fixable. The protocol forbids fixing them before reporting, so the 0.864 stands.
- **Never exercised by this content (idle):** `title.max_lines`, `subtitle.max_lines`, `badge.*`, `grid.*`,
  `table.spanner.*`, `bars.emphasis_color`, and `families.N.1` without alt ranges. They cannot be scored. Most are
  readable in principle (badge geometry, grid base fill), given pages that use them.
- **Not stored in the pptx at all:** `font.render_substitute` and `font.width_scale` (custom property / wrapping
  only), and `fit.*` (shrink floors).

## Part 2: external native decks (descriptive; my look, not the owner's)

Decks: 7. The search, licence check and download were done by a subagent with unsuffixed Firecrawl and web search;
I reviewed its `SOURCES.json`. The decks were parsed with zipfile and ElementTree only and were never opened in an
application. Each source slide was "seen" as a geometry sketch drawn from the parsed XML (fills, lines, text lines as
bars in their run colour, no glyphs). I also used the deck's embedded thumbnail, which is the cover only.

| deck | terms (summary) |
|---|---|
| ots-webinar-2021, piu-data-insights, natural-england-cpans, ukces-employer-skills-2015 (GOV.UK) | Open Government Licence v3 (gov.uk/help/terms-conditions) |
| ec-horizon-lump-sum-webinar-2026 | EC legal notice: CC BY 4.0, EU logos excluded |
| worldbank-cpf-concept | World Bank terms: non-commercial use, attribution |
| microsoft-fy25q4 | Microsoft terms of use: informational, non-commercial, personal use; no posting or copying to a network. Kept local only |

Licences were rejected or the download was refused for: Havila (no terms found), Houston (no reuse terms), Auburn
(third-party author), World Bank Montenegro (third-party author), HUD/EIA/OBR/IMF (403), OECD and RBA (PDF only).

| deck | title pos/size/colour/weight | palette | font | rules | footer | notes | tables | Kestrel page |
|---|---|---|---|---|---|---|---|---|
| EC Horizon | same (magenta, bold, top-left) | close | same (Arial) | none in source; none | none | none found | close (grey header fill) | drawn; the body placeholder became a large grey "subtitle" |
| OTS webinar | same (purple, left) | close | same | none; none | close (purple page number) | none | — | drawn; looks like the deck's purple voice |
| PIU data insights | close (dark grey, top-left) | close | different (Arial Nova not installed) | none | same (page number at left) | none | — | drawn; the tag leak was found here and fixed |
| Natural England | different (title read as a small green text) | different (pastel theme slots → unreadable pink panel title) | different (Open Sans missing; drawn serif) | none | close | close | — | drawn, poor |
| UKCES | different (white title on a master band I do not read) | different | same family | none | close | none | different (an empty subtotal row) | drawn, poor: white text on white |
| World Bank | different (Office-default 40 pt blue) | Office default theme | same | none | close | none | close | the bridge drew; margin 0.33 pushed panels right |
| Microsoft | n/a: every slide is a full-page picture | theme only | theme only | — | — | — | — | drawn from defaults only |

What this says about real firm files:
1. **Master and layout furniture must be read.** Bands, logos and rules on the master are where a real house puts
   its chrome. Today only placeholder inheritance is followed.
2. **Role heuristics trained on our renderer do not transfer.** "Text under the title = subtitle", "left edge of
   tables = margin" and "theme accent1..6 = primary / accent / primary_mid ..." are our renderer's conventions.
   They are not a firm's.
3. **Picture-only decks need the pixel extractor.** Microsoft embeds each slide as a PNG in `ppt/media`, so the
   pixel path (`extract`) could take those images straight from the zip.
4. A real **advisory or banking** .pptx was not found under permissive terms. This test therefore says nothing yet
   about bank tables, which are the main target.

## Process notes

- Every change after the freeze is post hoc and labelled so: placeholder inheritance, `a:fld` runs, default title
  and subtitle colour from `dk1`, and the tag rule. Re-measured after these changes, the dev and held-out scores
  are unchanged (0.954 and 0.864).
- Tests: `tests/test_style_extract.py` has 4 new tests:
  - round trip of the heading, notes, footer and rules;
  - round trip of the wave 4 Z table and number fields;
  - shape renaming leaves the profile unchanged;
  - one-off header text is not a tag.

  The full suite passes and the golden renderer test is untouched (no renderer change).
- A renderer gap was seen and not fixed: a chart panel in the stacked fallback raises `KeyError: 'rows'`
  (`render_pptx._stack`). The harness treats it as "does not fit".
