# What disappears when we simplify a bank exhibit?

Exploratory transfer, 22 December 2026. On [J.P. Morgan’s IHS page](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3img004.jpg), **19 of 24 management and consensus pairs show identical rounded dollar labels. Every one of those 19 pairs has different corresponding rates.** The thin rows below the bars let the reader compare growth, margins and conversion. Removing them to make the slide look cleaner would hide the size and direction of those differences.

Correction, 23 December 2026. The first reading counted 20 matches, including three for EBITDA. Rechecking image 4 shows $1.1bn for management and $1.0bn for consensus in 2026E. Recomputing leaves the rate comparison and all nine changed answers intact.

## What each layer adds

Count six forecast years per metric. Compare displayed amounts at their printed precision. The last column deliberately shifts consensus one year left, wrapping the first year to the end. Count changes in the answer to “Is management's rate higher?” All strings survive this corruption.

| IHS exhibit | Same printed amount | Management rate higher | Answers changed by shift |
|---|---:|---:|---:|
| Revenue and growth | 6 | 2 | 5 |
| EBITDA and margin | 2 | 5 | 0 |
| EBITDA after leases and margin | 6 | 2 | 3 |
| Unlevered free cash flow and conversion | 5 | 2 | 1 |

The shift changes 9/24 answers. A correct count of labels misses all nine. In 2028 both revenue labels read $1.9bn. Growth is 5.6% versus 2.6%. The displayed rates measure a different quantity from the bars. They cannot recover precise dollar amounts. Preserve case order, year alignment, the accounting basis and the reference qualification.

Three further source checks illustrate what to preserve in other page types.

- [Morgan Stanley, image 25](https://www.sec.gov/Archives/edgar/data/1997350/000110465926120740/tm2628180d1_ex99-ciximg025.jpg). The waterfall explains the midpoint. The table adds low and high scenarios. The high case closes at $26.01 from $25.15. Displayed movements and endpoint subtraction give $0.86, while the printed change is $0.85. Keep the source value and flag the cent for reconciliation. Underlying precision is unknown.
- [Moelis, image 14](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc3img014.jpg). The outlined 4.7% compares half years. Dividing $470m by the adjacent $892m full year implies a spurious 47.3% decline. Keep the period note attached to the bar.
- [Barclays, image 6](https://www.sec.gov/Archives/edgar/data/1653558/000121390026114469/ea030984401_ex99-c2img6.jpg). The latest chart endpoints imply a 1.3x discount. The table reports a 1.9x LTM average discount and 3.6x over five years. Even subtracting the rounded LTM figures gives 1.8x. Keep the interval and the reported statistic with each figure.

## Can a machine check the small text?

We transferred the [prior reading procedure](reading-context.md) to three archived JPEGs. These are new to this procedure and already familiar from the design ledger. Two independent transcriptions matched on 101 cells, including three parenthesized negatives and two missing-value marks. The third page is [Centerview and TD Cowen’s Personalis comparison](https://www.sec.gov/Archives/edgar/data/1527753/000119312526377066/g81410exc6p15g1.jpg). We sampled its last four columns including the median. On Morgan Stanley we used the full scenario grid. On IHS we used all four rate tables.

Resize the source to 816, 1280 and 1920 pixels wide, then enlarge 3× with Lanczos. Use Tesseract PSM 6 on each page and each manually located block. Assign token centers within manually specified cells and join from left to right. The six-read rule accepts a unique plurality of at least three nonempty identical strings. Score exact / wrong / abstained. Known coordinates do not test automatic localization.

| Source | Page at 1280 | Block at 1280 | Six reads | Block at 1280 with format check |
|---|---:|---:|---:|---:|
| Morgan Stanley | 21 / 0 / 0 | 21 / 0 / 0 | 21 / 0 / 0 | 21 / 0 / 0 |
| Personalis | 20 / 4 / 8 | 28 / 4 / 0 | 27 / 3 / 2 | 28 / 0 / 4 |
| IHS | 48 / 0 / 0 | 48 / 0 / 0 | 48 / 0 / 0 | 48 / 0 / 0 |

All three negatives survived. Voting accepted a hyphen and an equals sign for the two dashes and read 81 as 8|. No dropped decimal was accepted in the six-read result. The last column is a post hoc check requiring the expected currency, integer, multiple or percentage pattern. It sends missing marks to review. Applying the same filter before a three-vote minimum gave 96 exact and five abstentions. Lowering the minimum to two gave 98 exact and three abstentions. Neither variant accepted an error here. A valid-looking wrong digit or shifted year can pass all these checks.

With only three books and all reading failures concentrated in one, keep this experimental. Test the simpler single crop against voting on new transactions with numeric substitutions and missing estimates. For generation, judge each secondary layer by the question it lets someone answer. Neither automatic taste scoring nor human preference was measured.

Local reproduction uses ignored files in `corpus/research/raster-check/`. Run `uv run --offline --no-project --with pillow python run.py` then run `score.py`, `filter.py`, `compare.py` and `roles.py` with Python 3. Source hashes use the visual-type manifest. The manual cell grid and second transcription are in `sample.py` and `independent.txt`. The [earlier methods review](visual-type-literature.md) gives the background on lookup tasks.

A second run reproduced the token file byte for byte (SHA-256 `a8d7ebc9e346a428580eff9606ee615245484fcd0c6e8d9a807c3a56515f9fae`).
