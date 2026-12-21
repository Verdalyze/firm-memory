# When a pipeline template loses the analysis

The [CoolCo charter schedule](https://www.sec.gov/Archives/edgar/data/1944057/000114036125040576/ny20057455x1_exc3.htm) is a contract coverage exhibit. It has one row per physical asset. A vessel may serve a firm charter, then an optional extension, then have open time. Those intervals belong on one timeline. A stage funnel would count the same ship repeatedly and imply unsupported conversion probabilities. No pipeline command was used.

The source reports 2.5 years firm and 4.7 years including options as of June 30, 2025. The difference of 2.2 years is conditional. It cannot be counted as committed revenue. This comparison also clarified the duration label on the [fleet exhibit](2026-12-21-visual-asset-fleet.md). For a CRM snapshot, use stage counts and weighted amounts only if opportunity membership is mutually exclusive. For asset coverage, retain the full sequences and separate the terms. For renewal decisions, require actual expiry dates and notice windows.

## Local reference study

The print parser declined this filing because the HTML transcription did not establish complete page boundaries. The study uses the exhibit image order, hashes all seven source images and the HTML, and attaches the seven existing local readings. The first image supplied visible table values, period colors, masking and schedule boundaries. The date axis begins with a half year. Preserving that narrower column matters.

We sampled the middle of each vessel row across the entire time axis, matched three reference colors, ignored grid separators and checked the order of the runs. We drew 29 editable intervals and a 13-row native PowerPoint table. The first export aligned the values too high. Setting vertical alignment on the table cells corrected it. At source raster resolution all 29 extracted color runs matched the rerender using the same detector. A separate visual check compared the pages. The image geometry is approximate. Do not infer exact expiry dates or contractual durations from pixel boundaries.

All 17 masked table entries remain empty beneath their black rectangles. We standardized the mask dimensions and preserved the already redacted note block as a cropped image. The issuer logo also comes from the original. Attribution replaces adviser branding and the confidentiality stamp. Editing a row does not automatically move its interval shapes or redaction marks.

## Reproduction

Run in a private local checkout with the public archive and its prior readings, python-pptx, NumPy, Pillow, ReportLab, pypdf, LibreOffice and Poppler. The scripts create a local packet, PowerPoint and comparison PDF and check the native cells, table redactions and visible schedule.

```sh
d=corpus/research/studio/coverage
python -m scripts.coverage_transfer
soffice -env:UserInstallation=file:///tmp/coverage-$$ --headless --convert-to pdf --outdir "$d" "$d/Coverage.pptx"
python -m scripts.coverage_transfer_verify
python -m pytest -q scripts/coverage_transfer_test.py
```
