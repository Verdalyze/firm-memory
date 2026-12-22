# What can carry over between peer charts?

Exploratory open-reference development, 22 December 2026. Three manually mapped public examples. The analyst saw the reference images and supplied the evidence and chart order. All examples are local native PowerPoint shapes, labels and pictures exported through LibreOffice. They have no Excel data links. No blind score or preference inference follows from these examples.

## What changed on the page

| Original | Failure in the first export or input | Revision and observed result |
|---|---|---|
| [CoolCo, Evercore, printed 22](https://www.sec.gov/Archives/edgar/data/1944057/000114036125040576/ny20057455x1_exc8.htm) | The archived text missed all twelve chart multiples. A fixed logo height left the large peer marks too small. | The paired periods and single NAV multiple share group centers. Separate heights leave room for captions. All twelve multiples matched the reviewed image. |
| [Distribution Solutions, William Blair, 20](https://www.sec.gov/Archives/edgar/data/703604/000119312526377697/d75849dex99cviii.htm) | The second row has an extra management or consensus case. Packing each row separately shifted columns. | Reserve both subject slots and one gutter on both rows. At 1,320 px the maximum center shift fell from 92.27 to 3.41 px. All 17 percentages and both medians matched. |
| [Penske, Moelis, exhibit 7, 56](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc7.htm) | Individually normalized growth panels made different maxima look equal. Two peers change places in the margin panels. | Link growth scales explicitly. Order the IDs separately per panel. The third export preserved 20 signed percentages and 16 peer placements. |

[First two measurements](peer-visual-audit.md) and [Penske geometry](pts-audit.md) use the original images. For William Blair, a fourth attempt placed note markers at each actual picture edge, yet still omitted the small MSC tagline. The fifth restored the complete source crop including the embedded marker. I inspected both rows and reran the numeric audit on william5. Maximum center shift remained 3.41 px. The tiny raster marker cannot be edited separately. Never carry that crop into a document with a different note number. [The logo order test](logo-transfer.md) had passed the shortened mark.

## A same-title revision

[Penske exhibit 9](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc9.htm), image 057, also printed 56, changes four projected growth rates and three entries in each margin panel. The later filing removes the preliminary stamp and adds management approval on October 10, market data on October 9, and a limitation about revised gross revenue. The August projections date in the caveat must survive. The second source visually scales projected growth differently. The replay deliberately retains the common growth axis to allow direct magnitude comparison.

Rebuilt the later page with the same layout and separately inspected its export. With the later page as the expected target, these are counts of flagged files. Each manipulation produced a new PPTX and PDF.

| Input | Files | PDF text and position | PPTX picture order | Either |
|---|---:|---:|---:|---:|
| Correct later page | 1 | 0 | 0 | 0 |
| Restore one earlier percentage | 10 | 10 | 0 | 10 |
| Omit qualification, change market date or retain draft stamp | 3 | 3 | 0 | 3 |
| Swap both companies and values in one margin panel | 1 | 1 | 1 | 1 |
| Exchange only the two image assets | 1 | 0 | 1 | 1 |
| Entire earlier version | 1 | 1 | 0 | 1 |

The first run contained 16 files and tested text only. The next added the artwork swap. Comparing raw PNGs generated 17 picture alarms, including the clean file, because the exporter removes ancillary metadata. Comparing against the same approved, sanitized PNGs resolved this. Repeated the complete 17-file run after the fix. These are deliberately constructed cases from a single page pair. The text check relies on exact wording and fixed quadrants. The picture check reads slide relationships in spatial order. It cannot prove source asset identity if the approved directory is itself mislabeled, detect small translations within a slot or verify bar height. Keep independent visual review.

## Local replay

From the checkout with reviewed inputs in the ignored working directory, choose unused filenames and a new revision folder. Source images, data packets, exports and company marks stay outside Git.

```sh
export PYTHONPATH=src:.
d=corpus/research/export-check
.venv/bin/python scripts/peer_columns.py "$d/cool.json" "$d/logos" "$d/cool-replay.pptx"
.venv/bin/python scripts/peer_columns.py "$d/wfull.json" "$d/wlogos3" "$d/william-replay.pptx"
.venv/bin/python scripts/signed_peer_grid.py "$d/psecond.json" "$d/plogos" "$d/pts-replay.pptx"
.venv/bin/python -m scripts.peer_revision "$d" revision-replay
uv run --offline --no-project --with pillow,numpy,scipy python scripts/peer_visual_audit.py william5 cool2
uv run --offline --no-project --with pillow,numpy,scipy python scripts/pts_audit.py
```

For a new deal, reuse the spacing and group rules only after checking the analyst's intended comparison. Keep source vintage, company identity, series, chart order, qualifications and approved artwork separately reviewable. The current renderer requires those inputs. Independent selection of a design from a new brief remains untested here.
