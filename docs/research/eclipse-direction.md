# The same ink coverage can hide different table geometry

Exploratory review, 22 December 2026. One transaction, one management forecast, [William Blair p. 14](https://www.sec.gov/Archives/edgar/data/703604/000119312526377697/d75849dex99cviii.htm). This is development data. The initial author received the extracted schedule and general design examples. Row order was available. The original image and title were withheld from that author. Reviewers had the book. All subsequent changes were informed by the original and must stay separate from first attempts.

## Where the visual weight comes from

The first export has two conspicuous horizontal bands. The lower band touches the analyst heading. The revised PDF moves the explanation above the table, uses lighter totals, changes the type and switches to rules. These changes occurred together. The analyst explanation adds the cash flow rebound and correctly treats the contribution as **less investment**. The [independent arithmetic check](../../scripts/eclipse_cash.py) distinguishes a favorable change in outflow from an actual inflow.

| Page | Dark body area | Of which dark scanlines contribute | Interior only | Dark scanlines |
|---|---:|---:|---:|---:|
| Original | 3.94% | 0.67 pp | 4.27% | 3 |
| First export | 14.19% | 8.34 pp | 3.67% | 33 |
| Reviewer revision | 3.69% | 0.00 pp | 3.02% | 0 |

Poppler 26.11.0, `pdftoppm -singlefile -scale-to 1640 -png` on the PDFs. For both PNGs and the original JPEG, Pillow 13 grayscale L then Lanczos to 820 × 461. Count pixels below 160 across full width at y in [40,405), with [112,337) as an interior check. A dark scanline has more than 656 dark pixels. Its contribution uses the entire body denominator. This fixed crop includes different semantic content in each layout. It differs from the [source audit's RGB method](eclipse-template.md).

About three quarters of the first export's excess dark area falls on nearly solid lines. Lowering the threshold to 100 or raising it to 200 still puts the first export highest at 10.97% and 15.96% respectively. At 200 the revision actually overtakes the original, 5.51% versus 5.40%. A single darkness score would be a poor reason to shrink all text.

## Follow-up on period labels and strokes

We held the reviewer's revision fixed (local PDF SHA-256 `618c1d974ddfe3c680fce95c377d6a07bb65463f52e720d08169f81a57fdeb96`). The grouping package adds three group labels, puts the growth period above its figures and centers numeric cells. The rule change increases stroke width from 0.6 to 1.1 pt. The four cells include the existing control. The specialist then tried three adaptive grid variants. All seven PDFs rendered and were measured. For placement, take the seven revenue centers including CAGR from Poppler `pdftotext -bbox`, scale by 820/960, and compare with the [independently measured grid](eclipse-template.md). Each cell contributes one absolute horizontal error.

| Local arm | Mean displacement, px | Dark area | Dark scanlines |
|---|---:|---:|---:|
| base | 53.22 | 3.69% | 0 |
| group | 35.31 | 3.83% | 0 |
| rule | 53.22 | 4.15% | 2 |
| both | 35.31 | 4.29% | 2 |
| grid | 1.45 | 4.05% | 1 |
| grid2 | 1.45 | 4.05% | 1 |
| grid3 | 1.45 | 4.29% | 2 |

The width change did more for placement than centering alone. The first narrower grid left group labels behind. Correcting the headers in grid2 still left four labels wrapping. In grid3 the label column remains 170 pt instead of 245, annual columns 103 instead of 93 and growth 108 instead of 93. Reducing left insets to 2 pt on totals and 7 pt on details, right to 1 pt, removed the wraps. The stronger rules land at y 285 and 356, still too high against y 314 and 383. Added explanatory prose and omitted bank branding keep this a distinct analytical reconstruction. No preference judgment was collected.

Keep grid3 for inspection. Do not promote absolute widths. The next test should retrieve **column anchors and padding together** with their source. On fresh transactions, cross measured anchors and measured insets while holding wording, font and period groups fixed. Measure per-deal displacement and reject any new clipping, unintended wraps, wrong period assignments or detached headers. Include a longer label and an extra projection year to expose brittle geometry. Freeze a new protocol before any decision run.
