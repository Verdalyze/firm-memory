# Which PDF spans describe visible type?

Exploratory replay, 22 December 2026. The [adviser coverage study](boutique-coverage.md) identified a transparent text layer and a rotated page. I compared the displayed image and the extracted spans on Lincoln p. 6, Piper p. 16 and Stifel p. 5. Page numbers start at one. The old screen is in commit 7a3c8d4.

| Original | Pages qualifying before | After | Measured outcome |
|---|---:|---:|---|
| Lincoln facilities services | 8/10 | 0/10 | All 328 spans on p. 6 had zero opacity. The previous 24 pt Calibri Bold heading came from this layer. The visible title has serifs. Leave its exact font unknown. |
| Piper Sandler | 13/30 | 25/30 | Page 16 is rotated 90 degrees. In displayed coordinates the 24 pt Times New Roman Bold title starts at x43.2 on a 792 pt page. At 960 pt width this is 29.1 pt at x52.4. The prior screen selected a 15 pt panel heading and reported 18.2 at x140.5. The body mode changed from 7.3 to 12.1. |
| Stifel | 18/69 | 18/69 | All 69 results were unchanged. Page 5 contains a visible white heading on black but lacks enough native body text to qualify. |

Replaying the [eight-book typography survey](design-editions.md) changed four of 515 pages. DHL pp. 2, 15, 22 and 62 previously registered a 1.6 pt body mode. All four now abstain. The revised total is 420 qualifying pages, with DHL at 62 of 67. Median type measurements for DHL remain unchanged.

Use the displayed page rotation before comparing positions. Count only spans with positive opacity and a fill or stroke flag. This screen still misses outlined and raster lettering. Visible paint instructions can also be occluded or match the background. Check the rendered page before adopting a new style. A qualifying page provides a candidate measurement only.

## Replay

Tested with PyMuPDF 1.26.7. The tests create local in-memory documents and skip when the optional library is unavailable. The same source paths and document provenance appear in the adviser study.

```sh
uv run --no-project --with pymupdf==1.26.7 --with pytest python -m pytest -q tests/test_modern_type_probe.py
uv run --no-project --with pymupdf==1.26.7 python scripts/modern_type_probe.py corpus/research/coverage-boutiques/{lincoln,piper,stifel}.pdf
```
