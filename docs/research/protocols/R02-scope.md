# R02 follow-up • How much does a known exhibit help?

Exploratory. These queries had already been scored when the sibling-filing problem emerged. Keep ranking and rejection thresholds fixed. Narrow the candidate pool using external metadata before ranking. The first three rows assume the supplied identifier is correct. This is an optimistic bound on a system relying on that metadata.

| Scope | Numeric correct present | Numeric false absent | Combined correct present | Combined false absent |
| --- | ---: | ---: | ---: | ---: |
| Issuer | 135 | 42 | 128 | 46 |
| Filing accession | 136 | 42 | 129 | 43 |
| Exact exhibit | 163 | 9 | 158 | 7 |

Each column uses 176 cases. No wrong positive links occurred with the intended record present. Even with the correct book, the absent case can still produce an incorrect page within that book. Choosing the accession alone leaves all sibling exhibits in play.

## Adverse control

For the 128 queries with another eligible book, deliberately choose the competing book with the highest individual numeric match. With only that book available the numeric method suggests 56 wrong pages and the combined method suggests 58. This is a targeted stress case. The rates do not estimate the frequency of real metadata errors.

## Decision

Carry the source document digest, page order and image digest through the review. Check them against a trusted local packet before composing a comparison. Treat a candidate from a different book as a research lead. Never silently widen to issuer-wide search on a missing match. The preexisting reference workflow validates the full packet on replay. A digest verifies unchanged bytes against an earlier record. The analyst must establish that the original association was correct.

Run `python -m scripts.r02_scope` after the R02 baseline with the same frozen inputs. Output columns are correct, wrong and declined. The wrong-book row has no positive condition.

## Could specific contradictions flag a visually similar substitute?

The [independent audit](R02-audit.md) found a region swap on ReNew. The CY2026 comparison uses different peer regions while the following year's ranges are identical. Run `python -m scripts.r02_conflicts` on the scored development set. An explicit India versus North America check caught the motivating error only. Checking for two missing OCR anchors among dollars with two decimals and trading multiples caught nine of 46 wrong suggestions and flagged three of 128 correct ones. The region check added no incremental recall. The wrong region omitted the $13.65 and $18.06 endpoints and 13.0x and 15.0x multiples. The correct page contained all four. This alert is too weak for automatic approval. Its vocabulary and thresholds were informed by these errors.

## Export check

For a review packet where the original is known, run `python -m scripts.studio_evidence`. The local five-page set uses Bumble image 2, Greenfire 47 and 48 and Mister Car Wash 5 and 6. Verify the filed document, the assigned image and the first drawn JPEG stream in the final comparison. Verify the candidate text against its corresponding standalone PDF and check the PowerPoint archive against each original file. Five mappings passed, all 20 possible wrong source assignments were rejected. This is a deterministic file integrity check for our own comparison layout. It does not validate the initial page choice, layout geometry, financial truth or the semantic content of a chart. A PDF optimizer that recompresses the image requires a new review.
