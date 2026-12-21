# H25-GPT | Do spacing repairs transfer to the second HTML attempt?

Exploratory transfer check on development data. Prior work inspected first-run geometry, both runs' aggregate judge comments and a few unstable examples. The same 35 tasks appear in each run. The second run is a new generation of the same briefs.

Use the existing layout_audit checks unchanged. Measure visible text collisions and crops in both runs. Compare the first run's best combination (auto cell height and vertical padding at 55%) with each change in isolation. Count only repairs meeting original line and character safeguards. Report successes among warnings and unresolved warnings per 35 pages. Check how often using the second draft unchanged fixes a first-run collision and how often both drafts fail. Reconcile with repeated AI explanations and structured flaw categories. Treat geometry as a signal, not perfect labels.

The decision is whether a future visual review should start from local layout repair or regenerate an entire page. No production behavior or archived slide changes. Repeated failures or a local repair moving text over a chart should count against the heuristic. Use stored candidate files offline. A fresh deal sample is required to test generalization.

### Archive extension

After the two GPT HTML checks, test the same geometry rule on archived 19–20 December HTML generations. Include the historical nopack, v3, v3b and v4 runs. Exclude perturbations, the interrupted H25 block, new data and files without original PNG sizes. Record empty detections separately. Use original data only. Deduplicate exact HTML at identical size. Count failed measures, changes in the five original spacing modes, and how often each combination alone succeeds. This is an exploratory transfer check on repeated briefs from a different historical generator. Some of these files informed the initial rule.
