# GUESS premiums, open-reference correction

The [omission audit](H25-omission-audit.md) found a unanimous model winner that answered a different question. The first native GUESS draft presented the median EV to adjusted EBITDA multiple on three retail transactions. Solomon Partners page 17 reports the one-day premium across 48 deals. The historical generator saw the proxy passage containing both the median and sample size. A broad slide category allowed a plausible but irrelevant analysis.

This is a single manually mapped repair with access to the original. The historical blind benchmark stays frozen. The change combines content selection and layout matching. No new model scores or banker preferences follow from it.

## Evidence

- The 24-page book maps printed page 17 to g10665dsp037.jpg in [Solomon Partners exhibit (c)(1)](https://www.sec.gov/Archives/edgar/data/912463/000119312525230454/d10665dex99c1.htm). The visible page establishes the one-day definition, 34.2% median, 48 observations, transaction screen, exclusions and source.
- The [definitive proxy](https://www.sec.gov/Archives/edgar/data/912463/000119312525245045/d947663ddefm14a.htm) independently locates the same disclosed analysis in the Premiums Paid Analysis passage. The sample covers US targets with equity capitalization of $500 million to $1 billion from August 19, 2020 through August 18, 2025, with at least 50% acquired. The source footnote retains all industry exclusions. The individual 48 premiums are unavailable for recomputing the median.
- The [Solomon Partners mark](https://www.sec.gov/Archives/edgar/data/912463/000119312525230454/d10665dex99c2.htm) comes from the existing reviewed mark crop on image 7 of the sibling exhibit. It remains a small 92 × 23 raster. The rest of the revision is editable. The source page is present only in the separate reference and comparison outputs.

## Reproduce and inspect

Run the bundled Codex Python executable with `-m scripts.exchange_guess` from the repository root. Requires the local SEC and H25-GPT archive, existing ownership mark, pinned local presentation skill runtime and LibreOffice. Outputs stay under `corpus/research/exchange/guess`. Comparison page one shows the earlier draft beside the repair. Page two shows the filed reference beside the repair.

The script checks original and earlier JPEG stream hashes in both PDF representations, verifies the PowerPoint table and source notes, and checks the exported report against the filed wording. I reviewed the exports at the original 880 × 660 scale. The header strip retains the source position and size. The title uses a sans-serif approximation and the selection criteria use a larger 9.5 pt setting. The first attempted font, Avenir Next, silently rendered as serif text. Arial rendered through Liberation Sans in the final LibreOffice export. On a separate copy I edited the first and last populated table cells, saved and reopened with Artifact Tool and read back both changes. Desktop PowerPoint remains untested.

The reusable test is whether specifying the requested measure, denominator and time window prevents substitution among plausible analyses on unseen deals. Hold the reference layout constant and include both a valid alternate metric and an incomplete evidence case.
