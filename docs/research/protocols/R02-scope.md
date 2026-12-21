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
