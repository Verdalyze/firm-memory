# A workbook can be right while the plot is wrong

23 December 2026. Exploratory export audit, triggered during [AN02](protocols/AN02.md). These are development renderings. No reader exposures or changes to historical results. The observed behavior is specific to LibreOffice 26.8.1.1 on this workstation. Microsoft PowerPoint was not tested.

## What failed

1. A generated transaction chart with 16 deals used two empty slots to separate three groups. The PowerPoint writer converted nulls to literal NaN points. The exported PDF displayed two zero labels and connected both median lines to zero. Preflight now rejects numeric infinity and NaN in a numeric cache or literal series even when an embedded workbook is unavailable. Rebuild with genuine blank cells, preserve later indexes, omit the corresponding plot points and request gaps. The new PDF has 16 bars, no zero labels and two bounded lines. Sparse ranges still require inspection.
2. On a scatterplot with 11 actual observations, two median guides of length four and three vanished when drawn first. Drawing the observations first restored the labels, yet the lines bent across unrelated observations. Both cases had the correct underlying source coordinates.
3. An earlier 20-page illustrative battery study had three scatter series of lengths 332, 30 and six. The PDF drew 31 loss points and returned the diagonal to the origin. The extra observation was at exactly zero on both axes. Workbook and calculation inputs remained correct.

## Controlled changes

For the two medians, compare series order, straight guide setting and default versus explicit gap handling. Two straightness settings per cell. Change no economic observation. Inspect the PDF coordinates, not just label text.

| Order | Blanks | Correct guides | Observed failure |
| --- | --- | ---: | --- |
| Guides first | Implicit | 0/2 | Both absent |
| Guides first | Gap | 0/2 | Both absent |
| Observations first | Implicit | 0/2 | Both bent |
| Observations first | Gap | 2/2 | None observed |

An earlier eight-variant order, dash and marker sweep also separated absent from bent guides but never yielded the intended geometry. In a separate eight-variant sweep, equalizing the number of coordinates on each straight reference line preserved both guides in 4/4 runs. The four unequal-length counterparts failed. Interpolation here concerns a mathematically constant rule only. Never add synthetic observations to a real series to equalize lengths.

For the battery case, hold the source series and order fixed. The two smoothing choices with implicit or zero handling each produced 363 points, four of four. Explicit gap or span produced 362, four of four. Span can connect observations across gaps. Use gap for this case. An explicit straight line retained all six intended vertices without the extra segment.

Re-exported the study. An independent script in the local study matched all 362 daily source pairs to the chart caches and embedded worksheet. It inferred the chart rectangle from printed grid coordinates, transformed the underlying data and solved a one-to-one minimum-distance assignment to PDF marker centers by series. Maximum distance was 0.053 pt rounded upward. All six guide endpoints or interior vertices matched within 0.047 pt. The other 19 rendered pages were pixel-identical at one pixel per point. The released PPTX retains full category caches. The local PDF conversion copy retains numerical points while thinning tick text on five separate crowded axes. Do not use that copy as the source workbook check.

## Automatic checks and limits

- The [delivery preflight](../preflight.md) reports a nonfinite point as an error. A local replay of 4,435 pre-existing files yielded 4,214 distinct package digests. Only 153 contained visible chart instances, 2,130 charts in total. No hits for this specific defect. This does not estimate sensitivity or general false-positive rates.
- Mixed-length scatter series with implicit zeros or a shorter leading series receive review. This preserves the separate count of comparable workbook sources. An intended zero can be legitimate. No existing deck is edited automatically.
- Missing rich-text data-label tokens receive a separate review after normal slide text has consumed its own words. Four tokens were missing on the failed median plot, none on the repaired version. A second replay of 96 distinct archived PPTX and PDF byte pairs covered 1,197 chart instances and 833 custom labels on 286 pages. Only 28 pairs had manual label text. Two page alerts included a missing chart caption and a pair of hyphenated words in an early version. Both warrant visual inspection for different reasons. There were 25 scatter warnings, including repeated drafts. This is a diagnostic replay, not 96 independent designs or a validation of every mark.

Local reproduction records in `annotation-02/` include `replay.py`, `label_check.py`, `scatter_guide.py`, `scatter_straight.py`, `scatter_matched.py` and `gaps.py`. The first checks the earlier archive, so rerunning after adding new decks changes its inventory. `dispatch-01/spot_check.py` verifies the two preserved battery exports. Static regression cases in `tests/test_chart_integrity.py` use manufactured Office packages and do not require proprietary sources. Retain all study images and prompts outside Git.
