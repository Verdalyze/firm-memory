# A numeric run did not select among analytical pages

23 December 2026. [CO03 design](protocols/CO03.md) and [sealed reading inputs](protocols/CO03-inputs.md). Original US transaction books. Keep separate from the [CO02 development replay](comparison-inputs.md).

Two books filed in 2026 were written in 2025. The only eligible book was [BofA's January 2026 Mister Car Wash exhibit](https://www.sec.gov/Archives/edgar/data/1853513/000119312526142359/d847314dex99c7.htm). All eight sampled pages had text. The warning sent every analytical page to the image, saving two images on the contents and a divider.

| Route applied to the first response pairs | Accepted by both readers | Image requests | Gains / losses vs empty fallback |
| --- | ---: | ---: | ---: |
| Filing text | 8 / 8 | 0 | 0 / 0 |
| Image if empty | 8 / 8 | 0 | 0 / 0 |
| Image if empty or eight consecutive numeric tokens | 8 / 8 | 6 | 0 / 0 |
| Always image | 8 / 8 | 8 | 0 / 0 |

Sixteen fresh reader contexts gave first responses without retries. Two independent grading pools reviewed the same anonymized answers in opposite orders. Four contexts per pool, four distinct questions per context. Both graders accepted all 16 first responses, including both partial transcriptions. No abstentions, unsupported precision or material comparison errors were coded. Each policy uses a subset of the same responses. No timing, cost or human preference estimate. The one-book delta is zero. Omitting it leaves no observation. There is no evidence here for adopting the numeric run rule, equivalence, or omitting the original image.

## Audit after scoring

All 56 text anchors were present. On image 3 the text response mentioned risk warnings present only in the white half-point HTML layer. The contents question passed the frozen rubric, which did not test that a reader could see each additional statement. On image 12 readers distinguished the reported variance from subtraction of independently rounded figures. On image 16 the text reader qualified a peer assignment and used two numeric rows for support. The image retained identifying marks that the text lost. These are distinct source risks even with complete comparison scores.

Separate visible attribution from arithmetic accuracy on the next study. Show intact controls as well as hidden draft language, changed labels and plausible row swaps. Preserve original text and order locally. Require the displayed evidence for every released claim.

Recheck with `python3 -B check-results.py` in local `corpus/research/conditions-03/`. Answer receipt `e9a3fd546ca0335ce8b0a8771712d23ec37ba853006ac641e66b04933ff397dc`, grading receipt `5ab6488de8f9bc91620c2e8958927f11471e4856457e4087d53fdf171a41d922`, joint results `f88fc1c70c2b9c1663cf598d02805d51d4552d488a7331cd5fabad3e3e5238a3`.
