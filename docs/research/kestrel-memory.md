# Project Kestrel and the risk of counting copies as preferences

December 22, 2026. Exploratory work with two independent parts.

## Original deck

Kestrel is an invented North Carolina HVAC acquisition. No target page, bank deck or deal text supplied the content. The [earlier design observations](2026-12-22-page-anatomy.md) informed the wordmark position, blue subtitle, pale totals and project footer. The fictional boutique has its own identity. This is an authored example, with no measurement of bank fidelity or claim that the automated product can reproduce it.

The independent calculation at $63m matched the 19.41% return, $65.30m ceiling at 18% and $62.91m standalone valuation. The $72m seller case earns 14.38%. Model assumptions include a five-year cash sweep and no tax credit for integration costs. The $0.99m savings threshold holds other base assumptions fixed.

Run scripts/kestrel.mjs from a private build folder with the local Artifact Tool packages and SKILL_DIR, RUNTIME_NODE_MODULES, RUNTIME_PYTHON and a new FINAL basename. Create a sibling final folder first. Export through LibreOffice with the Homebrew font configuration. Reviewed 20 pages including the three-category chart after correcting its legend and the payback line after removing interpolation. Eight-decimal chart values avoid workbook serialization mismatches. Charts store editable snapshots. Changing a cell does not recalculate the rest of the deck. Desktop PowerPoint remains untested.

## Memory experiment

The [retrieval review](memory-retrieval.md) raised a concrete question about repeated evidence. [Consolidation](memory-consolidation.md) suggests testing a rule together with scoped examples. The [AI review](memory-agents.md) distinguishes retrieving an example from correctly applying it.

Run `.venv/bin/python -m scripts.kestrel_memory_probe`. Two synthetic graded title edits from different matters have the same pattern and different final text. Inject exact copies of the higher-ranked row before learning. Compare the current rule and example selectors with one diagnostic that collapses identical edit keys.

| Extra copies | Supporting matters | Current grade sum | Distinct examples in two slots | Grade sum after deduplication | Distinct examples after deduplication |
|---:|---:|---:|---:|---:|---:|
| 0 | 2 | 1.9 | 2 | 1.9 | 2 |
| 5 | 2 | 6.9 | 1 | 1.9 | 2 |
| 20 | 2 | 21.9 | 1 | 1.9 | 2 |

A copied edit can displace the second example without increasing matter support. This tests selection after grading. It does not establish that file ingestion creates duplicate rows, that an exception would be handled incorrectly, or that independent reviewers agreeing on a change should be collapsed. Production behavior is unchanged. Next compare genuinely independent approvals against identical copies with matching lineage, including conflicts and withdrawn instructions.
