# When a sharper logo changes the exhibit

This open-reference study reuses the four original SEC books mapped in `scripts/studio_modern_review.py` and the manually sourced PNGs from the [typography pass](../docs/research/2026-12-21-style-replay.md). Run `python -m scripts.markaudit` with the same local inputs and NumPy. The script verifies the mapped filing page hashes. It reads the embedded crops from the five original PowerPoints listed in `TRIALS`, applies the original image width test, and writes a three-page visual review and six score files under the ignored studio/markaudit folder. Keep the local hd manifests with their source URLs and usage limits. A changed candidate set requires a fresh visual review.

I reviewed 33 placements against 32 distinct candidate marks. IHS Towers image 3 has eight placements with MTN twice, AvidXchange image 9 has two, Personalis image 21 has seventeen and Penske image 10 has six. The Forian study contributed no logos. Visual review preceded scoring.

**Recommendation.** Restore two Personalis crops until higher-resolution matching variants are available. Caris lost its blue square and moved the text below the symbol. Abbott changed case, type and color. Review six more for color or stroke differences at the exported size. Keep 25. Some apparent changes may result from compression or antialiasing. The enlarged pairs identify differences, while the slide at actual size determines their importance.

## Retrieval experiment

Composite alpha on white, trim gutters at inverted luminance above 65, fit to a 96 × 40 grid without stretching, and compare normalized ink vectors by cosine similarity. For each crop, rank the whole pool by image alone. The margin is the named candidate's score minus the best other score. The PDF reports the unblurred RGB similarity, while the JSON files include both similarity and margin.

| Method | Correct name ranked first | Misses |
| --- | ---: | --- |
| Grayscale | 28/33 | Abbott, Airtel, Caris, Myriad, Veracyte |
| RGB | 30/33 | Abbott, Caris, Myriad |
| RGB and Gaussian blur of 1, 2 or 3 pixels | 31/33 at each radius | Abbott, Caris |
| RGB and Gaussian blur of 4 pixels | 29/33 | Abbott, Caris, GeneDx, Guardant |

Mild blur reduced sensitivity to detail lost in the filing. Heavy blur removed distinguishing strokes. A simple similarity cutoff would struggle with TPG at 0.476 and Abbott at 0.474. The historical TPG stripes survived only weakly in the crop. At one pixel of blur, Airtel leads by just 0.002. Never substitute the highest-scoring other company. Route weak or unstable matches to review.

This is a small closed-set retrieval check with candidates selected by hand. Both material changes occurred on one page. The blur sweep used the same inputs as the visual review. Neither identity verification on unseen companies nor a production threshold follows from these results. A future test should include several dated variants per issuer and deliberately absent matches.

## Local recovery of the two historical variants

Run `python -m scripts.markaudit_search` from the repo root. Two local SEC accessions mention Caris or Abbott in exhibit HTML. I scanned all 407 JPEG pages from both, including images whose logos were omitted by text extraction. The historical symbols both have a blue horizontal top edge. The search proposes boxes from contiguous blue pixels, ranks by one-pixel blurred RGB similarity, and keeps the best box per image for each query. The original image is a positive control. The ranked contact sheet includes false positives. A blue table cell scored 0.923 on Caris. Inspect the complete wordmark and surrounding margin before cropping.

Two other Personalis exhibits preserved the horizontal layouts. The usable width measured by inverted luminance above 65 rose from 75 to 95 pixels for [Caris, image 12](https://www.sec.gov/Archives/edgar/data/1527753/000119312526377066/d81410dex99c4.htm) and from 81 to 96 for [Abbott, image 41](https://www.sec.gov/Archives/edgar/data/1527753/000119312526377066/d81410dex99c5.htm). Prefer these checked crops to both the smaller originals and the changed website variants. They remain small rasters. This search covers only the two accessions identified by text, and its color heuristic is specific to the symbols reviewed here. The private output folder retains the search ranking, image boxes, hashes and usage notes.

## Check a local landscape export

Use `firm_memory.visual_review.mark_resolution(path, width_px=1920)` to inspect the original generated landscape PowerPoint. It reads the embedded PNG header and computes the ceiling of the frame width times the target pixel width divided by the deck width. The output contains one-based slide and picture indices, native width and height, required width, and whether the frame would enlarge the image. It contains no filenames or company text. The default visual inventory is unchanged.

The same pair of checked historical marks in a landscape test fixture measured 99 × 31 and 100 × 24 pixels with padding. The default layout requested 147 and 192 pixels respectively at 1920 pixels across. Both need a smaller frame or a larger matching source. The original study uses different placement sizes. Inspect each export separately.

This check assumes the generator's ungrouped, uncropped PNGs with their original proportions. It checks horizontal sampling only and does not decode pixels. An enlarged or blurred source can still pass. Use the landscape content check for asset correspondence and review artwork, rights and readability separately.

Run `firm-memory check-visuals deck.pptx --mark-width 1920` for an unedited landscape export. The opt-in check reports available dimensions by picture number, prints a warning and exits 1 for upscaling. It cannot establish image sharpness or historical identity. Unsupported inputs fail inspection.
