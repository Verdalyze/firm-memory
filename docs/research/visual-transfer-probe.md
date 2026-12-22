# Cross-deal choice of the next exhibit

Exploratory diagnostic, 22 December 2026. The earlier [visual census](2026-12-21-visual-census.md) already tabulated issuer rates. This is a reuse test on development data, not a fresh human judgment or ship decision. The question is whether an analyst asking for a visual beyond a table can retrieve a form found on the corresponding bank page of another transaction. No new rendering, private labels or model calls.

## Plan before scoring

Use every accession in the local public EDGAR manifest with a saved slide annotation, original image and a mapped visual family besides table or logos. Archive annotations are noisy proxies. The broad comparison uses a page heading stripped of form words. The strict comparison restricts to the census's subject-only questions. Include all available pages as scored queries even if no candidate with the correct form exists. Group by issuer CIK across all accessions, remove duplicate page hashes, exclude near-identical images within two bits of a 64-bit difference hash, and repeat excluding same or unknown adviser. Describe coverage and remaining leakage explicitly.

Primary measure is top-one form agreement, averaging within each CIK then over CIKs. Also score top-two shortlist coverage. A match requires any one observed non-table form. A multi-form original makes this easier. Compare issuer-balanced frequency baseline, nearest masked title, votes across up to five distinct nearest issuers, and the explicit question's issuer-balanced prior. The question arm is a richer input, not a title-only competitor. Repeat within the strict sample with tables alone allowed as source pages to measure how often a forced non-table chart lacks support. No chosen threshold is a production rule.

## Results

| Queries | CIKs | Global | Nearest title | Five issuers | Subject | Blend |
|---|---:|---:|---:|---:|---:|---:|
| Broad, 814 | 26 | 41.0 / 62.2 | 54.9 / 80.2 | 67.8 / 82.5 | n/a | n/a |
| Subject, 435 | 24 | 37.0 / 53.7 | 68.1 / 77.2 | 70.8 / 78.5 | 69.9 / 87.2 | 74.6 / 89.9 |
| Subject, other adviser, 410 | 22 | 36.6 / 65.6 | 66.6 / 76.7 | 69.1 / 79.4 | 73.8 / 86.1 | 73.9 / 86.1 |

Each entry gives first choice / first two choices as percentages. Subject is available only in the subject-restricted study. The blend was added after looking at the component results. It gives equal weight to the five-issuer and subject form distributions, each normalised to sum to one. The apparent extra benefit over subject alone largely disappears on different advisers. This comparison also changes the query mix. It does not identify an adviser effect. For the main subject sample the exploratory paired 95% bootstrap interval on first-choice gain over global was +23.5 to +44.1 percentage points for five issuers, +24.2 to +42.7 for subject and +27.8 to +47.6 for the blend. These intervals resample CIK differences 5,000 times (seed 112), keeping fitted folds fixed. They do not account for adaptive method choice, shared training pages or annotation error.

Forcing a chart on all 770 subject pages with a mapped table or chart has no support on 335 of them (43.5% of pages and 51.0% averaging issuers). The other 64 of 834 subject pages had neither. A missing or unmapped label is possible. Requiring every page to look different could create a worse presentation. Instead, first identify what the source data can show. A peer-multiple snapshot can support ranked bars, a dated history can support lines, and a decomposition can support stacks only when the parts reconcile. Then use the question to retrieve two candidates from different deals. Show both if each serves a different defensible reading. The subject prior chose bars on 41 public-peer pages tagged only line among eligible forms, and 10 forecasts tagged only stacked. The explicit public-peer line annotations include historical multiples. The probe does not read those words at prediction time.

## Inputs and leakage

Run `python scripts/visual_transfer_probe.py` with NumPy and Pillow from the checkout. No model services. The archived [EDGAR manifest](../../corpus/edgar/manifest.jsonl) maps accessions and original SEC URLs locally, with pages identified by each original image stem. The concatenated digest of ordered page hashes and first-occurrence annotation bytes was `bd2fa8fdcb1adedbe90aadf36fa979afbb25d932b06a6dd0072fb44a1c447316`. Of 2,308 archived reads, 31 repeated image hashes were excluded. Unlike the larger atlas, this subset has both prior chart annotations and subject fields from the same extraction workflow. The broad sample includes 138 multi-form pages, and counts 302 bar, 222 line, 174 sensitivity, 82 range, 67 stacked, 29 pie, 27 timeline, 23 waterfall, 17 scatter, 15 area and 10 histogram tags. The inherited tag matcher can count a column described in prose, conflate related forms, or miss a real mark.

CIK is a transaction-family proxy, combining all revisions and accessions from the same issuer. The 44 manifest CIKs map one-to-one to 44 company strings. No additional cross-CIK candidate fell inside the 2-bit screen. Joint filing parties with different CIKs and template reuse could still leak. The other-adviser check reuses the previous study's adviser canonicalisation and drops 25 queries without a usable single adviser. Every retained query had some cross-issuer match for at least one label. Direct title overlap existed for 787/814, 410/435 and 386/410 respectively. All subject queries had a same-subject candidate. Rerunning after adding the forced chart denominator gave identical ranking results.

Titles are prior page headings, not independent prompts. Their unmasked wording and the subject annotation may still carry implicit design signals. The probe uses Jaccard word-set overlap after removing common words and explicit form names. Stable path order resolves equal similarity. Each nearest-issuer vote uses the first matching page from that issuer. The global and subject rates average within issuer first. Ties, absent matches and unfilled shortlist positions use the global rate, then label name. Scores never measure accuracy of the financial data, editability, absolute visual quality or whether the owner prefers the arrangement. This is a reference retrieval diagnostic, not a generation benchmark.

## Subject-sample counts by held-out CIK

Each method column counts correct first choices. Tiny folds can swing the macro estimate.

| CIK | Pages | Global | Nearest | Five | Subject | Blend |
|---|---:|---:|---:|---:|---:|---:|
| 1019849 | 70 | 29 | 31 | 40 | 40 | 40 |
| 1071255 | 15 | 9 | 11 | 13 | 13 | 13 |
| 1320414 | 10 | 2 | 8 | 8 | 7 | 8 |
| 1527753 | 7 | 4 | 5 | 5 | 6 | 5 |
| 1552800 | 4 | 2 | 4 | 4 | 2 | 4 |
| 1638833 | 94 | 54 | 82 | 82 | 91 | 82 |
| 1653558 | 15 | 2 | 11 | 13 | 8 | 12 |
| 1733443 | 10 | 0 | 10 | 8 | 7 | 9 |
| 1739566 | 6 | 5 | 6 | 6 | 5 | 5 |
| 1781755 | 7 | 4 | 7 | 6 | 6 | 7 |
| 1799567 | 1 | 0 | 0 | 0 | 1 | 0 |
| 1830043 | 8 | 0 | 4 | 4 | 2 | 4 |
| 1846510 | 7 | 3 | 7 | 7 | 6 | 7 |
| 1853513 | 7 | 1 | 6 | 6 | 3 | 6 |
| 1855457 | 4 | 1 | 2 | 3 | 3 | 3 |
| 1866368 | 10 | 3 | 7 | 10 | 8 | 10 |
| 1876183 | 4 | 1 | 3 | 3 | 3 | 3 |
| 1944057 | 32 | 11 | 10 | 14 | 19 | 21 |
| 1966287 | 47 | 9 | 12 | 6 | 34 | 34 |
| 1997350 | 57 | 30 | 36 | 39 | 47 | 44 |
| 2002473 | 2 | 1 | 1 | 1 | 1 | 1 |
| 355019 | 6 | 1 | 1 | 1 | 1 | 1 |
| 703604 | 4 | 3 | 4 | 4 | 4 | 4 |
| 912463 | 8 | 5 | 7 | 7 | 6 | 7 |
