# Independent brief pilot on operating exhibits

Exploratory open-reference test, 22 December 2026. Follow-up to [exhibit focus](exhibit-focus.md). Two fresh OpenAI author contexts each received the same two questions, page images, packet paths, target transcripts and HTML canvas constraints. Compare independent design and review instructions from 30d7783 and 8ddf32a. Authors have access to the same checkout, with separation by instruction. These deals are familiar to the project. No blinded generalization or causal claim. The briefs are independent-mode, the experiment is open-reference.

## Inputs

- [Forian, Houlihan Lokey](https://www.sec.gov/Archives/edgar/data/1829280/000114036126018703/ny20069883x4_exc2.htm), image 9 of 48. How much of the 2026 new-business target does the pipeline cover?
- [IHS, J.P. Morgan](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3.htm), image 3 of 12. How much of IHS revenue could come from MTN in Nigeria?

## Before inspecting output

The source reviewer supplied five binary checks per question. Count explicit statements or unambiguous labels on the rendered slide. Do not fill omissions from the source. Require each component. Record blockers independently. Score the first exports, retain repaired pages separately. Alternate arm order by case. Compare legibility, original structure and lookup cost separately from factual scores. One author per arm confounds brief and author.

Forian checks
1. December 2025 snapshot and CY2026 go-get target $8.5m.
2. Weighted $5m covers about 59%.
3. Weighted gap $3.5m.
4. Gross $12.7m covers about 149% or exceeds target by $4.2m.
5. Distinguish pipeline from booked business and show the Stage 4 verbal qualification with $0.7m weighted or $0.9m gross.

Block contract value substituted for annual revenue, pipeline described as booked, or rounded row sum replacing the published total.

IHS checks
1. MTN 62% of Q3 2025 group revenue including Latam.
2. Nigeria 59% of that same base.
3. Lower bound about 21% from the two shares less 100%.
4. Upper bound about 59% from the smaller share.
5. State overlap is undisclosed and inputs are rounded.

Block unsupported point estimates or treating ownership as a revenue share. These checks assess a specific reader task. They do not measure banker preference.

## Results

All 60 linked JPGs matched the archived packet SHA-256 values. Four of four first drafts exported as one page each. The reader saw A–D without author or arm labels. The authors each reviewed their own HTML before submission. The independent source reviewer assessed all four exports. No material answer blockers were identified. These are related models. Both the saturated instrument and the one-author-per-arm design prevent ranking the briefs.

| Question | Earlier | Updated | Shared omission |
|---|---|---|---|
| Forian | A 11111 | B 11111 | Funnel and first three stage definitions |
| IHS | D 11111 | C 11111 | 15 of 18 original category shares |

A and B both show all four stage counts, contract values and annual revenue amounts in both bases. Both reverse the source column order. A derives approximate stage rates from rounded annual revenue. B uses contract value instead. Neither is a disclosed probability schedule. The weighted revenue rows total $4.9m against the stated $5.0m. The difference is consistent with rounding. Applying the weighted total to $8.5m gives 58.8% coverage. Realizing the target from $12.7m gross would require 66.9% realization with timing unchanged.

C adds endpoint schedules and a range. D aligns the possible overlaps geometrically. Each keeps MTN customer share, Nigeria revenue share and MTN equity stake. Neither retains the rest of the original category mix. A reader can calculate the bounds but cannot look up the next customer. This retrospective coverage check measures the change in scope. The question did not explicitly require the full roster.

### Separate editorial synthesis

After the first scores, an author revised Forian and the coordinator rebuilt IHS. These assisted outputs are outside both arms. Forian pairs a common-scale revenue comparison with the stage schedule and schematic funnel. The width narrows even though gross TCV rises from $5.2m to $8.1m between stages 2 and 3. Treat the widths only as stage order. IHS restores 9 customer, 3 geography and 6 equity shares plus the two boundary constructions. Equity shares sum to 99%. The chart normalizes those displayed shares to complete a ring. Small marks are source crops and can be soft. The original confidentiality stamps and adviser identities were not reproduced as branding. These are research exhibits on public evidence.

An independent reviewer matched all Forian values and all IHS categories in the first revisions. The final pass qualified the rounding explanation, strengthened governance wording, clarified the remaining MTN revenue, and adjusted pipeline caveats. The date was verified on the book cover. Both revisions stayed single-page. No out-of-page text rectangles or text pair intersections above 3 by 5 CSS pixels were flagged in the six final renders. These checks cannot rule out all graphical collisions. The coordinator inspected the renders.

### Can the wrong logo pass?

After seeing the outputs we tested the final IHS page and 38 within-legend pair swaps in Chromium. The two groups have eight and five logos. The checker identifies embedded images by decoded pixel digest, pairs each with the sole nearby percentage on its row and compares the resulting group, identity and value triples to a manually keyed ledger. Every swap leaves the text values unchanged. The intact control passed. All 35 unequal-share swaps failed. The three equal-share pairs passed as expected for an association check. It cannot detect a change of order between equal shares or a miscolored wedge. The fixtures share a layout and image bytes. No evidence here supports transfer across rendering engines, lossy re-encoding or different layouts.

### Local reproduction

From ignored corpus/research/focus-pilot use the stored source prompts in elm (30d7783) and oak (8ddf32a). The two initial browser attempts with JavaScript disabled stalled before producing files. They were stopped. The successful local harness used Playwright with Chromium headless shell 1260 and script-free authored pages. Use proof.py proofs, revision.py v2, book.py and association.py in that order using Python with playwright and pymupdf. Exporters skip existing PDFs. Compare in a new directory for a fresh replay. Source OCR lives in the sibling studio folders. The folder holds the run-specific HTML, checks and PDFs. No source books or slide output enter Git.

Keep a direct-answer score and a distinct source-coverage record for future trials. Before authoring, reserve a secondary lookup and a qualifier that must survive, alongside the main question. Randomize authors across arms and use new deals. No new default or taste preference is justified by this pilot.
