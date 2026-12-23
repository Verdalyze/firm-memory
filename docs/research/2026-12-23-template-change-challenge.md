# TC: when a bank's pages look different between two periods, is the template really new?

23 December 2026. Protocol: [protocols/TC-template-change.md](protocols/TC-template-change.md), committed before any distance was
computed. Code: `scripts/template_change.py` (`extract`, `analyse`). Data and images: `<workspace>/firm-memory-tc/`
(`pages.json`, `results.json`, side-by-side pairs). No model calls. This is an independent adversarial check on an opt-in
"freshness" filter. I did not read the filter's own write-ups.

```
env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/template_change.py extract --corpus <checkout>/corpus
env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/template_change.py analyse
```

## Summary

1. **Placebo false-change rate (the key number).** Rule under test: "change if the cross-period distance exceeds the
   within-period between-book distance by more than 10%". Applied to random splits with no time order, it flags a change on:
   - **7%** of splits of earnings decks (21/297): 10% at 1 deck per side, 0% at 2 per side;
   - **17%** of splits of the books inside one fairness filing (237/1400), and 14% of splits across all of an adviser's books;
   - **24–36%** with only 2 books per side (Goldman, Macquarie, Morgan Stanley);
   - **35–39%** with no margin (τ = 1.0).
   By the registered bars the rule is not usable (above 5%). It is not "unusable" overall (below 20%), but it is at 2 books a side or without a margin.
2. **The naive rule is mostly blind, not trigger-happy.** On earnings decks the within-period page-pair distance (≈0.30)
   comes from the mix of exhibits, and it swamps the template signal. Real redesigns score ratios of 1.11–1.99, three of the seven at only 1.11–1.12.
   When pages are matched on the same slide title, an unchanged template sits at 0.01–0.04 and a redesign at 0.13–0.42.
3. **On the 2025–26 fairness books, none of the naive "changes" is a template change.**
   - **Goldman:** deal team, canvas and dating are confounded. Each filing has its own canvas (1.65, 1.30, 1.78). Pages of the same filing are at 0.35 from each other, those of other filings at 0.72. With cover dates instead of filing dates the ratio falls from 1.11 to 0.99.
   - **Morgan Stanley:** books of one deal 17 days apart. On inspection it is the same template, with a different book make-up.
   - **Centerview:** with every control on, the registered rule *adds* a false change (ratio 2.63, permutation p = 0.04). On inspection it is the same template, in early and late books of one deal.
4. **On the earnings decks, 7 of the 9 adjacent-quarter flags are real redesigns.**
   - **Clean redesigns (5):** Goldman 1Q→2Q26, Citi 4Q25→1Q26, Deutsche Bank 1Q→2Q24 and 4Q25→1Q26, J.P. Morgan 3Q→4Q24.
   - **Redesign plus a new canvas (2):** Barclays 3Q→4Q23 and RBC 1Q→2Q25, both 4:3 → 16:9 with new fonts. The canvas control removes these two; it does not explain them.
   - **Not a template change:** one flag is exhibit mix (Citi 1Q→2Q26). One is ambiguous: the fonts are not embedded, plus a title colour change (Citi 1Q→2Q23).
5. **Font substitution (e) is confirmed but invisible to the pixel yardstick.** On 13 identical titles, Goldman's 2Q→3Q26 deck is **23% wider per character**. GS Serif Light was dropped and Arial Bold came in. The naive ratio is 0.94, so nothing is flagged. The risk is not a false change. It is that a "latest deck only" filter learns Arial as the current template.
6. **Template reuse (g): partial.** The earnings deck picks out its own bank's fairness pages with AUC 0.62–0.92: BofA 0.92, JPM 0.90, Citi 0.76, GS 0.71, Barclays 0.62.
   - **Transfer (≥4 of 5 banks):** palette, head and foot rule positions, side margins, title height, density (`dark`).
   - **Do not transfer:** chromatic share (0/5), ink share (0/5), line height (1/5), canvas (2/5), left-edge alignment, row fill and notes bottom (2/5 each).

## Data

| set | content | units |
|---|---|---|
| D1 | quarterly earnings decks of 9 banks (BofA, Barclays, Citi, DB, GS, JPM, RBC, UBS, Wells), 2023Q1–2026Q3, from `corpus/research/vintage-panel/raw/` | 135 decks, 4,756 pages, rendered at 1000 px |
| D2 | fairness / board books from `corpus/edgar`, advisers with ≥4 books of ≥3 pages: Centerview (10 books, 3 filings), Evercore (9, 1), Goldman (9, 3), GS+MS joint (4, 1), Macquarie (4, 1), Moelis (14, 2), Morgan Stanley (6, 2) | 62 books (incl. D3 banks), up to 12 pages a book |
| D3 | banks in both: GS, Citi, BofA, JPM, Barclays | earnings vs fairness pages |

Features: `fidelity.features` (swarm E) plus the aspect ratio, and from the PDFs the word boxes of the title line (`pdftotext -bbox`) and the font list (`pdffonts`). Spreads: pooled robust spreads over all 5,964 pages.

## 1. Placebo: random splits with no time order (naive rule)

| set | books per side | splits | CHANGE at τ 1.10 | τ 1.00 | τ 1.25 |
|---|---|---|---|---|---|
| D1 earnings, within one year | 1 v 1 | 189 | 10% | | |
| | 1 v 2 | 27 | 7% | | |
| | 2 v 2 | 81 | 0% | | |
| | all | 297 | **7%** | 35% | 5% |
| D2 fairness, within one filing | 2–5 | 1400 | **17%** (GS 36%, Macquarie 28%, MS 24%, Centerview 13%, Evercore 10%, Moelis 6%) | 39% | 1% |
| D2 fairness, all books of an adviser | 2–7 | 1400 | 14% (MS 47%, Macquarie 30%, Moelis 0%) | 39% | 0% |

The placebo ratio's median is 0.99, so the 10% margin is the only thing holding the rate down. It decides most verdicts:
three of the seven real earnings redesigns score 1.11–1.12.

**With exhibit matching the ratio becomes unstable.** Within-period pairs of the same slide title in different books are often re-issued copies of the same page, at distance 0.003–0.06. Dividing by them inflates every ratio:
- placebo CHANGE rises to 40% on D1, and to 46% (one filing) on D2;
- the full set of controls gives 39% on D1.

**A ratio rule should not be combined with exhibit matching.**

Exploratory (not registered): the *absolute* difference on matched titles, `cross − within`, works on decks:
- its placebo has p95 0.033, and only 2 of 81 placebo splits exceed 0.10;
- it is ≥0.17 in 7 yearly windows: Barclays 2023–24, DB 2023–24, RBC 2024–25, Citi 2025–26, DB 2025–26 and GS 2025–26 each hold a redesign I confirmed by inspection, and Citi 2024–25 was not inspected;
- JPM's 4Q24 redesign sits inside a year, not at a year boundary, so its windows reach only 0.09 and 0.05.

On fairness books the same quantity has a placebo p95 of 0.167, so slide-type matching there is too coarse to resolve a template change.

## 2. Chronological verdicts and what each control does

Effect = verdicts flipped at τ 1.10, and the median change in ratio. "NA" = no pairs left to compare.

| control | D1 years (27) | D1 adjacent quarters (126) | D2 advisers (7) |
|---|---|---|---|
| naive CHANGE | 6 | 9 | 2 (GS, MS) |
| (a) same filing / deal team | n/a (one IR team) | n/a | GS → NA (no same-filing pair across periods); Centerview 1.07 → **1.30** (adds) |
| (b) same canvas | removes 2 (Barclays 23–24, RBC 24–25) | 2 → NA | GS → NA (each filing its own canvas) |
| (c) drop boilerplate | 0 flips (+0.003) | 0 | 2 flips, adds (+0.09): covers and disclaimers are shared, so they shrink cross distances |
| (d) same exhibit type | ratio degenerate: adds 17 (+0.93) | adds 23 | 1 removed (MS), 1 added (Centerview) |
| (e) drop width-sensitive features | 0 | 1 | 2 flips: GS 1.11 → 1.09, joint GS/MS (4 books) 1.06 → 1.43 |
| (f) presentation date instead of filing date | see §5 | | GS 1.11 → **0.99** (removes), Macquarie 0.89 → 1.15 (adds) |
| all together (registered) | 24/27 CHANGE | 27/73 | Centerview 2.63 (p 0.04), MS 2.46 (p 0.10) |

By the registered bar (≥20% of verdicts flipped or ≥0.05 median ratio), only **(d)** and "all" matter on decks. On D2, (c), (d), (e) and (f) each flip 2 of 7, but with 7 advisers one flip is 14%, so the D2 flips are not evidence on their own.

Where each naive flag ends up, judged by side-by-side inspection of matched pages (pair images in `<workspace>/firm-memory-tc/`):

| flag | verdict | cause |
|---|---|---|
| GS 1Q→2Q26 | real | new title face (GS Serif), logo moved to the bottom left, new rule and table style |
| Citi 4Q25→1Q26 | real | new header, boxed panels, Citi Sans Text Light |
| DB 1Q→2Q24 | real | type refresh (Deutsche Bank Display dropped), smaller legend |
| DB 4Q25→1Q26 | real | number cards, light face |
| JPM 3Q→4Q24 | real | JPMorganChase rebrand: new logo, green accent, Sons / Tiempos |
| Barclays 3Q→4Q23 | real **and** canvas | 4:3 → 16:9 with Effra; the canvas control makes it untestable, not false |
| RBC 1Q→2Q25 | real **and** canvas | 4:3 → 16:9 with RBC Display |
| Citi 1Q26→2Q26 | **false: exhibit mix** | same header and panels, different panel arrangement under the same title |
| Citi 1Q→2Q23 | ambiguous: **rendering** | 2023Q1–2024Q2 Citi PDFs do not embed Citi Sans, so the render substitutes it; the title colour also changed |
| D2 Goldman | **false: deal team + canvas + date** | three deals, three canvases; a Bumble book presented 2025-05-27 was filed 2026-12-14 |
| D2 Morgan Stanley | **false: book make-up** | same template, books of one deal 17 days apart, later books carry more appendix pages |
| D2 Centerview (all controls) | **false** | same template; early "outside-in" pages vs late "for reference only" appendix |

Under the registered attribution rule (yearly windows), the 6 naive yearly CHANGEs end up as follows:
- **3 survive every control and the permutation test:** Citi, DB and GS 2025–26;
- **2 are removed by (b):** Barclays and RBC, which are real redesigns that came with a new canvas;
- **1 fails the permutation test:** DB 2023–24, p = 0.057, the smallest attainable at 4 v 4 above 0.029.

The registered rule therefore misattributes two real changes and, on D2, certifies one false change (Centerview).

## 3. Threat (e): font substitution and width

- **Identical titles in adjacent decks, ≥10% change in advance width per character:**
  - Goldman 2Q→3Q26: **+23%**, bbox height −10%. GS Serif Light, GS Sans Bold and GS Sans Condensed were dropped; Arial Bold and Italic came in. This is the case behind the brief's "22–32% wider".
  - Wells 4Q23→1Q24: +14%, Wells Fargo Sans Display dropped.
  - Barclays 3Q→4Q23 (−19%) and RBC 1Q→2Q25 (−16%): rebrands.
  - DB 2024: −16% with −17% height, so a smaller size, not a wider face.
  - RBC 2023Q3 (+29%, then −22%): the file in that slot is a portrait document (aspect 0.77), not a deck.
- **The font list is not evidence on its own.** It changes in 76 of 124 adjacent pairs (subset embedding, symbol fonts), most of them with no visible change (e.g. JPM 4Q24→1Q25: matched distance 0.025).
- **Our renderer can cause it too.** Citi decks from 2023Q1 to 2024Q2 do not embed 6–7 faces, and JPM and RBC decks miss 3–4. Pages rendered from them use substitute faces, and their first decks after the fix look like a change.
- **The pixel yardstick does not see typeface.** Goldman 2Q→3Q26 has naive ratio 0.94. A freshness filter that keeps only the latest deck would learn Arial titles as Goldman's current template.

## 4. Threats (a) and (b): deal team and canvas are tied up with the filing

Within one period, page pairs from different books of the **same filing** vs **another filing**: Goldman 0.35 vs 0.72, Centerview 0.36 vs 0.50, Morgan Stanley 0.40 vs 0.56, Moelis 0.43 vs 0.40. For three of the four multi-filing advisers, the deal (team, client co-branding, canvas) moves pages more than time does. Goldman's three filings use three canvases (1.65, 1.30, 1.78), so canvas and deal cannot be separated. This agrees with swarm E: within a deck AUC 0.91, across deals 0.69.

## 5. Threat (f): dates

- **Fairness books:**
  - 16 of 62 books (26%) have no date on page 1.
  - Where both dates exist (46), the filing date trails the presentation date by a median of 56 days, a maximum of 566. Seven books lag by more than 180 days: GS's Bumble book of 2025-05-27, filed 2026-12-14; an Evercore book of 2024-08-14, filed 2025-11-05; a GS filing dated 2025-12-31 holding books from 2025-03-25 on.
  - Every book in a filing shares the filing date, so ordering by filing date inside a filing is arbitrary (Morgan Stanley's chronological split was exhibit-name order).
  - Switching to the presentation date moves 2–4 books per adviser between halves.
- **Earnings decks:**
  - The PDF creation date sits a median of 18 days after the quarter end.
  - RBC's labels are fiscal quarters (all 15 created about 30 days *before* the calendar quarter end).
  - Five decks were re-generated 4–13 months later: Barclays 2025Q1 (created 2026-04), DB 2026Q1 and Q2 (2026-10), Citi 2024Q3 (2025-07), UBS 2023Q4 (2024-05). A re-export can carry later fonts.

## 6. Threat (g): template reuse, earnings deck vs fairness book

| feature | same bank, earnings vs fairness, below the cross-bank fairness spread | transfers? |
|---|---|---|
| top rule, foot rule position, margins (left 4/5, right 5/5) | 4–5 / 5 | yes |
| palette | 4/5 | yes |
| title height | 4/5 | mostly |
| density `dark` | 4/5 | mostly |
| title colour | 3/5 (GS earnings blue-grey vs navy books; Barclays cyan vs black) | no |
| title top | 3/5 | no |
| chromatic share, ink share | 0/5 | no |
| line height | 1/5 | no (role-specific) |
| left-edge alignment, row fill, notes bottom | 2/5 | no |
| canvas | 2/5 (JPM 4:3 earnings vs 16:9 book; Barclays the reverse) | no |

Page level: the bank's own earnings deck is closer to its fairness pages than other banks' decks are, with AUC 0.92 BofA, 0.90 JPM, 0.76 Citi, 0.71 GS and 0.62 Barclays. The title-to-line-height ratio differs by role at GS (earnings 1.55 vs books 2.85) and Barclays (1.89 vs 2.36), but not at BofA, JPM or Citi. Caveat: the earnings profile pools all 15 quarters, including the redesigns, and the GS fairness profile pools three deal templates.

## Threats: confirmed and refuted

| threat | status | evidence |
|---|---|---|
| (a) presenter / deal team | **confirmed (books)** | same-filing 0.35 vs other filing 0.72 (GS); GS change untestable once matched |
| (b) canvas | **confirmed, two-sided** | real rebrands came with 4:3 → 16:9 (Barclays, RBC); GS canvas = deal; wrong document in a slot (RBC 2023Q3 portrait) |
| (c) boilerplate | weak | 0 deck flips; D2 ratio +0.09, removing shared covers and disclaimers raises ratios |
| (d) transaction / exhibit mix | **confirmed** | the main noise source (within ≈ 0.30 vs ≈ 0.02 for matched pages); Citi 1Q→2Q26 false flag; matched titles can still hold different exhibits (GS 4Q25→1Q26: 0.16 on one title, same template) |
| (e) font substitution / width | **confirmed** for the bank's own files and for our renderer; **refuted** as a cause of false change in the pixel yardstick | GS +23% width, ratio 0.94; Citi fonts not embedded |
| (f) dates | **confirmed** | 26% undated; lag up to 566 days; RBC fiscal labels; 5 re-generated decks |
| (g) reuse across purposes | **partly confirmed** | palette, rules and margins transfer; density, line height, canvas and alignment do not |

## Recommendations for a freshness filter

1. **Unit = adviser × deal team × canvas, not adviser.** Do not compare books across filings unless the deal team and canvas match. For advisers like GS and MS, "older vs newer" across deals is deal-to-deal variation.
2. **Date every book by its cover presentation date.** Mark undated books (26%) as undated rather than give them the filing date. Within one filing, never order by filing date.
3. **Do not use a cross/within ratio.** Within-period pairs include re-issued drafts of the same page, so the denominator collapses once exhibits are matched. Instead:
   - match pages on title or exhibit;
   - use the absolute difference;
   - calibrate it on a placebo from the same kind of material (decks: p95 0.03, real redesigns ≥0.17; fairness books: p95 0.17, too noisy to resolve).
4. **At least 4 books per period, and require persistence.**
   - A permutation p below 0.05 needs 4 v 4 (smallest p 2/70). With 2 a side, the false-change rate is 24–36%.
   - Call a change only if the new style holds in **≥2 consecutive books** and the jump sits at one transition. A permutation test on time-ordered splits also fires on slow drift (BofA 2023–24: ratio 1.01, p = 0.029).
5. **Treat a canvas change as a change signal, after checking the document.** In the decks, aspect jumps came with real rebrands. Check page size and page count first, because a wrong file can fill a slot.
6. **Check fonts on their own.**
   - Read embedded faces (`pdffonts`, `emb`), and refuse or flag renders with substituted faces.
   - On repeated titles, compare advance width per character. A jump of 10% or more with the same height is a typeface change, which the pixel yardstick cannot see.
   - Do not suppress the older evidence for typeface until a second book confirms the new face (GS 3Q26).
7. **Only palette, rules and margins carry over from investor or earnings material to board books.** Never take density, line height, title colour, alignment or canvas from earnings or investor templates.
8. **Drop boilerplate before measuring.** It is cheap and slightly reduces cross-book dilution. It is not a fix.

## Amendments and limits

- **Not registered:**
  - D2 books were capped at 12 evenly spaced pages each, for compute.
  - On D1 the deal-team control is the identity, since one IR team presents every quarter.
  - The absolute matched-title difference, and all side-by-side inspection, are exploratory.
- **Inspection is mine (one reader, unblinded) on 12 pairs.** It is not a human label set.
- **Earnings decks are not fairness books.** The D1 placebo rate is a lower bound for board books, which vary more inside one period.
- **Fairness data are thin:** 7 advisers, 2–3 filings each, all filed in 2025–26.
- **Fonts:** title width comes from PDF word boxes (advance widths), and bbox height depends on font metrics, so height ratios across faces are approximate.
- **Untested:** whether the owner sees the flagged pairs as "different template".

## Amendment (23 Dec)

A reviewer raised two factual errors. I checked both against the PDFs. Both are right, with one qualification on
the GS cover. The tables and scores above are left as frozen; corrected numbers are given here only. The frozen outputs are
kept as `pages.frozen.json` and `results.frozen.json` next to the new `pages.json` and `results.json`.

### A. Goldman 2Q→3Q26: what the titles are set in

**What was wrong.** §3 and summary item 5 say "GS Serif Light was dropped and Arial Bold came in", and the §2 inspection
table credits the 1Q→2Q26 redesign to "a new title face (GS Serif)". Both read the document-level font list
(`pdffonts`), not the fonts the titles are set in. Font resources often list faces that no title uses.

**Corrected facts** (placed spans: PyMuPDF `get_text("dict")`, font name and size of every span):

- **All 13 matched titles** are set in `GSSansCondensed-Regular` 30 pt in 2026Q2 and in `ArialMT` 30 pt (regular, not
  bold) in 2026Q3. On page 5 ("Global Banking & Markets Net Revenues") the bbox width is 447.84 pt vs 570.24 pt
  (+27.3%), as the reviewer said. Across the 13 titles the bbox widens by 22–32% (median +25%). The earlier +23% per
  character came from `pdftotext` word boxes; that number stands as measured.
- **GS Serif Light is placed in the 2Q26 deck, but never in a title.** It sets the cover (78 pt, "Second Quarter 2026 /
  Earnings Results Presentation") and the CEO quote on page 2 (20 pt). Page 5's font list has no GS Serif, as the
  reviewer said. So the 1Q→2Q26 redesign is: titles from Arial Bold 19 pt to GS Sans Condensed 30 pt, body from Arial
  to GS Sans, and a canvas of 960×540 → 1152×648 pt. The aspect ratio is the same 16:9, so control (b) cannot see it.
  The verdict "real redesign" stands; its stated cause was wrong.
- **The face change in 3Q26 covers the whole deck, not just the titles.** Of 242 text spans that match between the decks
  (same page, same text), 241 keep their point size and 169 keep their x position within 1 pt. Every face maps to its
  Arial counterpart by style:
  - GS Sans Regular → ArialMT (176 spans);
  - GS Sans Bold → Arial Bold (24);
  - GS Sans Condensed → ArialMT (13);
  - GS Sans Italic → Arial Italic (13);
  - GS Serif Light → ArialMT, on the cover and the quote.

  The 2Q26 geometry is kept: canvas, 30 pt title size, title at x = 36 pt. Goldman's decks from 2023Q1 to 2026Q1 were
  all set in Arial.

**What the file alone can tell about the cause.** I found no evidence that settles it.

Points that lean towards an authoring-side fallback rather than a redesign:
- the mapping is one-to-one by style, at the same sizes and positions;
- a display serif (cover, quote) and a condensed title face both become plain Arial;
- the title size of 30 pt was set for a condensed face and was not adjusted, although the titles are now about 25%
  wider;
- GS Sans Italic is still placed on pages 2 and 9 ("$ in millions"), and a GS Sans Regular subset is embedded but not
  used;
- the Workiva export changed from version 015.001 to 017.002.

Points against, or neutral:
- Arial is Goldman's long-standing deck face, so going back to it is plausible as a choice;
- every font in both files is embedded, so this is not substitution by our renderer or by a viewer. If it is a
  substitution, it happened when Goldman's own pipeline made the file.

Telling a deliberate change from an export fallback needs outside evidence that is not in the corpus: the 4Q26 deck,
or other Goldman documents from 3Q26. I therefore call the cause **undetermined**, with the pattern consistent with a
fallback at export.

**Impact on conclusions.**
- Threat (e) is still confirmed. The pixel yardstick is still blind to it (naive ratio 0.94).
- Recommendation 6 gets stronger: do not let a single latest deck re-teach Goldman's face.
- One wording is retracted: "font substitution" as an *established cause*. What is established is a face change at
  constant layout, of unknown cause.
- A font check should read the fonts of **placed spans**, not `pdffonts` resources (recommendation 6, first bullet).

### B. RBC 2023Q3 is a deck, stored with /Rotate 90

**What was wrong.** §3 and the threats table say the RBC 2023Q3 file is "a portrait document (aspect 0.77), not a deck",
and recommendation 5 cites it as a wrong file in a slot. It is the real deck ("2023q3slides vFinal", 48 pages, printed
to PDF through Distiller). It is stored as 612×792 pt with `/Rotate 90` on all 48 pages, so it is displayed at 792×612
like its neighbours. On page 3 the same ArialMT 19.8 pt spans sit at the same displayed positions as in 2023Q2 and
2023Q4. `pdftoppm` applies the rotation, so the rendered PNGs and every pixel feature were already correct. `pdftotext
-bbox` reports the unrotated page size but word boxes in displayed space. Only the aspect ratio and the title-line
measures (width and height divided by the wrong page side) were wrong.

**Fix.** `_words` in `scripts/template_change.py` now swaps the page width and height on pages whose rotation is 90 or
270 (read from `pdfinfo`). I re-ran `extract` and `analyse`. Only the 48 pages of `rbc-deck-2023q3` changed. What moved:

| quantity | frozen | amended |
|---|---|---|
| RBC 2023Q3 aspect | 0.773 | 1.294 (same as 2023Q1–2025Q1) |
| RBC 2Q→3Q23 / 3Q→4Q23 title width per char | +29% / −22% | −0.3% / +0.3% |
| RBC 2Q→3Q23 / 3Q→4Q23 title bbox height | −7% / +8% | +20% / −17% (a `pdftotext` bbox artefact of the distilled file: the placed spans are the same font and size) |
| RBC 2023–24, control (b) | 0.99 | 1.01 |
| RBC 2023–24, all controls | 0.99 (p 0.66) | 1.11 (p 0.11, not significant) |
| RBC 2Q→3Q23 and 3Q→4Q23, (b) and all | NA | (b) 1.02, 1.02; all 1.41, 2.59 |
| D1 years, all controls CHANGE | 24/27 | 25/27 |
| D1 adjacent quarters, all controls CHANGE | 27/73 | 29/75 |
| D1 placebo, all controls CHANGE | 86/218 (39%) | 89/221 (40%) |
| D1 placebo, (b) CHANGE | 16/288 (6%) | 16/291 (5%) |

The naive ratio is unchanged everywhere, because it uses pixel features only.

**Impact on conclusions.**
- The headline numbers do not move: placebo 7% / 17%, the six naive yearly CHANGEs and their attribution, and the
  verdicts on the inspected flags.
- The new "all controls" flags on RBC 2023 come from the degenerate exhibit-matched ratio (§1) and support the warning
  already given against it.
- Retracted: "wrong document in a slot (RBC 2023Q3 portrait)" under threat (b), and the RBC line in §3.
- Recommendation 5 still holds, but its example is wrong. Read page rotation before page size: with `/Rotate` applied,
  every RBC deck before 2Q25 is 792×612. The corpus has no confirmed case of a wrong file in a slot.
