# How many exhibits belong on one page?

Exploratory open-reference review, 22 December 2026. The owner flagged pages with several shallow views. We inspected two complete public bank books and both [DSG builds](solo20-review.md) in page order. These are two deliberately selected transactions with different assignments. Page rates describe individual books only. The generated pair changes the team, dates, instructions, evidence and renderer. It cannot isolate the effect of a prompt.

## What we counted

A chart, table, dated timeline or schedule counts. Exclude covers, prose, single callouts and dividers. A linked page has multiple views sharing entities, periods, scenarios, comparable quantities or a calculation. A chart with its own labels, median or legend still counts once. A second schedule counts even inside an inset. Mere topic overlap is insufficient. This low threshold for linkage cannot show whether the second view earns its space.

Two OpenAI readers used the same thumbnails. One initiated the study. This was an unblinded check with related models. The first pass differed on three of 105 pages. Use the second reading below, excluding the prose terms on Blair 8 and counting the segment and valuation schedules separately on Barclays 17 and 18. Counting the first way gives Blair 5 of 16 linked and Barclays 16 of 26. No unequivocal unrelated multi-view page was identified. Recheck small insets at full size before reusing these labels as training data.

| Book in filing image order | Single | Linked | Excluded | Linked share of eligible |
|---|---:|---:|---:|---:|
| [William Blair, DSG, July 2026](https://www.sec.gov/Archives/edgar/data/703604/000119312526377697/d75849dex99cviii.htm) | 10 | 5 | 17 | 33% |
| [Barclays, Priority, January 2026](https://www.sec.gov/Archives/edgar/data/1653558/000121390026114469/ea030984401ex99-c2.htm) | 8 | 18 | 7 | 69% |
| DSG autonomous | 17 | 0 | 3 | 0% |
| DSG edited, upright | 5 | 14 | 1 | 74% |

- Blair singles 13, 14, 18, 19, 22, 25, 26, 28, 30, 32. Linked 9, 11, 12, 20, 21.
- Barclays singles 11, 13, 15, 16, 22, 23, 26, 31. Linked 4–8, 10, 12, 17–21, 25, 27–30, 32.
- Autonomous singles 3–19. A large summary number beside a table adds no second data view. Fourteen native tables and three charts survived self-review unchanged in family.
- Edited singles 4, 8, 17, 18, 20. Linked 2, 3, 5–7, 9–16, 19.

A separate reader grouped the 20 [Wave Q](grid-role-check.md) originals by *question*. Twelve had one exhibit, all seven DCFs paired a valuation build with a sensitivity family and MS-PREC had three tasks. Separate outcomes depend on whether cohorts or value bridges count individually. This selected valuation set uses different units. Do not pool it with page counts.

## Depth check

Blair 21 shows seven peers on each of two charts. The target has undisturbed, current and deal price multiples on trailing EBITDA (9.2, 11.4, 13.5x), management forecasts (7.8, 9.7, 11.5x) and consensus (8.8, 11.0, 12.9x). Autonomous 7 shows two offer cases. Edited 11 adds consensus and peer changes. Neither answers how the multiple steps up from the undisturbed level on this page. All three show the same two peer medians. The proxy may support a different scope. Missing context here does not prove an author omitted available facts or that those cases are absent elsewhere.

Barclays image 27 has 18 rings but a single segment-by-period matrix. Common row and column meanings let readers track a segment. The [composition audit](../../scripts/composition_study.md) found three discrepancies against the companion schedule. Alignment alone cannot guarantee correctness.

## Decision

In independent MCP work_brief design and review only, require one primary exhibit, an exact lookup, supported cases and an explanation of each additional panel. Review the consequence of hiding it. Keep evidence, analysis, house and enhance routes stable. This affects instructions, with no guarantee a model follows them. The standalone autonomous renderer bypassed this route. No fixed page quota follows from these counts. See [task studies](coordinated-views.md) for why aligned plots and overlays deserve separate tests.

For reproduction see ignored corpus/research/exhibit-focus/report.py and Exhibit-focus.pdf. The original pages are under corpus/edgar, the two builds under corpus/research/solo20 and folio. The PDF uses the three observed peer pages and the original segment matrix. Test the instruction on unseen deals with identical evidence before drawing preference conclusions.
