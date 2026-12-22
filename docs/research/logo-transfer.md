# Logo order after PDF export

Exploratory audit, 22 December 2026. Both exported pages preserved peer order in all six comparisons with the original SEC images. **The order check accepted an incomplete mark.** In both rows of william3 the red MSC letters remain beside note (1), but the original divider and small three-line wording are absent. Review that crop separately before reuse. The test does not establish fidelity of the logo, the source notes, or the numbers over each mark.

| Export and mapped image | Rows | Peer placements | Intact orders recovered | Deliberate swaps identified |
|---|---:|---:|---:|---:|
| pts2, [Penske image 57](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc7.htm) | 4 | 16 | 4/4 | 4/4 |
| william3, [Distribution Solutions image 20](https://www.sec.gov/Archives/edgar/data/703604/000119312526377697/d75849dex99cviii.htm) | 2 | 14 | 2/2 | 2/2 |

Each export row was compared to its own original using the unchanged [logo matcher](logo-order-probe.md), including its .75 similarity and .08 margin thresholds. The source pages were already used during development. The primary comparison used a 1,320-pixel PDF rendering. Repeating at 960 and 1,920 pixels gave the same counts, with no abstentions. These are repeated views of two pages. No independent holdout or preference evidence.

On the Penske page the original reverses Herc and United Rentals between the two growth and two margin panels. The export preserves that reversal. In each negative control the second and third peer marks changed places in an in-memory copy of the rendered page. The bars and values stayed fixed. The matcher returned the exact permutation in each case, including Grainger and Hillman on the William Blair rows. Removing the red MSC mark while leaving its note caused abstention on both rows at all three sizes. A separate first check swapping the cropped inputs gave identical 1,320-pixel results.

## Replay

Use the manually reviewed windows below on the existing local PDFs. Coordinates scale from the primary raster and slots are compared left to right. Python 3.13.14, Pillow 13.0.0, NumPy 2.5.5 and Poppler 26.11.0. No files written by the replay. SHA-256 for pts2.pdf was `b5743471782fa2526764b9227bcd91d22d086f65fba7255c5dcef480f479e3d5` and william3.pdf was `22389da7e6860c827cd06b65125065771e65e1e5d5a543f6a4660b1747dade9f`.

```sh
PYTHONPATH=scripts uv run --offline --no-project --with pillow,numpy python - <<'PY'
from io import BytesIO
from subprocess import check_output
from logo_order_probe import Image, classify, load

for name, key, centers, bands, w in [
    ("pts2", "Penske", [267,433,516,599], [(514,550),(900,935)], 40),
    ("william3", "DSG20", [126,247,367,487,608,728,849], [(382,419),(627,664)], 59)
]:
    pdf = f"corpus/research/export-check/{name}.pdf"
    for width in (1320, 960, 1920):
        data = check_output(["pdftoppm","-singlefile","-scale-to",str(width),"-png",pdf])
        im = Image.open(BytesIO(data))
        for i, source in enumerate(load(key)):
            top, bottom = bands[i//2 if key=="Penske" else i]
            shift = 622 if key=="Penske" and i%2 else 0
            xs = [round((x+shift)*width/1320) for x in centers]
            r = round(w*width/1320)
            boxes = [(x-r,round(top*width/1320),x+r,round(bottom*width/1320)) for x in xs]
            changed = im.copy()
            changed.paste(im.crop(boxes[1]), boxes[2])
            changed.paste(im.crop(boxes[2]), boxes[1])
            for page in (im, changed):
                print(name, width, i, classify(source, [page.crop(b) for b in boxes]))
            if key == "DSG20":
                missing = im.copy()
                x0, y0, _, y1 = boxes[4]
                missing.paste("white", (x0, y0, round(643*width/1320), y1))
                assert classify(source, [missing.crop(b) for b in boxes]) is None
PY
```
