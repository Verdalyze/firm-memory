# Replayed edits and approved rule exposure

23 December 2026. Offline regression work following the [evidence audit](pipeline-evidence-audit.md) and [independent pipeline review](2026-12-23-codex-pipeline-review.md), findings 29 and 6. These are synthetic controls on specific code paths. They do not estimate how often client files contain duplicate edits or confidential text.

## Which changes count twice?

`standard.rules_from` counts a complete graded JSON record once, ignoring dictionary key order. Distinct matter, version, slide, event, grade or other metadata keeps rows separate. `standard.exemplars_for` fills each rule's example slots with distinct before/after pairs **after** masking. Identical text across two matters can still count as two supporting events.

Reproduce with `PYTHONPATH=src .venv/bin/python scripts/kestrel_memory_probe.py`. The initial synthetic pair has grades 1 and 0.9 in two matters. Repeat the higher grade row without changing any field.

| Extra copies | Grade sum before | Grade sum after | Distinct examples before → after |
|---:|---:|---:|---:|
| 0 | 1.9 | 1.9 | 2 → 2 |
| 5 | 6.9 | 1.9 | 1 → 2 |
| 20 | 21.9 | 1.9 | 1 → 2 |

A separate test starts with two size increases and two decreases. Replaying one decrease 20 times now leaves a tie. This does not change the eligible-deliverable denominator. In `scripts/audit_rule_support.py`, a title change on two matters still passes with 38 final-only or unchanged matters and fails when the other 38 have a different observed edit. Interpret coverage relative to histories with observed edits.

### Why equality alone failed

Two text runs on the same slide can undergo the same font edit. Previously those records could be identical, so the initial replay filter collapsed real edits. New ingestion adds an occurrence number on subsequent identical changes within a slide transition. Repeated tracked Word revisions use occurrence order within a version so an unchanged pending revision is counted once across versions.

To check grades, generate two matters each with two PowerPoint versions and one slide. Give each body run a distinct segment label. Change every run from 13 pt to 12 pt, ingest, then supply the graded ledger twice.

| Runs per matter | Original edits | Exact filter alone | With occurrence tracking | Grade per event | Final sum |
|---:|---:|---:|---:|---:|---:|
| 1 | 2 | 2 | 2 | 0.18 | 0.36 |
| 2 | 4 | 2 | 4 | 0.18 | 0.72 |
| 12 | 24 | 2 | 24 | 0.18 | 4.32 |

**Existing stores** lack occurrence numbers where older ingestion emitted identical records. Drafting again can undercount genuinely distinct events in those stores. Re-ingest from the original version history to restore the distinctions before comparing support. Existing approved exports remain unchanged. For identical Word revisions, order and multiplicity cannot establish identity if an old revision disappears and an indistinguishable one replaces it.

### Copying files is a separate problem

Two matters each with a title edit yielded two edits. An adjacent identical copy of the first matter's final file added a version and no edits. Propagating the same title change across 12 slides of both matters gave 24 distinct edits. Cloning a complete matter under a new name gave three edits in three matters. These results were unchanged after repair. A repeated template action may still dominate grade totals. No lineage inference or independent-reviewer count follows from these controls.

## Restricted MCP surface

Use `firm-memory serve --firm "Example" --store STORE --rules-only` for the restricted stdio server. Only `rules` and `work_brief` are exposed. It emits built-in rule wording without counts, examples or library tools. Custom rule prose, arbitrary pattern text and ambiguous sections fail verification when rules are requested. A valid standard with a non-template rule can therefore be unavailable in this mode. The standard itself remains on disk. The default server, draft process, approval and existing exports are unchanged.

The offline demo produced 58 edits and five rules. A second synthetic approved-format fixture placed 100 distinct lowercase aliases in the example sections. Full-mode `house_standard` and `exemplars` each returned 100, and ordinary `rules` returned zero. The restricted server returned zero aliases through `rules` or any of the 72 stage × mode × topic combinations for `work_brief`. All five rules remained available. This is an output-surface check. It does not demonstrate anonymization, protect stored files, or prevent inference from rule selection and order.

## Verification scope

Run `.venv/bin/python -m pytest -q tests/test_{grade,ingest,word_excel,versions,standard,standard_flow,serve,mcp,mcp_privacy}.py` from the repository root. The focused run passed 138 tests. The synthetic Office and alias probes were local scratch scripts under ignored `corpus/research/pipeline-audit/{dup,runs,privacy}.py`. The committed regression tests cover replay, event identity, masking, restricted tool discovery, queries, invalid sections and firm checks. No client files or live model calls were used.

## Follow-up 1. Can identical files reverse a preference?

Yes, under the current folder-based matter definition. This experiment uses physical file copies at ingestion, separate from repeating ledger rows. In all seven conditions the number of unique ordered file pairs was six. No new change to a title occurred after the initial six histories.

| Extra copies of one lengthening history | Matter folders | Lengthen grade sum | Shorten grade sum | Direction selected |
|---:|---:|---:|---:|---|
| 0 | 6 | 0.36 | 1.20 | Shorten |
| 1 | 7 | 0.72 | 1.20 | Neither |
| 2 | 8 | 1.20 | 1.20 | Neither |
| 3 | 9 | 1.50 | 1.20 | Neither |
| 4 | 10 | 1.80 | 1.20 | Neither |
| 5 | 11 | 2.10 | 1.20 | Neither |
| 6 | 12 | 2.40 | 1.20 | Lengthen |

Replication recipe using `firm_memory.pptx_write.make_pptx` and local temporary directories:

1. Create six matter directories m0 through m5. Put one-slide `Board v1.pptx` and `Board v2.pptx` in each. Use body text “Segment j” with j replaced by the directory number, unchanged within a pair. Set creator and last modifier to Analyst and modified time to 10:00 UTC on January 1 and 2, 2026 respectively.
2. In m0 and m1 change “Revenue” to “Revenue by segment”. Reverse the change in m2–m5. Use no role overrides.
3. Ingest into a fresh store, read `edits.jsonl`, sum grade by pattern and call `standard.rules_from(rows, [])`. Repeat after each of six byte-for-byte copies of directory m0 into a new sibling directory. Count distinct ordered pairs of SHA-256 file digests across directories.
4. As a diagnostic only, create a fresh input tree retaining one folder per digest pair from the 12 folders and ingest again. This restores the original shortening rule with 1.20 grade across four matters. Filtering the six known copies from already graded rows also restores the winner here, but leaves the two remaining lengthening grades at 0.30 each instead of 0.18 each.

`grade_edits` adjusts each event for recurrence before the rule filter runs. The copied histories have distinct matter and version paths. The ledger replay filter correctly treats those rows as distinct under its contract. **Proposed remedy:** flag repeated ordered source-version pairs within one firm before grading. Keep the original matter attribution and request lineage evidence from the ingest source, such as stable IDs for a file and its versions. Compare support with each suspected family counted once, recomputing recurrence and the denominator. Surface rule reversals for review. Shared bytes alone cannot establish that different matters share a reviewer decision. Resaved files can also differ bytewise despite a common origin. No automatic merge was enabled.

## Follow-up 2. Which approved rules does the restricted server refuse?

An independent reviewer ran seven synthetic stores through `grade.pattern`, local standard drafting and approval, and the restricted tool functions. Use three simulated deliverables per edit pattern. Empty rules yielded the no-match response. A shortening rule alone and shortening with table-row additions both passed. Four valid chart-bearing sets failed:

- Bar chart to line chart alone.
- The same chart change with title shortening.
- The same two rules with table-row additions.
- Bar chart to an unfamiliar chart type normalized by grading to “other”.

In every chart case the entire rule list and the design and review briefs were unavailable. Evidence and analysis briefs still worked. This is a usability cost of the strict allowlist. Reapproving the same content cannot resolve the rejection. A candidate follow-up is to validate chart transitions against the finite chart vocabulary in `grade.py`, including the explicit other and none cases, and return a distinct unsupported-rule error. Test valid mixed standards and arbitrary chart strings before relaxing the filter.

## Follow-up fixes after the counterexamples

New ingestion compares ordered file digests in memory. Each exact history after the first adds one to the local repeated-history warning. The approval page warns before a reviewer accepts inflated support. The count includes single-file histories and does not compare metadata supplied outside the file. The digests are discarded. Matching only the last version did not trigger the warning in the control. Files re-saved with different bytes can evade this check. We deliberately preserve the separate matters and their grades. A warning does not resolve duplicate lineage.

The restricted server now accepts chart transitions whose two sides consist of known chart tokens from grading, the normalized token “other”, or the standalone absence marker “none”. Four tests cover a simple transition, no starting chart, an unfamiliar type mapped to “other” and multiple charts. All four returned the intended rule and rejected an added arbitrary alias. The refusals above refer to the initial implementation. Ambiguous Markdown and free-form model instructions still fail closed.

An additional CLI check sent newline-delimited JSON-RPC through the installed `firm-memory serve --rules-only` entry point on a temporary demo store. The server listed two tools, refused all five excluded tool names, returned five fixed rules, and supplied those rules only in design and review across 72 brief requests. The Word masking test now expects three raw examples to produce two distinct masked pairs. The synthetic probe still retains its one local example and neither marker entered the drafting prompt.
