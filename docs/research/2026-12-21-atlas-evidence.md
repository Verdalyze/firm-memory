# Can an analyst explain what changed between two pages?

The [local atlas](2026-12-21-atlas-expansion.md) now has 19 reviewed comparisons under **What changed?** Click either page to enlarge both, then click inside the enlarged pair for synchronized zoom. Reveal the reasoning after inspecting the documents. The printable review book displays both sources and the answer together.

## What to keep

Read the notes and the images before calculating. Check whether the benchmark is a mean or median, whether the base is estimated or actual, and which date the analysis discounts to. Preserve source labels and use the displayed difference to check calculations that rely on rounded inputs. The [rounding study](2026-12-21-pair-rounding.md) shows when the displayed delta can resolve an ambiguous sign.

In the Mister Car Wash pair the two $1,053m benchmark figures represent different statistics. The text reader caught this qualification. The other two readers and our first answer key missed it. Source inspection confirmed median versus mean and we corrected the key. KORE provided a second failure. Reversing two amounts in the uses table preserved the total but changed the economic explanation. Confirm the row labels even after the table reconciles.

## Controlled reading experiment

Fresh OpenAI agents each answered the same 19 questions with a limit of 45 words per answer. They saw the supplied source material and questions only. Three separate reviewers received randomized response order, a reference answer and access to the source images. They rated each answer full, partial or wrong. A partial answer omits a key distinction or cannot settle the question. A wrong answer contains a material numerical or interpretive error. Accept alternate examples if supported. The tables report majority ratings. The first panel was unanimous on 55 of 57 answers. The follow-up panel agreed unanimously on 56 of 57.

| Evidence available | Full | Partial | Wrong |
|---|---:|---:|---:|
| Extracted text | 16 | 3 | 0 |
| Page images | 18 | 1 | 0 |
| Both | 18 | 1 | 0 |

Text alone missed the market dates in case 3, the distinction between valuation methods and reference information in case 5, and a chart label in case 14. The two image conditions both missed the benchmark definition in case 17. Majority voting among the readers would have repeated that error.

The follow-up used fresh agents, separate judges, the same questions, the corrected benchmark definition and both evidence types. One reader repeated the original instructions. Two readers also received the review instruction below. We strengthened the published KORE and Clearwater explanations after grading. The local grade packets preserve what each reviewer actually saw.

> Before calculating, check both source notes for differences in dates, denominators, methodology and reporting basis. Distinguish primary and reference methods, verify labels visually and mention relevant qualifications.

| Follow-up | Full | Partial | Wrong |
|---|---:|---:|---:|
| Original instructions repeated | 16 | 2 | 1 |
| Additional review instruction, first run | 19 | 0 | 0 |
| Additional review instruction, second run | 19 | 0 | 0 |

The original-instruction repeat also described a December valuation date as the current date on October materials. The new instruction addressed several checks together, so the experiment cannot isolate their individual effects. The sample is small, selected for meaningful differences, and reused to develop the intervention. All readers and graders share a model family. Full credit measures answers to these questions and does not certify whole-deck accuracy. Test on previously unseen transactions before generalizing.

## Replay

Run from the repository root using the local archive. Raw documents, keys and outputs stay outside Git. Preserve existing packets and use a new workspace for repeat runs.

1. Run `python -m scripts.atlas_evidence_test prepare`. For each independent reader, supply either the numbered text files or the list of image pairs and questions or both. Ask for an answer with concrete evidence on both sides, an implication, no assumed chronology and explicit uncertainty. Save numbered lines in text.out, image.out and both.out in the ignored evidence-test folder.
2. Run `python -m scripts.atlas_evidence_test blind`. Give graders only blind.json and access to the original images. Each response triplet receives three codes in displayed order using F, P or W. Save one line per question. Decode after review with `python -m scripts.atlas_evidence_test score --grades PATH`.
3. For the second panel use repeat.out, footnotes.out and check.out. Add `--followup` to blind and score. The new filenames preserve the first set. Count a grade when two reviewers agree and inspect disagreements.
4. Rebuild the interactive view with `python scripts/visual_atlas.py`. Run `python -m scripts.atlas_review_book` with ReportLab and Pillow to produce the 19-page PDF in the same folder. Each source image links to its public exhibit. Image numbers count files within an exhibit and can differ from the printed page numbers.

## Search and visual recognition

* The library now has 3,500 distinct pages with a form or ordinary table label, up from 2,193 under the same definition. This total includes prior annotations, model estimates and screened labels. The [table detector](2026-12-21-atlas-tables.md) added 1,343 pages. The ordinary-table filter now returns 2,451 pages including 225 paired with time series.
* The deal detector transferred poorly to the investor materials. A [separate visual screen](2026-12-21-atlas-transfer.md) added 287 labels across 232 pages. Search labels are discovery aids.
* The [blind design assessment](2026-12-21-atlas-pair-review.md) favors a visual-structure option alongside word-based retrieval. Cross-company results exclude the entire ReNew filing from its own peers after correcting the issuer.
* The [same-issuer experiment](2026-12-21-atlas-variant-audit.md) found 2,298 candidate pairs. They can represent different assumptions, alternate cases and false matches. The 19 selected comparisons were checked separately.
