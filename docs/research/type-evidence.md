# When two heading extractors disagree

Exploratory local replay, 22 December 2026. All originals were available. I reviewed the top of each rendered page against its proposed heading location. Success means finding the visible heading start. This says nothing about banker preference or the exact font of raster text.

## Development pages

Use [R01–R14 in ledger order](layout-examples.md), 14 pages across ten public 2026 PDFs. These repeated observations share publishers and templates. The [native span probe](type-visibility.md) estimates the face and size of painted PDF text. The existing raster extractor searches horizontal ink runs. I compared both at 960 units wide. Estimated native cap top uses baseline minus 0.716 em. Flag disagreement if either coordinate differs by more than 1.5% of the corresponding page dimension. This tolerance is exploratory.

| Observations | Pages | Visible outcome |
|---|---|---|
| Both aligned | R01, R08, R09, R11, R13 | Correct heading start |
| Conflicting | R02, R06, R07, R10 | Raster found a table label, a navigation ribbon twice and a metric label. Native found the heading. |
| Native only | R03, R05 | Correct, including the rotated page |
| Raster only | R04, R12, R14 | Correct geometry. No face or point-size evidence |

Raster alone found eight correct starts, four wrong and two missing. Native alone found eleven correct starts and three missing. Prioritizing native and allowing reviewed geometry in the remaining three covered all 14 starts. The four conflicts demonstrate why accepting color from one detector and size from another can assign the color of a navigation ribbon to a title. Across the ten entries with recorded nominal size, native size converted to source points matched within 0.1 pt. The comparison shares the source PDFs with the ledger and cannot independently establish font identity.

## Check against actual deals

Used both mapped targets in each of the [six transaction packets](layout-transfer-audit.md), verifying each image hash. Displayed each source at 960 units wide and marked the estimated start on the source. No native text was supplied. Greenfire, Priority, Accelerant, IHS and Select Medical each returned two correct heading starts. Both Distribution Solutions pages returned x=0, the start of the dark wedge. The heading begins around 4% across. Agreement across pages alone would reinforce this mistake.

After seeing this failure I excluded edge-touching ink from the candidate. The revised result is ten geometry candidates and two abstentions across the same twelve pages. Genuine flush-left titles may also be excluded. This was a development correction and needs testing on different issuers.

## Agent use

Keep source page and document identity alongside the observation. Only the candidate field is eligible for review. The raw ink field exists for diagnosis. Review conflicting or ink-only findings before reuse. Abstentions cannot erase a previously approved preference. A face can be unknown even when a margin is known. Repeated slides from the same master should count as one source of evidence. This helper stays separate from automatic style adoption and preserves the original profile output.

Replay locally on macOS with the ledger PDFs and six source packets present. The commands require the existing raster decoder and sips.

```sh
export PYTHONPATH=src:.
uv run --no-project --with pymupdf==1.26.7 python -m scripts.type_evidence
uv run --no-project --with pymupdf==1.26.7 --with pytest python -m pytest -q tests/test_type_evidence.py tests/test_modern_type_probe.py
```
