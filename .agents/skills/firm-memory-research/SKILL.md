---
name: firm-memory-research
description: Plan, run, reproduce or challenge Firm Memory experiments on M&A research, deal-book design, financial analysis, retrieval or judges. Use for research sprints and benchmark decisions, not routine slide edits.
---

# Firm Memory research

Work from the checkout. Read AGENTS.md, docs/reference-book.md and the latest relevant protocols and results in docs/research first. Respect the provider boundary. Keep the existing model-specific runs frozen.

For an explicitly requested no-reference experiment, keep exemplar retrieval off for authors. Use [the experimental handoff](../../../docs/research/question-first-handoff.md) only in the assigned guidance arm. Give all arms the same current evidence. Retain original source materials for external review where applicable and distinguish synthetic cases from transactions. Preserve a fact-only control. Keep personal feedback scoped to its reviewer.

## Establish what would change a decision

- Identify the user-visible failure, proposed mechanism, main competing explanation and smallest useful change. Distinguish source fidelity, analyst insight, editable structure, and banker preference. Choose one primary outcome. A gain in appearance cannot excuse a material error.
- For research questions, check the closest primary papers and their methods. Log the search date, queries, scope, selection and exclusions. Separate peer-reviewed evidence, preprints, practitioner feedback and untested ideas. Cite the specific source for each borrowed method. Never submit private inputs to external research tools.
- Label a quick iteration exploratory. For a decision experiment, copy the [protocol form](protocol.md) into docs/research/protocols using a fresh ID. Commit the plan and input manifest digest before computing outcomes. A local commit records order, without external registration. If scores were seen, mark that data as development. Log amendments separately and renew the holdout after tuning.

## Run a comparison that could disprove the idea

- Group by transaction family before splitting. Link aliases, sibling filings, amendments, duplicate images and revisions. Check adviser and template reuse. Document what the generator, retrieval index and reviewer can see. Give all open-reference arms the mapped original and full book. Never pool those results with frozen blind experiments.
- Block comparisons within the same deal. Hold evidence, time budget, model, renderer and fonts fixed unless under test. For two interventions, test neither, each alone and both. Estimate interaction as both minus the two singles plus baseline. Label adaptive searches exploratory. Record all attempts, including crashes, missing reviews and discarded alternatives.
- Give separate owners the evidence ledger, rendering and adversarial checks when parallelism is authorized. Keep test keys away from development. Have the verifier derive quantities from source rows independently. A majority of related model votes does not establish truth.
- Pair each intended improvement with a plausible failure. Try a missing source, a sibling page with the same title, a reversed sign, swapped labels, a stale workbook or a lost footnote. Verify intact controls too. Compare the actual PDF, slide objects and workbook. Record which failure types the test cannot catch.
- For preference tests, calibrate the [banker review instrument](banker-review.md), conceal arm names, randomize side and order, reverse a subset, record disagreement and retain ties. Separate model votes from banker ratings. Ask what the reviewer would edit and why. Do not claim client readiness without appropriate human evidence.

## Report and decide

Report eligible, assigned, rendered, verified and reviewed counts by arm. Include reasons and bounds for missing outcomes. Average within deal before comparing arms. Specify uncertainty at the independent unit and show raw pairs for tiny samples. Do not inflate sample size with pages, seeds or votes. Keep effect size, uncertainty and practical cost visible.

Rerun from the frozen inputs, compare outputs and record deviations. Store scripts, commands, environment, rejected changes and conclusions in a separate results commit. Keep local evidence and exports ignored. Distinguish supported, contradicted, inconclusive and invalid runs. State what ships, what stays experimental and what new data could change the decision. Preserve the old control. For an example see docs/research/protocols/R01.md.
