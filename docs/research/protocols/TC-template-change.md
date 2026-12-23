# TC registration: when a bank's pages look different between two periods, is it a template change?

Registered 2026-12-23, before any distance below was computed. Only file listings, page counts and the label inventory
were read. Rules are frozen; later changes go in a dated amendment at the end. Results go in
`docs/research/2026-12-23-template-change-challenge.md`, negatives included. This is an adversarial challenge to an
opt-in "freshness" filter (suppress older design evidence, detect template change). Its author did not read the filter's
own write-ups. No model calls. Images and per-page data stay outside the repo in `<workspace>/firm-memory-tc/`.

## Claim under attack

"If an adviser's pages in period B are further from its period-A pages than its books are from each other within a
period, the template changed."

## Data

**D1, quarterly earnings decks (same issuer, same IR team, dated by quarter).** `corpus/research/vintage-panel/raw/`
`{bank}-deck-{yyyy}q{n}.pdf`, 9 banks (bac, bar, citi, db, gs, jpm, rbc, ubs, wf), 2023Q1–2026Q3 (15 decks each).
Every page is rendered to PNG at 1600 px wide with `pdftoppm`. Per-page text, word boxes and fonts come from
`pdftotext -bbox` and `pdffonts`. One deck = one book.

**D2, fairness / board books (SEC filings).** `corpus/edgar/*/*/` page images and their page JSON (`bank`,
`slide_type`, `text`). One exhibit = one book. The book's **presentation date** is the first full date
(`Month d, yyyy` or `m/d/yyyy`) in the text of its first page; its **filing date** is the manifest date. Advisers are
normalised as in `scripts/fidelity_validate.py` (`norm_bank`). Advisers used: every adviser with ≥4 books
(exhibits) in total that have ≥3 pages each.

**D3, template reuse.** Banks present in D1 and D2: Goldman Sachs, Citi, Bank of America, J.P. Morgan, Barclays.

## Features

`firm_memory.fidelity.features` (the swarm E yardstick, 800 px): title top, title height, title colour, head/foot
rules, side margins, line height, chromatic share, 24-bin palette, left-edge alignment (the `STYLE_KEYS` set plus
title colour and palette), and for diagnostics `dark`, `ink`, `body_bottom`, `row_fill`. Added: **aspect** (image width
/ height). Spreads for `style_distance` are the pooled robust spreads (IQR/1.35, floored at default/3) of all pages in
D1 ∪ D2, computed once, label-free.

## Detector under attack (naive)

For one adviser and two page sets A and B (each page tagged with its book):

- `cross` = median `style_distance` over all page pairs (a in A, b in B);
- `within` = median `style_distance` over page pairs from **different books of the same period** (A–A and B–B
  pooled). When a period has one book, page pairs inside that book are used instead (marked "1-book").
- `ratio = cross / within`. **Verdict CHANGE if ratio > 1.10.** Sensitivity: τ = 1.00 and 1.25.

Naive inputs: all pages (covers, disclaimers, dividers included), all canvases, all exhibit types, all decks of the
adviser, dated by filing date (D2) or the file-name quarter (D1).

**Calibrated detector (comparison).** Same statistic, but CHANGE only if `cross − within` exceeds the 95th percentile
of the same quantity over all distinct re-splits of the period-A ∪ period-B books into groups of the same sizes
(book-label permutation; exact when ≤ 5,000 splits, else 2,000 random).

## Splits

- **D1 chronological:** for each bank, A = calendar year Y, B = Y+1, for (2023, 2024), (2024, 2025), (2025, 2026)
  → 27 comparisons, 4 v 4 decks (3 for 2026). Plus adjacent quarters (1 v 1 deck, 14 a bank).
- **D1 placebo (key number):** within each bank-year, every split of its decks into two halves (4 decks: 3 splits of
  2 v 2; 3 decks: 3 splits of 1 v 2), and every pair of decks in the same year (1 v 1). No temporal order.
- **D2 chronological:** per adviser, books sorted by presentation date and split at the median into earlier and later
  halves.
- **D2 placebo:** per adviser, 200 random splits (seed 20261223) of the books of **one filing** (≥4 books) into two
  halves; and per adviser, 200 random splits of all books ignoring dates.

**Placebo false-change rate** = share of placebo splits with verdict CHANGE at τ = 1.10, reported for D1 and D2
separately, overall and by books per side.

## Controls (each applied alone on top of the naive detector, then all together)

| threat | control | D1 | D2 |
|---|---|---|---|
| (a) presenter / deal team | compare only books from the same filing (same deal team); and report within-period same-filing vs cross-filing distance | n/a (same IR team) | yes |
| (b) canvas | pairs only within the same aspect bucket (±3%) | yes | yes |
| (c) boilerplate | drop cover, disclaimer, divider, contents, agenda pages (D2: `slide_type` as `SKIP_TYPES`; D1: first page, pages with < 25 words, pages matching forward-looking / non-GAAP / disclaimer / appendix-divider wording) | yes | yes |
| (d) exhibit mix | pairs only between pages of the same exhibit type (D2: same `slide_type`; D1: same normalised slide title text) | yes | yes |
| (e) font substitution / width | drop width-sensitive features (margins, left alignment) from the distance; and measure title width per character (word boxes) on title-matched pages between quarters, with font names from `pdffonts` | yes | no (raster only) |
| (f) dates | D2: split on presentation date (cover) instead of filing date; count books whose period changes. D1: compare the file-name quarter with PDF creation dates | yes | yes |

**Effect of a control** = share of chronological verdicts that flip, and the median change in `ratio`.

## (g) Template reuse (D3)

For each D3 bank, per feature: the distance between the median of its earnings-deck pages and the median of its fairness
pages, in pooled spreads, against the same distance between two **other** banks' fairness medians (cross-bank baseline).
A feature **transfers** if same-bank earnings↔fairness is smaller than the cross-bank baseline median in ≥ 4 of 5 banks.
Expected role-specific (not transferring): title height, line height, `dark`/`ink`, `body_bottom` (notes).

## Pass bars, fixed now

1. **Naive detector unusable** if the D1 or D2 placebo false-change rate at τ = 1.10 is ≥ 20%. **Usable** if both ≤ 5%.
2. A control **matters** if it flips ≥ 20% of chronological verdicts or moves the median ratio by ≥ 0.05.
3. A chronological CHANGE counts as a **real template change** only if it survives every applicable control and the
   calibrated detector. Each naive CHANGE that does not is attributed to the first control (order a–f) that removes it.
4. **Minimum books per period** = the smallest books-per-side at which the calibrated detector's placebo rate is ≤ 5%
   and a permutation p < 0.05 is attainable.
5. **Threat (e) confirmed** if title width per character changes by ≥ 10% between adjacent quarters on title-matched
   pages with identical text and the font list changes, in at least one bank.

## Not tested

Human judgement of whether two periods "look different"; any H25 outcome; private or client material.
