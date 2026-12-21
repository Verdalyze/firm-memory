# Operating history, Mister Car Wash

Open-reference experiment on [Centerview’s January 16, 2026 Project Boson materials](https://www.sec.gov/Archives/edgar/data/1853513/000119312526142359/d847314dex99c4.htm), SEC image 5, printed page 4. The generator saw the full local packet, the mapped page, the original images and the summary of the proposal. No proxy assumptions enter this retrospective.

Keep the working directory at `corpus/research/studio/operating`. Verify and transcribe the final WACC image as p18.txt before calling `scripts.operating.prepare()` from the repo root. This book alone has a reviewed missing text layer at the end. The standard extractor still rejects partial inputs. Keep the transcript and original SEC text outside Git.

Copy operating.mjs into the working directory’s build folder with the runtime node_modules link. The logo.jpg crop uses sips -c 23 132 --cropOffset 580 616 on image 5. Supply RUNTIME_NODE_MODULES, RUNTIME_PYTHON, SKILL_DIR for the presentations skill and FINAL_NAME=History. Create a fresh final folder. Check syntax with node --check and run with bundled Node from build. Export final/History.pptx to PDF with LibreOffice, then run `scripts.operating.compare()` from the root.

## Rendering and evidence

- All four charts use native PowerPoint series. Check 50 data points across ten years including the negative 2020 comparable sales rate. The original compresses 2020 and 2021 with axis breaks. A continuous scale preserves sign and relative magnitude. The first three nonzero greenfield labels crossed thin column outlines. Their individual labels now sit above the stack in ochre. Totals, annual rows, those three counts and growth annotations are editable overlays that need manual updates after data changes.
- The initial export silently substituted a serif face. Arial restored the sans-serif title and body. The comparison retains the historical low-resolution footer mark. The interval arrows with native elliptical labels restored the mapping of each growth rate to the last four bars. I kept the horizontal arrow to avoid suggesting a fitted slope. Inspected final PDFs from LibreOffice. No desktop PowerPoint test.
- The text layer misstates the CAGR dates. The visible annotations span 2022–25E. Rounded revenue implies 6.3% versus the printed 6.2%, consistent with endpoint rounding. The printed growth rate is preserved. No missing dollar or percent tokens in the render. Additions cover both image-only growth annotations, the rounded revenue check and the new site-mix percentages.
- Greenfields rose from 65 to 168 while the total grew from 436 to 548. The change in greenfields represents 103 of 112 net additions. These are net stock changes and cannot establish gross openings or the revenue contribution of those sites.
