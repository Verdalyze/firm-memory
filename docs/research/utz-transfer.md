# Two-date valuation ranges on the Utz committee page

Exploratory R08 transfer, one page. The generator saw the reference. Exclude this result from blind scores. The new subject tests an additional layout manually, with no inference about automatic generalization or user preference.

[Citi's July 19, 2026 Project Stellar book](https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxxv.htm) appears in Utz Brands' August 24 Schedule 13E3. The local packet maps all 21 pages and retains the filed wording and original image hashes. Output page 1 maps to image g75151ex16cxxvp12g1.jpg, printed page 12. The June 19 committee heading uses June 18 prices. July 17 supplies the second observation.

## Cross-edition warning

A [later audit](revision-basis.md) found that the July comparison prints $4.50 for the June public-company low. Both June exhibits give $5.20. The local reconstruction follows July. Cite the applicable edition and flag the difference when comparing dates.

## What changed

The first export obscured benchmark rules inside the bars. The second places the price labels immediately above their rules and marks each crossing in white. The shared scale preserves the narrowing DCF range and the identical 52-week intervals. The July transaction price sits just inside the DCF high, with $0.55 of headroom versus $1.40 for June's proposal. Median diamonds identify the analyst revision separately from the change in the low target.

Visual inspection at 1200 × 675 found no clipped endpoints or overlapping text in the second export. Compared with Citi, the bars are thinner, the notes are condensed, and a single label introduces the last three reference rows in place of a vertical band. The source credit replaces the adviser logo. The page uses editable PowerPoint shapes with a fixed scale. Changes to values require regeneration. It has no linked workbook.

The packet review flagged no numeric additions or omissions. This alone would miss numbers swapped between panels. A separate PDF test checks all 28 endpoints, two medians and four benchmark prices by panel, row and horizontal order against a transcription from the image. It does not validate prose or physical bar lengths. Seven tests passed locally including the LibreOffice and Poppler readback.

## Replay from the local public corpus

Use a fresh output directory. Keep exports and the packet outside Git.

```sh
export PYTHONPATH=src:.
src=corpus/edgar/0001193125-26-362085/d75151dex9916cxxv/exhibit.htm
d=$(mktemp -d "$PWD/corpus/research/utz-replay.XXXXXX")
python3 scripts/reference_book.py "$src" 12 > "$d/reference.json"
.venv/bin/python -m scripts.utz_ranges "$d/Utz-ranges-v2.pptx"
soffice -env:UserInstallation=file://"$d/lo" --headless --convert-to pdf --outdir "$d" "$d/Utz-ranges-v2.pptx"
pdftoppm -scale-to 1200 -singlefile -png "$d/Utz-ranges-v2.pdf" "$d/Utz-ranges-v2"
uv run --no-project --with pypdfium2 python scripts/reference_book.py "$src" 12 --packet "$d/reference.json" --review "$d/Utz-ranges-v2.pdf"
.venv/bin/python -m pytest -q tests/test_utz_ranges.py
```
