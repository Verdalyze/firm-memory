# When similar pages have different numbers

I inspected 30 paired source images from the 2,226 combined candidates at the 0.82 threshold. I used only the numbered page pairs during review, then checked extraction and source notes for selected cases. This is a pair-weighted screen with repeated issuers and some repeated pages.

| Interpretation | Pairs | Zero-based positions in sample |
|---|---:|---|
| Same exhibit with changed figures, dates or windows | 22 | Remaining positions |
| Related alternate assumptions | 3 | 25, 26, 29 |
| Same layout, different metric or entity | 4 | 1, 10, 15, 27 |
| No visible economic change | 1 | 0 |

The 25 analogous numerical pairs include reserve scenarios and regional peer selections. Only 22 looked like versions of the same exhibit. Even those can reflect market dates, exchange rates, stub periods or peer composition. Filing order alone does not establish revision direction.

## Two checks to add

* Check the denominator before concluding that a forecast improved. In sample 11, Select Medical's 2025 adjusted EBITDA moved from a $510 million estimate to $493 million actual. The 2026 estimate remained $531 million. The printed 2026 growth rate rose from 4.0% to 7.6%. Using displayed rounded dollars gives approximately 4.1% and 7.7%. Rounding limits exact reconstruction.
* Isolate the component responsible for a valuation change. In sample 16 the customer experience midpoint rose by $50 million. The other four displayed components stayed fixed. The illustrated sum of parts consequently rose by the same $50 million, from $2,700 million to $2,750 million. The supporting range for the first segment changed at the low end.

In sample 0 both text layers came from HTML. Whitespace between numbers and percent symbols meant the detector treated identical rates as different tokens. Normalize adjacent unit spacing before comparison and inspect the image before assigning economic meaning.

## Replay

Use the original combined candidate list from `scripts/atlas_variants.py` before normalization of unit spacing. With the same archive and index order, run `random.Random(7301).sample(study['both'], 30)` on the local `variant-study.json`. For each pair use the first two fields as zero-based indices into `scripts.visual_atlas.index(Path('corpus'))`. Read the source images side by side, keeping candidate scores hidden from the reviewer. If the candidate count or ordering changes, draw a fresh review sample.

## Rerun after unit normalization

Run `python -m scripts.atlas_variants` after the [neighbor build](2026-12-21-atlas-expansion.md). The command saves the original spacing results in variant-study.json and the adjusted results in variant-clean.json under the local atlas folder. Only the latter supplies browser suggestions. Each candidate has the same issuer, different exhibit URLs, six or more distinct numeric tokens per side and three or more tokens unique to each side. Score both words and layout separately and require cosine similarity above 0.82 for each.

| Candidate rule after normalization | Pairs | Both have prior slide types | Same slide type |
|---|---:|---:|---:|
| Layout alone | 10,969 | 1,403 | 417 |
| Wording alone | 3,002 | 534 | 365 |
| Both | 2,298 | 444 | 307 |

The combined test favors specificity over breadth. It proposes pairs across 1,948 images and 34 filing-company identifiers. Unit normalization removed the spurious comparison at sample position 0 and kept the other 29 sampled pairs. It also recovered enough previously fragmented values to increase total pair count. The prior review does not measure accuracy on newly admitted pairs. A matching type does not prove that two estimates have a common basis. The browser shows up to six alternatives per image. Its separate What changed? section uses 19 deliberately reviewed comparisons.
