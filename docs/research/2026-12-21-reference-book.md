# Soho House, comparing analyst work against the bank book

The [27-page Morgan Stanley presentation](https://www.sec.gov/Archives/edgar/data/1846510/000114036125035726/ny20055352x2_ex16-cii.htm) is dated August 12, 2025. The original SEC exhibit contains images and a text layer. A PDF assembled from the page images is available locally. The [definitive proxy](https://www.sec.gov/Archives/edgar/data/1846510/000114036125045199/ny20055352x3_defm14a.htm) supplies additional evidence. The book and the later opinion have different dates.

The previous ten-page preview contained three tasks and repeated runs. Review favored pages 4, 6, 8 and 10 relative to neighboring variants. Pages 7 and 9 still needed design work. Avoid em dashes. Reviewers should no longer have to page through repeated variants to understand the book. The prior generator also imposed a single navy style and the legacy deck builder used the first page as the layout example for every question.

This trial supplied the full extracted book and corresponding page references to three OpenAI agents. They also had access to earlier reconstructions. This measures work with the reference visible. The selected pages are a three-exhibit study only.

| Bank page | Material difference in the first draft | Correction and judgment |
| --- | --- | --- |
| 9 | The proxy-only summary omitted the alignment between the valuation axis and implied multiples. The first revision restored the grid but omitted its earnings inputs. | Restore the $174m trailing and $206m forecast EBITDA figures and $887m bridge. Keep four valuation methods above reference statistics, with alternative cases outlined. This ordering emphasizes the offer decision. |
| 18 | Two drafts listed peers but obscured the actual conversion to equity value. | Restore the six-column bridge and distinguish consensus and budget. At 10.75x the management case gives $6.71 against $4.69 for consensus. The $2.02 difference is a derived observation. The dot chart is an editorial addition. |
| 19 | The second transaction sample and implied price application were missing from some drafts. | Show all 16 deals, both sets of summary statistics and both price applications. Only three unaffected premiums exceed the offer premium. This count is our observation. The separate ten controlling-shareholder deals do not enter that count. |

The native book and proxy superseded transcription errors in the share count, ClubCorp value and controlling-shareholder quartile. The current summary and comparable exhibit condense share appreciation right strike details. These remain in the bank reference. Axis formatting accounts for additional numerical differences. Per-share differences are derived from displayed rounded amounts. Do not ascribe the new commentary to the bank.

Two presentation passes used the same underlying analysis. The final version moved from serif headings and a muted green palette toward the original sans-serif hierarchy and blue and teal breakdown. All three pages passed the Chrome text rectangle and boundary checks. Rendered PDF and browser numerical difference lists agreed. This does not establish analyst equivalence or human preference.

Private working files under corpus/research/soho-next include the original packet, per-page comments, HTML, render.cjs, closer.css, assemble.py and review PDFs. The method is documented in the [reference workflow](../reference-book.md).
