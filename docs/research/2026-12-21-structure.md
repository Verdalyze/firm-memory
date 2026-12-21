# Filed page structure retrieval, 21 December 2026

## Protocol before labeling or scoring

Take the 410 body pages from the cross-issuer visual study. Independently assign one dominant layout class by eye to shuffled thumbnails, without reference to the archive's chart and layout descriptions or retrieval rankings. Classes are a single table (T), multiple separate tables (S), one plot (B), multiple plots (G), a range or football field exhibit (R), substantial plot plus table (M), and other (X). Count only major panels, ignoring thin supplementary data strips. Stacked sections sharing columns form one table. Ambiguous cases take the closest dominant class.

For each query, hold out its company and CIK, reject near duplicates as before, and compare only references with the same bank and type. No training. Compare uniform random choice (exact expectation), prior full-page image ensemble, cropped projection profiles, and archive text similarity from chart types and layout descriptions independently and combined. Primary hypothesis is that combining the two text channels and both visual channels equally will improve top-1 class match by 10 points over the previous image ensemble with a paired issuer bootstrap interval excluding zero (5,000 draws, seed 0). Average by issuer. Include unavailable structures in the denominator and report the achievable ceiling. Also report the subset where both a correct and incorrect class are available. These are coarse labels for structure, independent of the input metadata, and do not certify exact replication.

## Independent visual review and results

An OpenAI agent labeled all 410 pages from the contact sheets (reviewer2.json). Exact RGB matches connected each thumbnail to a unique filed page. Label totals were T 135, X 61, G 58, B 56, S 49, R 35 and M 16. These are single-reviewer visual judgments. The approach uses unlabeled collection-wide inverse-document-frequency weights for metadata and a fixed cosine comparison. Reference selection excludes the same company and CIK. No supervised training.

| Selection method | All 410 queries | 240 with both a match and mismatch available |
| --- | ---: | ---: |
| Random expectation | 47.30% | 49.62% |
| Prior image ensemble | 59.78% | 66.63% |
| Projection profiles | 55.24% | 64.98% |
| Chart description | 54.42% | 66.62% |
| Layout description | 55.83% | 66.09% |
| Equal combination | 57.15% | 69.72% |
| Candidate ceiling | 76.39% | 100% |

The primary prediction failed. The combined approach differed by −2.63 points [−21.96, +10.04] over 12 issuers. The subset improved by 3.09 [−19.23, +20.30]. A large part of the ceiling loss comes from unavailable structures. Requiring the actual supplied example or separately checking its structure is still necessary for exact design work. Reproduce with scripts/research_structure_check.py after the original visual retrieval study. The order is row-major in the 0, 90, 180, 270 and 360 contact sheets.
