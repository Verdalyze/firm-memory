# From a dated estimate range to a reviewable exhibit

Exploratory engineering log, 22 December 2026. One reused public transaction and one invented workbook. No holdout, client trial or change to frozen model experiments.

## An analyst's workflow

A VP asks which forecast year deteriorated most since the last committee meeting. In Excel the analyst selects dates and the three fiscal years, confirms that values represent gross margin in fractions and chooses an approved house style. The local preview shows the dates, series identities, unit conversion, and basis point changes. A step is appropriate when an estimate remains in force until revised. For two observations use endpoints. For yearly actuals, avoid implying a sequence of analyst revisions.

In the proposed product, Excel owns selection, recalculation and confirmation. A local service owns the snapshot, source mapping, arithmetic and rendering. An agent can request the approved operation over MCP. PowerPoint owns review and insertion. Store layout conventions such as series order, line weights, date spacing and table treatment separately from deal values. Require affirmative promotion of a convention into firm memory. Never silently reuse another transaction's data. The hosted option could distribute versioned style profiles while a boutique runs the same renderer locally.

Test the refresh loop before broadening access. A reviewer clicks an endpoint to inspect its source cells locally. A workbook change flags the slide for review. Re-read all approved values on refresh, show a diff and preview a new slide alongside the old one, preserving analyst edits until acceptance. A calculation timestamp alone cannot prove the estimates are current. Require source as-of information, calculation completion and a fresh snapshot. Keep document identity, range, approved units, observation policy and version in a deal-local record. These are proposed features.

Microsoft documents [selection](https://learn.microsoft.com/en-us/office/dev/add-ins/excel/excel-add-ins-ranges-get), [worksheet events](https://learn.microsoft.com/en-us/office/dev/add-ins/excel/excel-add-ins-events) and [slide insertion](https://learn.microsoft.com/en-us/office/dev/add-ins/powerpoint/insert-slides-into-presentation). Reviewed these first-party API pages on 22 December for getSelectedRange, onChanged and insertSlidesFromBase64. Events would be a prompt to recheck. No Office host integration or event reliability test has run.

## Running the prototype

Use a trusted saved XLSX with a visible literal rectangle. The header must be Date followed by two or three distinct series names. Use strictly increasing ISO date strings (text) and decimal values. Specify fraction, number or usd_m explicitly. Choose effective for a complete series of changes, or snapshot for individually observed points with no connecting path. Dense snapshots are rejected if their dates cannot all be labeled. Formula cells, Excel date serials and missing observations in the rectangle are unsupported. For a local test, configure an MCP stdio client to launch the following with an unused output path.

```sh
PYTHONPATH=src .venv/bin/python -m firm_memory.chart_mcp Model.xlsx \
  --sheet Estimates --range A1:D13 --units fraction --timing effective \
  --title 'Gross margin estimates by fiscal year (illustrative)' --out Reviewed.pptx
```

1. chart_status returns the state and a random session revision for an unchanged selection. Ready means unchanged. Chart validation occurs during export.
2. Pass that revision alone to export_chart. Only the process launcher chooses paths, range, title and units. The separate memory server retains its own permissions.
3. The renderer checks selected literals against the launch snapshot before and after rendering. On change, inspect the workbook and restart with a new output. Existing outputs are never replaced. A change after the last check can still leave a stale snapshot. This is neither a file lock nor continuous monitoring.

The local process parses workbook XML, including shared strings and worksheet metadata. Only selected literals feed the renderer. Tool replies omit cells. The presentation itself contains sensitive values if they were selected. The launcher, arguments, file permissions and storage remain local trust boundaries. The revision is a freshness check, not user authentication. The current renderer uses fixed styling, editable paths and text, plus a native table for fractions. It has no embedded chart workbook, learned style selection, persistent source link or refresh button.

In the synthetic stdio run, 12 irregular observations per series produced seven displayed date columns and net changes of −400, −500 and −1,100 bp. Fractions display at up to 15 significant digits. In a separate in-process sweep, adding 0.0001 to each of 36 selected cells individually stopped 36/36 exports. Changing excluded J2 kept the same revision. Synthetic cases share a workbook. These are regression controls, not an estimate of reliability across firms.

## What the public reference actually supplied

[Centerview, Mister Car Wash, 16 January 2026](https://www.sec.gov/Archives/edgar/data/1853513/000119312526142359/d847314dex99c4.htm), printed p. 10, packet image 11, g847314g00g25.jpg. FactSet as of January 14. Revenue, same-store sales growth and EBITDA each show 2025E through 2027E. The 18 printed endpoints support changes but cannot identify all intermediate dates. In particular, the largest EBITDA cut was $23m for 2027E and the largest revenue cut was $100m for 2026E. Rounded inputs yield implied margin increases of approximately 86, 113 and 31 bp respectively. Preserve published margins separately.

* Reference-assisted study. We manually mapped panel limits, legend colors and printed endpoints. scripts/step_trace.py followed visible colored steps, flagging seven obscured transitions. The editable recreation leaves gaps. scripts/trace_coverage.py compared corresponding colored pixels within two pixels at 820 × 615. Macro recall across nine paths was 96.1% against 20.0% for straight endpoints. Reverse coverage was 99.9% against 29.6%. Markers, nearby labels and strokes can affect these scores. The result measures alignment on the development image. It cannot validate intermediate numbers, typography, transfer or preference.
* Independent author study. Three OpenAI authors received a common fact packet without the target visual. Rendering used same-deal style references. The old prompt produced three tables, encountered a Unicode minus issue and yielded no acceptable layout after one repair. Optional chart guidance yielded two tables after repair. Explicit endpoint guidance bundled with title and note constraints yielded two charts and a table. Initial fit failed, one repair yielded one layout, and the original request yielded two after scaling fixes. All three model reviewers preferred the side-by-side candidate to the first-ranked stacked version. Two preferred the separately edited analysis to the side-by-side candidate. Content varied. This is a ranking diagnostic, not a banker vote or causal prompt estimate.
* Earlier four layout variants exposed label collisions. The first gutter adjustment failed all four. Measuring occupied text and nearby taller columns cleared all four on replay. Later editorial changes prevent a controlled factorial comparison. A separate check found missing subtitles in five of nine historical G outputs. The receipt audit bound 30 of 40 cells explicitly and eight by inferred growth formulas. Two ambiguous margins remain unresolved.

Local ignored artifacts live under corpus/research/transfer5. Inspect Graph-comparison.pdf (including the rejected control), History.pptx, score.json, Model.xlsx and Reviewed.pptx. Re-run the pixel check from the repository root with a Python environment containing Pillow.

```sh
d=corpus/research/transfer5
PYTHONPATH=src:. python scripts/trace_coverage.py "$(head -1 "$d/map-boson.txt")" "$d/History.png" --control
PYTHONPATH=src .venv/bin/python -m pytest -q tests/test_chart_range.py tests/test_chart_mcp.py tests/test_step_series.py
```

Next evaluation should use untouched deal families and timed analyst edits. Measure correct values and units after refresh, preservation of manual edits, review time and blind preference separately. Include tied endpoints, staggered coverage, restatements, unit changes and stale formula caches. Reject any silent numerical error even if the slide looks closer to the reference.
