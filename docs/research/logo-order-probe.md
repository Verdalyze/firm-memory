# Can the same peer columns be used twice?

Exploratory image check, 22 December 2026. **Four fixed orders and three reorders matched the original logos exactly. One reorder required review.** The [local probe](../../scripts/logo_order_probe.py) needs two manually located rows of marks. A match supports a check of category order only. The same marks can move to different horizontal positions, and a title or a company's appearance alone cannot establish which value belongs to it.

## Original pages

Five public images, four issuers, eight within-page comparisons. Filing image order includes covers. The mapping lists the source slots in the order they appear in the destination. Only peer marks enter the comparison. Separate target bars and text labels require their own check.

| Source | Comparison | Observed mapping | Probe |
|---|---|---|---|
| [Moelis, Penske 57](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc7.htm) | Growth panels left to right, and margin panels left to right | 1 2 3 4 in each | Both exact |
| Same image | Growth to margin, left and right separately | 1 3 2 4 in each | Both exact |
| [William Blair, Distribution Solutions 20](https://www.sec.gov/Archives/edgar/data/703604/000119312526377697/d75849dex99cviii.htm) | LTM to forecast EBITDA margin | 1 2 3 4 5 6 7 | Exact |
| Same exhibit, 21 | LTM to forecast valuation multiple | 1 2 3 4 5 6 7 | Exact |
| [PJT, Clearwater 24](https://www.sec.gov/Archives/edgar/data/1866368/000119312526067535/d95008dex99cii.htm) | Revenue to pre-SBC EBITDA multiples | 1 2 6 3 5 4 7 9 10 8 11 | Exact |
| [Solomon, Glow 9](https://www.sec.gov/Archives/edgar/data/912463/000119312525230454/d10665dex99c1.htm) | LTM to estimated EBITDA multiples | 2 1 3 8 7 4 6 5 9 11 10 | Abstained |

On Penske, Ryder remains first and U-Haul last. Herc and United Rentals exchange places in the lower panels despite the same headings and gray bars. Clearwater keeps its group boundaries while changing both internal orders. Distribution Solutions 21 keeps peer order but narrows the lower peer area to accommodate six target bars in place of three. An unchanged order does not authorize copying pixel coordinates. A single shared logo strip, as in [Utz 18](https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxxv.htm), gives no second row for this test. Check the bar centers and amounts against the shared labels separately.

Seven of eight comparisons were exact including abstentions in the denominator. Averaging within each issuer first gives 75%. Leaving out one issuer gives 67–100%. These are selected development pages. Four comparisons reuse a single image. No out-of-sample accuracy or financial verification follows.

## Procedure and challenges

The script loads each complete filing and pins the ordered image digest. Reviewed pixel windows come from the pictures. The code has no company names or bar values as features. Subtract the median background of each crop in RGB, find pixels differing by more than 65 in any channel and abstain below 12 such pixels. Crop to the resulting bounding box, resize to 64 × 24 and compare the normalized pixel vectors by cosine similarity. Require equal row lengths of at least two, reciprocal best matches and a minimum similarity of .75 with a gap of at least .08 over second place in both directions. Reject the entire mapping on any failure. The expected order is used only for scoring.

- **Controls.** The first row on each page matched itself and a swap of the first two slots. All 20 tests with one blank, deleted, repeated or unrelated mark abstained. Reversing the original comparisons gave the inverse permutations or the same abstention.
- **Crop sensitivity.** Move destination windows only. At horizontal shifts of −4, −2, +2 and +4 pixels, exact recoveries were 5, 7, 6 and 5 out of eight. At −2 and +2 vertical pixels the counts were 6 and 7. At 75% and 50% destination crop size they were 6 and 5. The remaining cases abstained.
- **Transfer.** The same seven companies move between Distribution Solutions images 20 and 21. None of the four cross-page combinations returned an order. A failed match cannot establish that a company disappeared.
- **Footnote interference.** The note beside Hugo Boss enters the fourth slot on Glow. After inspecting the failure, trimming the left edge of just that slot on both rows by four through seven pixels recovered the complete order. One through three or eight pixels still abstained. This is an exploratory repair. Retain the original abstention and keep the note on the exhibit.

Run `uv run --offline --no-project --with pillow,numpy python scripts/logo_order_probe.py` from the checkout with the local EDGAR archive. Python 3.13.14, Pillow 13.0.0, NumPy 2.5.5. Two identical reports, SHA-256 `7fcb5038d9e3433b2475d3614b7cbaee4963a6e47b0cabfc61181ab4e0303307`. In-memory crops only. No model calls, exported marks, slide edits or production changes.

Public method search, 22 December 2026, “Lowe 2004 distinctive image features scale invariant keypoints nearest neighbor ratio test matching”. [Lowe's journal paper](https://www.cs.ubc.ca/~lowe/papers/ijcv04.pdf) motivates checking the runner-up for ambiguous matches. The pixel descriptor, absolute similarity gap and thresholds here are local choices. No SIFT results or secondary tutorials entered the comparison.
