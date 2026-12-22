# Cross-deal bar extraction under benchmark crossings

Exploratory open-reference check, 22 December 2026. Replayed the [Utz detector](mark-geometry.md) unchanged on the [Priority January Barclays book](https://www.sec.gov/Archives/edgar/data/1653558/000121390026114469/ea030984401ex99-c2.htm), c2 image 22, printed p. 17. Both complete public packets and their original images remain local. No slide generation or blind score. This is a follow-up on one new chart, previously seen by the reviewer. The ten rows, two scales and shifts are paired conditions within that chart.

I first read ten left and exclusive right edges visually on the 1650 × 1275 original. These are independent of the numeric prices, generator and detector output. The same reader specified the ten row centers and shared search interval [364,976). The original Utz algorithm uses a 26-source-pixel strip and counts a hit if both edges fall within three source pixels. Blank the keyed interval plus two source pixels on either side to test mistaken retrieval of nearby ink. As before, this also removes any overlapping marker within that interval. Repeat after Lanczos reduction to 825 × 638. Shift the reviewed center by six source pixels either way to measure brittleness.

| Frozen mask and sampling | Intact hits full / half | False detections full / half | Hits shifted up full / half | Hits shifted down full / half |
|---|---:|---:|---:|---:|
| Saturation center | 10 / 10 | 0 / 0 | 10 / 10 | 10 / 10 |
| Saturation vertical | 10 / 8 | 0 / 1 | 10 / 5 | 10 / 9 |
| Gray-inclusive center | 10 / 10 | 10 / 8 | 10 / 10 | 10 / 10 |
| Gray-inclusive vertical | 10 / 9 | 0 / 2 | 9 / 5 | 10 / 9 |

The gray-inclusive vertical detector worked on 14 of 14 Utz intervals at both sizes. Here it starts the half-size unaffected premium range at x544 instead of x550 in original units. A nearby shaded bid marker joins the cyan bar. It also reports [536,548) and [538,548) around that marker in two empty controls. A thin vertical marker can easily satisfy vertical support. Saturation alone misses eight gray Utz intervals. Neither default transfers cleanly.

## Adaptive follow-up

I then selected the saturation center detector only if every other interval on the chart returned a saturation center candidate. Otherwise use gray-inclusive vertical support. This is an exploratory ensemble tuned on both pages. For the single-removal control, only the query interval is erased. For the all-removed control, erase all intervals before selecting the detector.

The ensemble hit all ten Priority intervals at both sizes and all three offsets, and all fourteen Utz intervals at both centered sizes. Neither chart produced a false detection for single removal. When all bars disappeared, Priority at half size produced 2, 3 and 2 false positives at offsets 0, −6 and +6 respectively. The other all-removed controls were clean. Do not promote this rule. It can also miss a lone gray interval surrounded by saturated bars. A next independent test should mask recurring benchmark lines separately and reserve a mixed-color chart with a single neutral interval. The reviewed grid still supplies location. No autonomous chart recognition or price inference is demonstrated.

Run from the repository root with the mapped original images. The first synthetic test miscounted 11 thumbnail pixels as 12 and was corrected before final verification. All five focused tests passed. Two runs produced identical output, and the 24 frozen comparisons reproduced their pre-ensemble records exactly.

```sh
uv run --offline --no-project --with pillow python -m scripts.prism_marks
PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/test_prism_marks.py tests/test_mark_geometry.py
```
