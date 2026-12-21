# H25-GPT native failures, offline replay

**Eight of 15 failed attempts share one layout constraint.** Across two original native runs on the same 35 tasks, the baseline reproduced all 15 exception messages exactly. For each of 55 successes, every uncompressed PowerPoint package part matched the historical output byte for byte. No model, repair or judge calls were repeated.

A one-row method can leave only 0.50–0.77 inches along the vertical heading and 0.24 inches across it. Even at the existing 6 pt floor a long word or phrase fails. A separate retry uses a horizontal 1.35-inch method column, retaining row-label width and taking 1.07 inches from the plot. The first visual pass showed dashed reference lines crossing endpoint text on GUESS. Painting white-backed endpoint labels last in the retry fixed that collision. I re-exported and visually checked all eight PNGs after this change. The default remains unchanged.

| Stage | Native run 1 | Native run 2 | Attempts |
|---|---:|---:|---:|
| Historical exports | 28 | 27 | 55/70 |
| Additional LibreOffice PNG exports | 4 | 4 | 8/70 |
| Combined mechanical coverage if retried | 32 | 31 | 63/70 |

This is an open-reference diagnostic on selected failures, with four distinct recovered pages. It gives no new quality scores or evidence of generalization. The generator originally saw the historical prompt and facts. The retry takes the identical saved spec and aspect ratio. Original bank pages were used for assessment only. All eight layouts remain drafts.

## Bank page checks

Page numbers below count exhibit images from one. The report maps each attempt to its exact local SEC image and accession. I compared the mapped originals with the exports and inspected the originals for blocked tasks. This was a targeted visual review, without a full-book transcription or audit of every figure. Baldwin has no usable HTML text layer in the local filing.

| Exhibit and page | Material differences still requiring analyst review |
|---|---|
| Baldwin, Perella Weinberg, C6 p10 | The deal-price line survives. The separate commentary column explaining broker selection and tax attributes is absent. Restore the rationale alongside each method. |
| GUESS, Solomon, C1 p18 | Splitting the public-company range by metric changes presentation. The 52-week range and implied EV scale disappear. A single premium estimate appears twice as low and high. Render a single point. Reconcile the close of 13.47 with the drafts’ derived 13.46. |
| Clearwater, PJT, CII p5 | The original shows unaffected, VWAP and agreed deal lines plus a TEV column. Both drafts omit those overlays and the column. Restore them before interpreting the offer. |
| Utz, Citi, 16CXXV p11 | The transaction line survives but the current-price comparison and implied firm-value and multiple columns disappear. Restore them and reconcile trading-window dates. |

The replay deliberately leaves source content intact. Changing those claims would require a separate evidence-backed drafting pass and rerender.

## Seven blocked attempts

* Soho House, Morgan Stanley, 16CII p18, twice. The receipts use unsupported floor or round calls. The drafts also substitute peer statistics for the bank’s two-case valuation bridge. Keep arithmetic validation in place.
* KORE, CXII p15, twice. The original 2026E EBITDA low is nonmeaningful. The specs use n.a. and the renderer calls float. A zero would invent an endpoint. A one-sided representation needs explicit support.
* FONAR, CIV p10, once. An unwrappable cell returns None and the table layout calls len on it. A retry at smaller allowed sizes should precede a clear fit error. The spec lacks the original annual cash-flow series.
* IHS, J.P. Morgan, C3 p7, once. The ten-row labelled bridge exceeds panel space. The bank uses a detailed forecast above smaller sensitivity tables.
* Distribution Solutions, William Blair, CVIII p32, once. The assumptions exceed the one-line subtitle slot. The bank separates methodology bullets from the percentile table.

## Reproduce locally

Requires the original ignored H25-GPT files, corpus, macOS sips and LibreOffice. Supply an unused output directory name. The script stops on any changed historical failure, package part or task set. Only recovered slides go through LibreOffice again. Local final artifacts are in corpus/research/replay-b.

```sh
.venv/bin/python -m pytest tests/test_render_replay.py tests/test_render_pptx.py -q
.venv/bin/python scripts/research_render_replay.py replay-next
```
