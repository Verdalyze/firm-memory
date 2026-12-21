# R02 results • Similar pages can attract a false citation

**Decision.** Reject the proposed change for automatic linking. The [frozen decision rule](R02.md) required five percentage points fewer false links without losing more than two points of correct links. Adding ordered word pairs to the thresholded numeric rank increased missing-page errors from 42 to 46 (+2.27 points, paired 95% interval −2.27 to +7.39). Correct present links fell from 135 to 128 (−3.98 points). Neither thresholded method sent a wrong link when the true original was present. An interval spanning zero does not establish that words cause harm.

| Rank | Threshold | Correct if present | Wrong if present | Declined if present | Wrong if absent | Declined if absent |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Numbers | Off | 163 | 5 | 8 | 164 | 12 |
| Numbers | On | 135 | 0 | 41 | 42 | 134 |
| Numbers and word pairs | Off | 168 | 4 | 4 | 172 | 4 |
| Numbers and word pairs | On | 128 | 0 | 48 | 46 | 130 |

Each row represents the same 176 matched query pairs. Adding word pairs improved unrestricted positive recovery by five cases. Adding a threshold reversed that gain. The interaction was −6.82 points for correct present links and −2.27 for wrong absent links. Leaving one issuer out at a time gave +1.19 to +2.98 points on the primary contrast. Four issuers had fewer mistakes, four had more and fourteen were tied. Some ties conceal different mistaken pages.

## Failure analysis after scoring

Among the 46 false suggestions with both changes, 39 were different exhibits under the same accession, three were different accessions and four came from the correct book. Sixteen issuers had at least one such error. Among 42 errors with numbers and threshold, the split was 38, one and three. The unit of correctness is the exact image record, so equivalent content in a separate exhibit still counts as a mistaken citation. Similarity may be useful for review even in these cases. It cannot prove provenance.

## Reproduction

Frozen commit 369cb2a. No scoring-plan changes. Of 381 manifest paths, 233 were outside scope and 47 failed the full-text requirement. Included 101 books from 22 issuers and 2,512 unique page images. All 176 OCR reads completed. All 1,408 decisions were recorded. No new classifications of generated slides, model calls or human preferences were measured. Counts give no guarantee on the 47 unreadable books or an unseen issuer.

On macOS 26.6.2 the default SDK failed to compile the Swift helper before selection was scored. The 26.5 SDK worked. Reproduce in a separate checkout with the same public archive or reuse the frozen local files. New OCR versions can differ. Preserve the original run.

```sh
python -m scripts.r02_inputs
d=corpus/research/r02
swiftc -sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk scripts/atlas_ocr.swift -o "$d/vision"
"$d/vision" < "$d/query.json" > "$d/accurate.jsonl"
python -m scripts.r02
```

The scoring environment used Python 3.12.16 and NumPy 2.3.5. Two passes over the frozen OCR produced byte-identical summaries and per-query files. This replay tests deterministic scoring. It does not independently validate the OCR. Both the source layer and OCR come from the same filing.
