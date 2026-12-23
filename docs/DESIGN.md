# How Firm Memory works today

A firm can give an agent reviewed writing and formatting instructions derived from edits to past deliverables. The agent still needs the current transaction evidence. The local learning workflow, public research benchmarks and slide generators can run separately. Running one does not run the others.

## From a folder to an approved standard

1. Ingest native PowerPoint, Word and Excel files locally. A first-level folder identifies a matter. Version grouping, edit alignment and reviewer attribution are estimates. Review grouping errors before treating repetitions as independent evidence. Optional SharePoint sync downloads versions into a local mirror.
2. Grade detected changes. The implementation multiplies role, survival, explanation, recurrence and recency factors. Recency uses the newest version in the store by default. An unrecognised role gets a fixed weight. These are heuristics. The role file maps people to roles and does not provide a weight editor.
3. Select recurring patterns. The default threshold is two deliverables and at least a quarter of eligible **edited** deliverables. Eligibility depends on file format. For defined opposite pairs where both reach the candidate minimum, one direction needs twice the summed grade of the other. Rank by eligible share, breaking ties with summed grade. Final files with no graded edits contribute no vote to this calculation.
4. Draft readable rules and masked examples. The local rules route uses templates. Optional external drafting sends selected pattern names and aggregate counts before approval. Review whether the suggested text follows the actual evidence. Local review now shows how many ingested deliverables had graded edits. The count describes coverage across all formats and can differ from a particular rule's denominator.
5. Inspect examples, uncertain redactions and the diff. Approve the reviewed draft hash. Exported text, skill and examples are snapshots. New edits require ingestion, a new draft and approval. A connected MCP server checks the latest approved export on each firm-content request. Update manually copied instructions separately.
6. Request a work brief. Evidence and analysis give task instructions. Design and review also retrieve approved rules when available. In independent mode the agent supplies its own exhibit plan. Public layout examples and the visual library are separate tools. The connected agent must execute the instructions and verify the output.

The standard is shared by the store's audience. Automatic partner-specific layers, reliable recovery of review intent from final files alone and a continuously learned template for every firm remain research goals. Extracting a profile from page images is a separate experimental route.

## Deployment boundary

Read [Security and deployment](../SECURITY.md) before ingestion. Only combine matters whose intended readers may share a standard. The server does not enforce SharePoint permissions per exemplar. Use isolated stores and authorized clients. Approval checks consistency and selected disclosure risks. They cannot authenticate the reviewer or prove all sensitive text has been removed.

## Generation and evaluation

The public cross-bank pack, approved firm rules and current source ledger serve different purposes. The five-slide deck command takes a pack explicitly. It does not automatically consult the MCP server. HTML uses slide one as a template. The native route generates specifications and uses a common renderer. Editable shapes do not imply an embedded workbook.

Follow the [reference workflow](reference-book.md) for new deal studies. Keep reference-visible work, independent generation and historical blind runs separate. Report failed renders alongside successful ones. Check the exported page against the source by entity, period, sign, unit and basis. A numeric token check alone cannot verify those relationships.

Report visual similarity, factual accuracy, quality of reasoning and human preference separately. A relative style score can exceed 100 or fall below zero. The variant selector now omits its style contribution when the external reference distance is no larger than the within-book distance. Always retain the raw distance. Human calibration and broad gains over a no-memory baseline remain open questions.

See the [pipeline review](research/pipeline-review.md), [technical replay](research/pipeline-evidence-audit.md), [research queue](research/queue.md) and [original decisions](adr/). Historical proposals document intent. The current operating instructions take precedence.
