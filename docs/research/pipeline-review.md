# Firm Memory pipeline review, 23 December 2026

**The main product test should be whether a team receives a complete, correct deck that reflects its approved instructions on a new matter.** A rule recovered from a simulator, a close visual match and a successful page export each answer a smaller question. We have not established that the complete workflow beats an equally resourced agent without memory.

## Scope

Exploratory retrospective. Indexed 486 visible assistant text blocks from the available main Claude Code project session (19–23 December), screened the 861 commit subjects reachable at local revision `a7a5189`, checked other branches for distinct research lines and traced selected claims to implementations, protocols and saved outputs. The project session, separate task histories and Git commits have different boundaries. This was a targeted replay, not manual review of every diff or every subagent transcript. Some branch histories are rewritten copies. The author field alone cannot assign work to a particular agent. Sealed rating data was left alone. No provider calls or real client histories were required. Local conversation text, deal images and caches stay out of Git.

## What changed between proposal and implementation

| Stage | Evidence and limitation | Action |
|---|---|---|
| Ingest and version | [Native Office](../adr/0002-parse-native-office-files.md) and optional Graph sync produce a local history. A final file can contain tracked changes, but a folder of untouched finals supplies no edit votes. | Show coverage before approval. Check version grouping and reviewer roles on a sample. |
| Infer preferences | [Rule recovery](2026-12-20-rule-recovery.md) uses simulated histories. [Replay](memory-replay-audit.md) shows that copying objects can alter direction. | Distinguish breadth across matters from edit volume. Test old templates and reviewer disagreements separately. |
| Draft, approve, serve | The [original policy](../adr/0001-only-the-approved-standard-leaves-the-firm.md) promised inherited access control. Current deployment relies on store isolation. Model drafting is optional and transmits aggregate counts before approval. | Corrected deployment guidance. No new access-control mechanism. |
| Use approved guidance | The standard can contain approved prose that the old MCP rule parser ignored. The deck command takes an explicit pack. An MCP brief provides instructions, not execution. | Fixed silent loss of approved rule text. Verify agent compliance separately. |
| Extract and retrieve | A shared title detector can reproduce its own errors. A repeated filename suffix defeats a position tiebreak. | See the [technical replay](pipeline-evidence-audit.md). Keep the revised title search experimental until independent word-level labels are available. |
| Compose and rank | [Wave 5 AG](2026-12-23-wave5-ag-integrate.md) left 214 of 478 frames with zero valid picks. A relative style scale sometimes ranked larger distances higher. | Suppress the normalized term for invalid anchors. Preserve raw distance and count missing frames. |
| Verify | The AG token test missed six controlled changes, including wrong units and swapped associations. Historical pair judges saw a reference. | Corrected the AG summary. Require independent source-to-export checks before describing numbers as verified. |
| Evaluate the deck | AUTO uses prepared content frames, multiple profiles and two canvases. It does not measure autonomous research from raw filings or a human banker's acceptance. | Report all requested frames and the number of complete decks alongside visual metrics. |

## What the new tests demonstrate

### Same title edits, different rule

Run `PYTHONPATH=src .venv/bin/python scripts/audit_rule_support.py`. Two fictional matters receive the same topic-to-sentence change. Other matters have only a final, two unchanged versions, or two versions differing by a source note. The table shows deliverables with graded edits and whether the title rule appears.

| Total | Finals only | Unchanged pairs | Other edit |
|---:|---:|---:|---:|
| 8 | 2, yes | 2, yes | 8, yes |
| 9 | 2, yes | 2, yes | 9, no |
| 40 | 2, yes | 2, yes | 40, no |

The threshold operates on edited files. Counting all finals as negative votes would also be unjustified. We added a local review count without changing the decision rule or disclosing it in the exported standard. Next vary whether the unchanged titles already comply. Measure false endorsements separately from missed rules.

### What reaches the agent

In `tests/test_standard_flow.py`, two fictional PowerPoint histories pass through ingestion, a stubbed draft response, masking, approval and the actual MCP tool functions. Six formats include numbered lists, bullets, parenthesized numbering, plain prose, headings and mixed prose with numbering. Before the fix the full standard contained the test text in all six, but none returned it on a rule query. Numeric masking turns list numbers into `[X]`. The parser now preserves the section until the exemplar boundary. Both instructions reach all 36 design and review combinations (six formats by three modes by two stages). This is deterministic transport coverage. It says nothing about downstream model compliance, quality of drafting or a live client connection.

### Which autonomous runs finish?

Replay with `python3 scripts/audit_auto_completion.py PATH_TO_BENCH/best`. The input is the separately developed AUTO-bench baseline (local subject “AUTO-bench: baseline results (wave 5 AG best, dev and held-out)”, revision `2c49221`). Match saved plan entries by content, verify page and fallback counts against the score file, and count the entire deck as incomplete if any frame is missing. A flagged page has a recorded collision or overflow. These flags are imperfect. Fallback pages count as delivered.

| Split or group | Drawn / planned | Complete decks | Complete without recorded flags |
|---|---:|---:|---:|
| Development | 202/224 | 20/24 | 16/24 |
| Held-out baseline | 176/216 | 14/24 | 11/24 |
| Bumble | 59/80 | 3/8 | 0/8 |
| Mix-1 | 47/64 | 4/8 | 4/8 |
| Surgery | 70/72 | 7/8 | 7/8 |

These are three held-out content groups crossed with four profiles and two formats. The 24 variants are dependent. All 14 flagged held-out pages were in Bumble. The Goldman Sachs profile accounted for 27 of 40 missing frames. This does not identify a causal role for the bank's template. Inspect the implementation's fit constraints first.

Within 12 matched content/profile pairs, four passed both canvases, three passed only 1600×900, none passed only 1056×816, and five passed neither. An oracle choosing one canvas per deck could achieve 7/12, the same as always choosing wide here. More pages rendered wide, but 44 of 99 used fallback versus 17 of 77 on the other canvas. A client may also require a fixed format. Test the five failures at fixed size before adding a size chooser. These data are development evidence for future interventions.

## Next decision

Run the same new transactions with no house rules, approved rules alone, and approved rules plus scope and counterexamples. Hold agent, time budget, renderer and evidence fixed. Require every requested claim, source and qualifier on an exported page. Report missing and unsupported answers even when no page renders. Compare useful edits requested by independent reviewers, with firm-level grouping and no preference score substituted for factual checks. Use new transactions after tuning. This is a proposal, not a registered result.
