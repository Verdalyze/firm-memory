# SVG text collisions in the archived HTML pages

An exploratory extension to the [layout audit](../2026-12-21-layout-audit.md) measured text on **all 216 pages** where the original DOM screen found no lines. Six pages raised seven text-pair warnings. Visual review showed three clear collisions, one obscured axis tick, one crowded label and one ambiguous superscript. The warnings are review candidates. A clean result cannot certify a page.

## Coverage and method

The frozen local spacing inventory has 487 historical HTML renders. The 216 previously unmeasured pages represent 49 task IDs from 18 accessions, including repeated versions. They contain 16,626 SVG text elements. Six are empty and the detector measured 16,620 labels. No oblique segments were skipped in this archive. No provider was called. No candidate changed.

At each archived PNG viewport, the local Chrome audit measures individual text nodes in sandboxed static frames. It keeps the browser's transformed rectangles, including right-angle rotations, and compares nodes belonging to different SVG text elements. Separate rectangles for each tspan prevent whitespace between lines becoming an apparent collision. The screen skips hidden labels, non-axis-aligned transformations, character rotations and text paths. Matching labels whose rectangle edges agree to within one pixel are treated as duplicate painting. Shifted duplicates remain eligible.

A candidate pair must intersect by at least four CSS pixels in each dimension and at least 25% of the smaller rectangle's area, the existing H26 threshold. Each text-element pair counts once. This screen tests rectangles, without identifying the painted contours of individual glyphs. It misses collisions inside one text element, text versus rules or chart marks, cropping, and overlap between HTML and SVG layers. Masks and later overpainting can alter what the reader sees.

## Visual check against archived renders

The zero-based positions below index the filtered inventory in its original order. All six warnings and the first unflagged rotated example were inspected. This is a targeted sample with no estimate of missed errors.

| Position | Exhibit | Visible finding |
|---:|---|---|
| 2 | Surgery Partners, discounted cash flow | The terminal-value phrase and tax-savings label print on top of one another. |
| 84 | Select Medical, valuation summary | The undisturbed-price annotation covers the $12 tick. Its halo masks the tick, so the label remains readable. |
| 141 | Tile Shop, valuation summary | Two shifted 25th-percentile headings collide. A separate duplicate Low heading remains visible outside the warning. |
| 144 | Golden Entertainment, valuation summary | The $30 consideration label crosses both the $28 and $32 ticks, accounting for two warnings. |
| 173 | Bumble, valuation summary | Discounted and Cash Flow are crowded on adjacent lines. The rows nearly touch. |
| 193 | FONAR, valuation summary | The superscript is beside the heading. Bounding boxes intersect, but a material reading problem is uncertain. |
| 126 | Surgery Partners, valuation summary | No warning. Rotated section labels sit separately from the valuation methods. |

For the next design test, reserve a separate annotation row at the axis and measure the width available to left and right text in the same cell. Include shifted duplicate table headers as a negative case for a naive same-string suppression rule. Keep clean superscripts and intentional painted outlines in the controls.

## Offline reproduction

From the checkout with Pillow, local Chrome and the archive present, run these commands. The first command rebuilds the spacing inventory if needed. The SVG audit writes only local measurements to corpus/research/exchange/svg.json. Use the Chrome binary recorded by the existing layout audit or set CHROME to a local path.

```sh
python -m scripts.exchange_spacing
python -m unittest tests/test_exchange_svg.py
python -m scripts.exchange_svg
```

The nine synthetic cases include a direct collision, separated words, coincident overpainting, clear and conflicting multiline tspans, clear and conflicting quarter turns, a transparent group and an excluded oblique label. The test skips when Pillow or local Chrome is missing.
