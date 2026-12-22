# DT-B reviewer report: independent re-code of the typography subsample

Date: 22 December 2026. Reviewer: independent Claude Opus 5.5 session. Investigation: DT-B (typography by role), write-up `docs/research/2026-12-23-dt-type.md` (commit e281edf on branch `worktree-wf_16aca6da-56c-3`). That file is not on this branch, so this report stands alone instead of being appended as a "Reviewer" section. Rule: `docs/research/protocols/DT-sample.md` section 4 (B) and section 5 (reviewer), which is on branch `worktree-wf_16aca6da-56c-1`. Neither rule was changed.

No page images are in the repo. Raw reviewer codes, scripts and the agreement output are outside the repo at `firm-memory-dt/type-review-codes.json` and `firm-memory-dt/type-review/` (`measure.py`, `coding.py`, `compare.py`, `agreement.json`, `agreement-same.json`).

## 1. Order of work (blinding)

1. I read the protocol and `sample.json` (sha256 `2e4d003d…cfe1d`, the same as at registration).
2. **Subsample.** I used the registered reviewer draw, `random.Random("20261222|reviewer").sample(page_ids, 16)`. Re-running it reproduces the 16 ids stored in `sample.json` exactly. They are 6 VG, 5 NT and 5 OP pages from 6 advisers; the draw happens to contain no PJT or Houlihan Lokey page.
3. I coded all 16 pages from the 1600 px resample (`sips --resampleWidth 1600` of the registered 2200 px PNGs) before opening anything the investigator produced. The blind file had sha256 `b38b3fe6…72596`, written at 22:28 CET.
4. Only then did I open `type-codes.json` and the write-up. Two of my codes were corrected after unblinding (section 4). Both corrections are recorded in the codes file and were not applied to the agreement figures.

| Accession | Page | Adviser | Stratum |
|---|---|---|---|
| 0001104659-26-139701 (c)(viii) | 5, 23 | Centerview | OP |
| 0001104659-26-139701 (c)(viii) | 7, 10 | Centerview | VG |
| 0001104659-26-139701 (c)(xxv) | 13 | Moelis | VG |
| 0001104659-26-139701 (c)(xxv) | 36, 38 | Moelis | OP |
| 0001140361-25-002799 (c)(6) | 16, 19, 23 | Lincoln | NT |
| 0001140361-25-003656 (c)(10) | 3 | Citi | NT |
| 0001140361-25-003656 (c)(10) | 4 | Citi | VG |
| 0001140361-25-003656 (c)(9) | 2 | Qatalyst | NT |
| 0001140361-25-003656 (c)(9) | 3 | Qatalyst | VG |
| 0001193125-25-079623 (c)(15) | 7 | Morgan Stanley | OP |
| 0001193125-25-079623 (c)(15) | 31 | Morgan Stanley | VG |

**How I measured.**
- Each role instance was located by eye as a line region at 1600 px.
- Tesseract `makebox` on a 4x Lanczos crop of that region located the glyphs.
- Glyph height is the ink extent at grey 128 or darker, as registered, taken as the union of components centred in the character box.
- When that extent differed from the OCR box height by more than 30%, I retried at the region's Otsu threshold. This happens when a thin, grey or low-resolution glyph breaks into fragments. Reversed and coloured text used Otsu from the start.
- Nine instances where OCR failed were measured by hand from ASCII row profiles. They are listed in `coding.py`.
- Instance convention: for header, body and total, the first row of that role; for the other roles, the first line.

## 2. Agreement

The investigator never coded the subsample a second time, so these are the first agreement figures DT-B has.

| Measure | Basis | Agreement | κ | Protocol threshold |
|---|---|---|---|---|
| Role present / absent | 16 pages × 8 roles = 128 | 122/128 (95%) | 0.89 | ok |
| Same instance chosen | 84 roles both coded | 65/84 (77%) | – | (not registered) |
| Case | 65 same-instance pairs | 61/65 (94%) | 0.89 | ok |
| Slant | 65 | 65/65 (100%) | 1.00 | ok |
| Weight | 65 | 62/65 (95%) | 0.90 | ok |
| Colour | 65 | 65/65 (100%) | 1.00 | ok |
| Cap px, registered (flat caps), ±1 | 20 both measured | 19/20 (95%); 17 exact | – | ok |
| Digit px, registered, ±1 | 15 | 11/15 (73%) | – | **below 80%: unreliable** |
| Investigator's headline size, cap basis, ±1 | 20 | 19/20 (95%) | – | ok |
| Headline size, digit basis, ±1 | 10 | 7/10 (70%) | – | **unreliable** |
| Headline size, `~` approx basis, ±1 | 19 | 13/19 (68%) | – | **unreliable** |
| All headline sizes, ±1 | 49 | 39/49 (80%); mean difference −0.14 px | – | borderline |

When pairs with different instances are included (84 pairs), case, weight and colour each agree on 77/84 (92%). Kappa is 0.85, 0.82 and 0.79 respectively.

**What this means.**
- The style codes reproduce well.
- Title size reproduces well.
- The two weak points are instance choice (1 role in 4 differs) and every size below about 9 px or not taken from a flat-topped capital. The digit and `~` (approximate) bases fail the registered 80% bar.
- Unreliable sizes include most notes and source sizes and the Lincoln and Qatalyst body sizes.

## 3. Every disagreement, with my verdict after looking again

Page ids are accession, exhibit and page. "Inv" is the investigator, "Rev" is me.

**Presence (6)**
- Centerview p7, total. Inv coded "$19.00 Median" in the Relevant Metrics box; Rev coded no total. The box is a legend of reference values, not a table row, but it is literally labelled "Median". **Ambiguous.**
- Centerview p10, header. Rev coded the logo row ("Target") under the chart; Inv coded no header. **Ambiguous.**
- Moelis p13, total. Rev coded the "Average" row (the rule lists mean rows); Inv coded none. **Rev**, by the literal rule.
- Citi p3, secondary. Inv coded the blue group label "Enterprise Value / Revenue"; Rev coded none. **Inv**: it is a table group header.
- Qatalyst p3. The bar "Selected Companies Analysis (2)" over a football field was coded as header by Inv and as secondary by Rev. There is no table, so **Rev**; this is minor.

**Different instance (19 of 84)**
- **"Note:" lines coded as notes**: Lincoln p19, Citi p3 and Qatalyst p2. The rule covers numbered or symbol-keyed notes only. **Rev.** Inv was also inconsistent: on Centerview p10 it took "(1)" rather than "Note:".
- **Lincoln's subtitle in the title band** ("Selected Public Companies – Financial Metrics", "Premiums Paid Analysis", "Equity Capitalization Table"; pp. 16, 19, 23). Inv took the smaller table title or a group label as secondary. The rule names "the subtitle line" first. **Rev.** This lowers Lincoln's secondary sizes in Inv's data (Inv 14 px against the band's 22–23 px on pp. 19 and 23).
- **Lincoln p19, body and total.** Every data row is a "25th Percentile" or "Median" row, which the registered rule defines as a total-type row. Inv used "25th Percentile" as body and the green "NeueHealth" row as total. **Rev, by the rule, but the rule is the problem.** On percentile tables the literal rule leaves no body row.
- **Reading-order slips**: Rev takes the first row or line in reading order.
  - Centerview p10 body: "Date Ann." row (Rev) against "TEV" row (Inv). **Rev.**
  - Lincoln p16 body: Alignment row (Rev) against Centene row (Inv). **Rev.**
  - Qatalyst p2 body: 1-Day row (Rev) against 30-Day row (Inv). **Rev.**
  - Citi p4 chart: the "Earnings Date" legend (Rev) against the "$310" tick (Inv). **Rev.**
  - Morgan Stanley p31 secondary: "Company Event" (Rev) against "Last 2 Years Stock Price Performance" (Inv). **Rev.**
  - All are minor, and the style codes are unchanged.
- **Citi p3 body.** The first body row is the blue bold "Share Price" row (Rev); Inv took a plain "Current (01/24/25)" row. **Rev by the rule.** Inv's row is the more representative one, which is a weakness of "first in reading order".
- **Qatalyst p2 total.** Inv took the boxed, filled "FD Equity Value Excluding…" row. Rev took the bold "Fully-Diluted Equity Value", which has no rule and no fill. **Inv.**
- **No clear answer**:
  - Centerview p10 chart (8.1x leftmost or 22.7x topmost).
  - Citi p4 header (the "VWAP" row or the "Alpha" row).
  - Qatalyst p2 header (the "Share Price:" row inside the band, or the column titles).
  - Morgan Stanley p31 chart (the $40 tick or the inset's $20 tick).

**Style, same instance (7)**
- Case, 4 instances: Moelis p13 source, p38 notes and p38 source, and Lincoln p16 source. These are lists of proper nouns that are neither title nor sentence case. **Trivial.** The case categories do not fit these lines.
- Centerview p5 notes, weight. Rev coded bold blind. Stroke widths match the regular notes on pp. 7 and 10. **Inv; I withdraw my code.**
- Citi p3 header and total, weight. Inv coded both regular. Mean ink-run width at grey 128 or darker is 2.7–3.3 px for these, against 2.0–2.25 px for body cells. **Rev: both are semibold.**

**Size, same instance (beyond ±1)**
- Citi p3 title, 33 (Inv) vs 35 (Rev). The title is blue; I used Otsu and Inv used grey 128. **Inv** under the registered threshold.
- Centerview p7 chart "$24", 18 vs 20. Same cause: accent colour and threshold. **Inv.**
- Centerview p7 body, 14 vs 16. The row profile of "11.7x" gives 15. **Tie.**
- Lincoln p23 total, Inv 27 vs Rev 16. The filled row is about 23 px tall and Inv's own approximate value is 19. **Rev**; 27 is a measurement error.
- Morgan Stanley p31 source, 10 vs 8. The profile gives 8. **Rev.**
- Lincoln p16 source, 12~ vs 14. The "I" of "IQ" spans 14 rows. **Rev.**
- Centerview p10 source, 6~ vs 8. Glyph runs are 7–8 px. **Rev.**
- Moelis p13 header, 18~ vs 14. **Rev.** Inv's approximate value takes in the parenthesised second line.
- Moelis p13 and p38 notes and Moelis p13 source, Inv 6–7~ vs Rev 9–10. ASCII profiles give 7–8 px, so **neither is right.** These grey footers run 6–8 px at 1600 wide. Most glyphs never reach grey 128, and both of our methods miss by 1–3 px.
- Qatalyst p2 body, Inv 6 (digit basis) vs Rev 10 (cap). After unblinding I profiled "$237.59" by hand: the digits are 8–9 px and the "E" is 10 px. **Rev.** Inv's 6 is wrong. My own blind digit value of 7 was also wrong and is corrected to 9 in the file.

## 4. Lookup test (not re-read)

I could not act as the blind reader: I had already seen every subsample page at 1600 px. I audited the investigator's lookup rows on the subsample instead.

- **Truth values.** There are 55 audited cells on the subsample, and 48 were read correctly. The values match the pages, with one exception: on Lincoln p23, 4 of the 6 cells are not cells.
  - "8,285", "14,434" and "241" are fragments of "8,285,786" and "14,434,241". Tesseract splits Lincoln's spaced commas.
  - "2" is the footnote marker "(2)".
  - All four were scored correct, and two were counted as emphasised.
  - The 32-cell audit therefore missed some fragments. Lincoln pp. 22 and 25, with values "8,494", "11,359", "99" and "30", should be checked the same way.
  - The effect on the headline is small: at most 4 cells out of 243.
- **Statistics.** The tests recompute exactly. McNemar 4 vs 9 gives two-sided binomial p = 0.267; the page sign test 5 vs 7 gives p = 0.774.
- **Digit height and adviser.**
  - Qatalyst supplies 26 of the 102 cells under 4 px and reads 13 of them.
  - Within advisers, small digits still do worse. Below 4 px against 4 px or more: Moelis 7/12 vs 20/21, Morgan Stanley 16/21 vs 7/8, PJT 8/13 vs 18/18, Lincoln 5/7 vs 17/20, Citi 13/14 vs 18/18. Houlihan Lokey reads 8/8 vs 21/21.
  - Without Qatalyst, cells under 4 px read 58/76 (76%).
  - So the digit-height effect is not only an adviser effect, but its size is inflated by one house.

## 5. Headline claims: do they survive?

1. **Median sizes by role.**
   - *Title 32 px: survives.* Cap agreement is 95%.
   - *The other medians survive only as an ordering*: title ≫ secondary > header ≈ body ≈ total ≈ chart > notes ≈ source. The exact pixel values do not survive.
   - 156 of the 339 measured roles are `~` approximations, which agree with mine only 68% of the time within ±1. Notes (8.5) and source (8) sit at the measurement floor, where both methods miss by 1–3 px.
   - The secondary median also mixes two kinds of instance: band subtitles and table titles.
2. **Title : body ≈ 2.6, renderer 2.22 below the lower quartile.**
   - *The direction survives.* On the 7 subsample pages where both of us have a title and a body, my per-page title/body ratio is within 0.17 of the investigator's on 6.
   - *Qatalyst's 4.67 does not survive.* It comes from a body digit of 6 px that is really about 9 px. The corrected Qatalyst p2 ratio is about 2.8.
   - So the adviser range "2.17 to 4.67" is wrong at the top.
   - The quantitative "10 of 45 pages at or below 2.22" is fragile: a 1 px change in body size moves a ratio by about 0.2.
   - The renderer facts check out: `TITLE_PT, TITLE_FLOOR = 20, 16`, `BODY_PT = 9`, `NOTE_PT = 7` at lines 67–70, and the title is drawn bold at line 380.
   - The recommendation to raise the default title to about 23 pt remains reasonable.
3. **Headers same size as body, set apart by bold or a band; totals bold and about 1 px larger.**
   - *Headers survive.* In the subsample, header and body are within 2 px on every page with both, except Moelis p13 (14 vs 11 px on one capital; the digits are 14 vs 13).
   - *Totals survive only in part.* "The four regular totals are Citi and Houlihan Lokey" is contradicted for Citi: its header and total are semibold by stroke width.
   - The total counts also depend on an instance rule that the investigator did not apply literally: percentile, median and mean rows are totals under the rule. On Lincoln p19 and Moelis p13 the investigator treated them as body rows or left them out.
4. **Titles regular on 40 of 64 and Title Case on 56 of 64.**
   - *Survives on the codes:* 100% agreement on title case and weight in the subsample.
   - *It does not survive as a frequency claim.* Title weight and case are nearly constant within a house, so the real evidence is about 5 of 8 houses regular and one mainly sentence-case house (Moelis). It is not 64 independent observations; Inv's own table shows a few exceptions within a house, such as Moelis p6 and PJT p6.
5. **Notes always regular and dark; italic only at Qatalyst and Houlihan Lokey.**
   - *Survives.* My single blind "bold" was my own error.
   - Caveat: 3 of the 16 subsample notes instances are unnumbered "Note:" lines, which fall outside the rule. They share the style of the numbered notes, so the style claim is unaffected.
6. **Lookup at 480 px: 207 of 243 read correctly (85%); Tesseract reads 1 of 243.** *Survives with caveats:*
   - The reader was the same coder (a disclosed deviation).
   - The cells were located by numbered box, not by row and column labels.
   - Some cells are split numbers or footnote markers.
7. **Emphasis did not help.** *Survives as a null result*, but it is underpowered: there are only 13 discordant pairs. It shows that emphasis gave no large advantage at 480 px. It does not show that emphasis has no effect.
8. **Digit height decides it.** *Survives in direction.* The effect holds within 5 of 6 advisers. Its size is inflated by Qatalyst's small serif figures, and the "under 4 px, 70%" figure is 76% without Qatalyst.

## 6. Problems with the rule, found by re-coding

- **"First in reading order"** does not say whether rows or columns come first. Of the 19 instance differences, 9 come from this.
- **The total definition** (percentile, median and mean rows) turns some tables into all-total tables.
- **Grey 128 or darker** fragments small grey type on low-resolution sources. This affects all Moelis and Lincoln footers and Morgan Stanley's notes. Any amendment should register a contrast-relative threshold.
- **Digit height as a stand-in for cap height** assumes lining figures. This failed on Qatalyst p2 because of the measurement, not the typeface; the digits are about 9 px against a 10 px cap.
- **Tiny footers.** Sizes under about 9 px at 1600 wide should be reported with ±2 px, not as point medians.
