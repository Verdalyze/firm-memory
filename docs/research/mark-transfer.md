# What survived the Utz layout change?

22 December 2026. Exploratory transfer of the [frozen pixel detector](mark-geometry.md) at 51e62ea to the [independently rendered Citi comparison](utz-transfer.md) at 9c4ccaf. One deal, two renderings of the same seven paired intervals. The earlier generator and the reviewer had access to the original. This measures extraction on a changed layout, without a blind score or a cross-deal claim.

**Reusing the original grid found zero of 14 intervals.** Both pages were 1200 × 675. The narrower bars and 18–27 pixel vertical displacement meant the original sampling strips missed the required support. Changing only row locations restored all 14 with the gray-inclusive vertical detector. Reusing aspect ratio alone as evidence that a template fits would silently lose a full page of marks.

## Frozen detector and reviewed row positions

The v2 PNG in corpus/research/utz-transfer has SHA-256 `423e98d606d05992933ae595f990250e774f6731f7f99e2df49fc95d56f49b29`. Before pixel analysis I read these target positions visually. Pixel ranges exclude the right edge. The same reviewer picked row centers and read endpoints.

| y | Earlier panel | Later panel |
|---:|---|---|
|192|308–372|577–638|
|255|259–323|538–590|
|317|213–272|507–554|
|380|296–339|571–614|
|442|280–300|559–580|
|505|246–360|522–636|
|567|271–364|540–640|

Run the measurement loop from scripts/mark_geometry.py with the v2 PNG converted to RGB and these paired intervals as scoring key. Compare the original y formula with the reviewed y divided by scale using integer division. Keep both x windows, masks, gap bridging, strip heights, Pillow 13.0.0 Lanczos thumbnail, three-pixel tolerance and blanked-span negative controls fixed. Two executions produced identical per-bar errors. All four methods abstained on all 14 bars with the original y formula at both scales. With reviewed y, counts below are full size / half size, out of 14 per view.

| Mask and sampling | Correct | Abstentions | Wrong span | False hits after blanking |
|---|---:|---:|---:|---:|
| Saturated center | 4 / 6 | 6 / 8 | 4 / 0 | 0 / 0 |
| Saturated vertical | 6 / 6 | 8 / 8 | 0 / 0 | 0 / 0 |
| Gray-inclusive center | 6 / 10 | 0 / 0 | 8 / 4 | 6 / 5 |
| Gray-inclusive vertical | 14 / 14 | 0 / 0 | 0 / 0 | 0 / 0 |

Centerline errors concentrated at white benchmark crossings and median marks. With gray-inclusive center sampling, the full-size misses were both panels of rows 1, 3, 6 and 7. The thumbnail misses were rows 6 and 7. Vertical sampling with gap bridging reduced worst edge error to one pixel at both sizes.

## Adaptive follow-up

After seeing the misses I searched a bounded family of grids with the frozen gray-inclusive vertical detector. For each integer origin from 178 through 242 and pitch from 60 through 67, count nonempty detections at seven equally spaced rows across both panels. Maximize the tuple below using unscaled positions, dividing each row center by scale with floor division before sampling.

```python
(count, -abs(pitch - 64), -abs(origin - 210), origin, pitch)
```

The original retained (210, 64) at both scales. The replay selected (189, 64) and (191, 64) respectively. Scoring the selected grids recovered 14/14 per view with maximum edge error of one pixel. Blanking the bars **after** selecting these grids produced zero false hits. This does not test re-selection on a blank or distractor page. The search can favor unrelated marks and the fitted origins differ from actual centers. Only the horizontal endpoints were validated.

For agent memory, retain the paired-column relationship, expected row count and pitch as a starting point. Re-estimate locations on each new page. Save the fitted position with that page’s evidence and keep the original template intact. Require a separate date, label and value check before trusting an apparent match. Test distractor pages and a different transaction before considering a default.
