# Operating history, Mister Car Wash

Open-reference experiment on [Centerview’s January 16, 2026 Project Boson materials](https://www.sec.gov/Archives/edgar/data/1853513/000119312526142359/d847314dex99c4.htm), SEC image 5, printed page 4. The generator saw the full local packet, the mapped page, the original images and the summary of the proposal. No proxy assumptions enter this retrospective.

Keep the working directory at `corpus/research/studio/operating`. Verify and transcribe the final WACC image as p18.txt before calling `scripts.operating.prepare()` from the repo root. This book alone has a reviewed missing text layer at the end. The standard extractor still rejects partial inputs. Keep the transcript and original SEC text outside Git.

Copy operating.mjs into the working directory’s build folder with the runtime node_modules link. The logo.jpg crop uses sips -c 23 132 --cropOffset 580 616 on image 5. Supply RUNTIME_NODE_MODULES, RUNTIME_PYTHON, SKILL_DIR for the presentations skill and FINAL_NAME=History. Create a fresh final folder. Check syntax with node --check and run with bundled Node from build. Export final/History.pptx to PDF with LibreOffice, then run `scripts.operating.compare()` from the root.

## Rendering and evidence

- All four charts use native PowerPoint series. Check 50 data points across ten years including the negative 2020 comparable sales rate. The original compresses 2020 and 2021 with axis breaks. A continuous scale preserves sign and relative magnitude. The first three nonzero greenfield labels crossed thin column outlines. Their individual labels now sit above the stack in ochre. Totals, annual rows, those three counts and growth annotations are editable overlays that need manual updates after data changes.
- The initial export silently substituted a serif face. Arial restored the sans-serif title and body. The comparison retains the historical low-resolution footer mark. The interval arrows with native elliptical labels restored the mapping of each growth rate to the last four bars. I kept the horizontal arrow to avoid suggesting a fitted slope. Inspected final PDFs from LibreOffice. No desktop PowerPoint test.
- The text layer misstates the CAGR dates. The visible annotations span 2022–25E. Rounded revenue implies 6.3% versus the printed 6.2%, consistent with endpoint rounding. The printed growth rate is preserved. No missing dollar or percent tokens in the render. Additions cover both image-only growth annotations, the rounded revenue check and the new site-mix percentages.
- Greenfields rose from 65 to 168 while the total grew from 436 to 548. The change in greenfields represents 103 of 112 net additions. These are net stock changes and cannot establish gross openings or the revenue contribution of those sites.

## Management plan follow-up

Printed page 5, SEC image 6 in the same packet, compared with printed pages 4, 6 and 16. Copy operating_plan.mjs alongside the builder. Use PLAN=1 and FINAL_NAME=Plan. Export final/Plan.pdf and run `scripts.operating.compare(True)` and `python -m scripts.operating_sensitivity`. The latter reads the saved workbooks independently. Four history charts and three plan charts retain separate editable files.

The first render obscured how the acquisition contribution relates to the revenue totals. The revision marks the amounts included above each total. Small components use annual strips and a source note to avoid text crossing the shortest segments. The interval labels use horizontal arrows across a common baseline. Printed 2028E revenue components sum to $1,338m against $1,337m. The 2030E EBITDA components sum to $571m against $572m. Both differences fit rounding and the totals agree with page 16.

### What changes when the acquisition case is isolated?

In 2026E and 2027E the total site additions less ten acquisitions per year tie to page 6's 30 and 35 net organic stores. Subtracting M&A revenue and EBITDA from page 5 reproduces the management comparison on page 6. On the displayed 2026E figures, the inclusive revenue seems just $1m below consensus. Excluding $9m of acquisition revenue makes that $10m. EBITDA gaps similarly move from $5m to $9m using rounded numbers. Page 6 reports $8m, within potential rounding of the two inputs. Consensus scope beyond the printed notes requires diligence.

The August plan implies 544 starting sites. The later preliminary year-end estimate shows 548. From that estimate 36 net additions reach 584. Keeping all 40 would imply 588. Holding revenue fixed, that changes 2026E revenue per ending site from $1.925m to $1.912m. Ask for the store roll-forward before attributing the four-site change to closures.

### Timing sensitivity

Hold management’s revenue and EBITDA totals fixed. Approximate active sites by subtracting the share of each year missed by net additions from the year-end count. Using matching timing at both endpoints, annual revenue per active site grows 1.82% to 1.84% and adjusted EBITDA per site grows 4.05% to 4.06% during 2026E–30E. With opposite extreme timing assumptions, the respective ranges widen to 0.03%–3.66% and 2.22%–5.92%. These are mechanical sensitivities. Actual cohort economics require opening dates, closures, acquired store contributions and maturation data. Corporate EBITDA per site includes central expenses. Same store sales have a distinct eligibility period.
