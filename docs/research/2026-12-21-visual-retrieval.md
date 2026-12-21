# Cross-issuer visual retrieval, 21 December 2026

## Protocol recorded before measuring similarity

Starting inventory: 2,308 slide JSON records and 43 company names in the EDGAR manifest. Many banks occur in one deal. Labels are the archive's prior slide reads. Group by normalized company name **and** exclude matching CIKs to guard against repeated filings. Use all single-bank pages with image files, folding obvious aliases and treating Duff & Phelps as Kroll. Exclude unlabeled and ambiguous joint mandates, remove repeated file hashes globally, then reject candidate pairs at most 2 bits apart on a 64-bit grayscale difference hash. Include every bank with at least one query and eligible cross-issuer reference, retain other banks as distractors. No training, prompt generation or external calls.

**R1** Nearest reference by equal-weight cosine similarity of three normalized feature groups (color histogram, ink distribution and edge texture) beats the best single feature by at least 5 percentage points on top-1 same-bank accuracy, with a paired 95% bootstrap interval above zero. Compare all pairwise mixtures too. Primary measure averages first within issuer and then over issuers. Paired bootstrap samples issuers with replacement 5,000 times, seed 0. Report a majority-bank baseline for the eligible pool and top-5 availability. Use the full page and repeat excluding the top and bottom 15% and outer 5% horizontally to test dependence on logos and footers. Full page is primary.

**R2** On queries with a same-bank and same-slide-type cross-issuer match available, filtering references to the requested type before ranking with the full ensemble raises joint top-1 accuracy by at least 10 percentage points vs the unfiltered ensemble, with the same bootstrap rule. Report eligible coverage and the unfiltered joint top-5 rate. Normalize case and whitespace only for slide types.

These are tests of selecting candidate references. A bank and type match is an imperfect proxy for design family. Neither identifies the exact master, proves reproduction fidelity nor measures aesthetic quality. Thin bank coverage and shared reference pools limit inference. Do not treat repeated slides as independent samples.

## Results

Run `python scripts/research_visual_retrieval.py` from the project root with Pillow and NumPy. The script records file paths, labels, nearest ensemble references and match flags in ignored `corpus/research/visual-retrieval/{full,crop}.json`. The fixed descriptors use a 192 × 144 raster, a square-root RGB histogram with 8 bins per channel excluding near-white, and 16 × 12 grids of grayscale darkness and directional gradient magnitudes. Stable ties follow file order. Edges capture text texture and rules, without identifying fonts.

During execution the label audit found joint names with ampersands, aliases and legal names containing commas, especially KBW. The final run corrects these parsing issues without tuning features or thresholds. Of 2,000 single-bank records with images, 14 were byte duplicates, leaving 1,986 pages across 31 labels. After cross-issuer and near-duplicate exclusions, 1,134 queries (57.1%) across 22 issuers and nine banks had a same-bank candidate. All saved top references passed the company and CIK exclusion check.

### R1 failed

Issuer-averaged same-bank retrieval in percent. The last row counts a match anywhere in the first five.

| Method | Full | Cropped |
| --- | ---: | ---: |
| Majority bank | 11.52 | 11.52 |
| Color | **61.04** | **55.54** |
| Ink | 42.99 | 32.22 |
| Edge | 47.02 | 33.82 |
| Color + ink | 58.57 | 53.95 |
| Color + edge | 60.86 | 52.85 |
| Ink + edge | 47.48 | 40.07 |
| All three | 58.26 | 47.81 |
| All three, top five | 64.61 | 56.85 |

Combining all three signals changed top-1 accuracy by −2.78 points versus color alone (95% interval −9.41 to +4.73). Cropping widened the gap to −7.73 points (−14.34 to −1.20). Removing margins also changes scale and clips body content, so the difference cannot be attributed solely to logos.

### R2 passed

668 queries (33.6% of 1,986) had a same-bank and type reference across issuers. The same 22 issuers and nine banks contributed. Moelis supplied 280 of the 668 queries. Type is assumed known. The exercise tests selection given a reference image and a requested type, without estimating either from a brief.

| Bank and type match | Full | Cropped |
| --- | ---: | ---: |
| Unfiltered, top one | 44.39 | 36.63 |
| Unfiltered, top five | 53.60 | 45.10 |
| Type first, top one | 65.56 | 53.02 |
| Type first, top five | 71.20 | 69.02 |

Filtering raised top-1 by 21.17 points (95% interval +10.86 to +32.44) and 16.40 points after cropping (+8.70 to +24.70). The filter enforces half the target by construction. This is a gain in label matching.

### Exploratory checks and design implications

Only 1.43% of type-filtered searches had a single candidate bank after issuer averaging. Always selecting the most frequent bank in the filtered pool gave 9.74%. Removing covers, dividers, disclaimers and agendas left 410 queries across just 12 issuers and five banks. Joint top-1 rose from 17.15% to 65.05% with the type filter on this subset, against a 15.80% filtered majority baseline. Few issuers support this subset and type labels can be noisy.

A visual audit of four randomly sampled full-page cases where filtering corrected the labels (Python random seed 1) exposed two failure modes. See local `corpus/research/visual-retrieval/pairs.png`, ordered query, unfiltered reference and filtered reference from left to right.

- Morgan Stanley's Accelerant page (row index 380) shows four charts. Its Soho House match (787) uses a table with commentary. Both carry the same projections summary label.
- Moelis's Penske management projections (1170) use a single stacked chart with pale bars. The Surgery Partners reference (686) uses four panels with navy headers. The bank's house style itself varies by deal.

When the actual design is supplied, preserve that page as the master. For fallback references, narrow by requested type and bank when known, then check chart count, table structure, title position and footer before reusing the layout. Test those checks on manually annotated layout pairs before adopting a ranking rule. The selected four cases illustrate failure modes and cannot estimate their prevalence.
