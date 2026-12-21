# Does the AI-look judge measure what we need?

## Plan before scoring

1. Test paired ranking, tied scores and exclusion of same-deal neighbors in tests/test_research_judge.py. Use scripts/research_judge.py on the first complete 35-task HTML block, both saved judgment passes. Do not change the live benchmark or compare routes. The filings are reference examples with unknown authorship.
2. Compare the two-pass mean AI score to 0.5 on each subject. Count threshold changes and pair-order reversals within a pass, separating ties. Count generated slides preferred in all four board choices despite scoring more AI-like than their references. Evaluate paired discrimination with half credit for ties.
3. Test whether templates recur across unrelated deals. Use 32 by 24 grayscale ink grids, cosine similarity to the three nearest examples per class outside the current deal, then subtract reference similarity from generated similarity. Repeat with the outer 15% on all sides removed and with same-bank neighbors excluded. As a simple ensemble, decide only where the AI score and full grid both choose the same member. Report coverage, wrong choices and limits. No tuning or model calls.
4. Run the full test suite. Keep aggregate findings in this report and leave all slides and per-example data outside version control.

## First results

On 35 paired exhibits from 12 deals, the generated page scored more AI-like than the filing in **35/35** pairs. At a fixed threshold of 0.5, only **11/35** generated slides and **0/35** filings crossed it. Seven generated slides changed sides between passes. Treat the output as a relative comparison. A value of 0.25 does not demonstrate a 25% probability.

In **12/35** pairs the same model preferred the generated slide for a board in all four comparisons. In 70 within-pass order reversals, 38 favored the filing twice, 26 favored the generated slide twice, and six favored whichever page came second. No ties. A preference for the second item in those six cases could reflect sampling noise. Neither preference nor detection has been calibrated on bankers.

All four visual grid comparisons also ranked **35/35** correctly. Agreement therefore selected all 35, adding no evidence of improvement. This could be an easy fingerprint of the rendering pipeline, typography, wording, density, branding or the common prompt. Even the center crop includes table and text structure. Do not ship a detector on this evidence.

## Follow-up plan

Freeze the first HTML block as the only neighbor library. Apply the same score to other generated samples with their matching filed pages while excluding the query deal and bank. Compare a simple ink-only baseline. Also report how often the standalone zero-margin grid decision would label filings as generated. These are repeated tasks on seen deals, not a fresh holdout. This test concerns transfer of a measurement, with no decision on benchmark routes.

## Transfer result

The fixed full-page grid ranked the generated page higher on 68 of 90 additional pairs (75.6%). At a zero cutoff it flagged 52/90 generated and 19/90 filed appearances. In the initial block it flagged 35/35 generated and 7/35 filed. Mean darkness alone was greater on 25/35 and 31/90 generated pages respectively. All 90 follow-up pairs reuse tasks from the original 35. Treating the 19 flags as 19 distinct filings would overstate the evidence. Use a grid distance to prioritize comparisons, never to reject pages automatically.

Reproduce from the project root with Pillow, NumPy and the local benchmark outputs using `python scripts/research_judge.py`. The four run markers, first two judgment logs, images and task records are required. The script reads local files only.

## Blind pilot protocol

Sample one task per deal from the ordered set R using Python random.Random(81), shuffle those 12, and use first-round HTML for the first six and filed pages for the rest. Save anonymized RGB PNGs at 1152 pixels wide, with aspect ratio preserved. Continue the same generator to independently shuffle a fresh ordered list of 12 indices for each of three fresh OpenAI sessions. Give each reviewer the entire set in its own order. Ask for generated-looking, conventional filed-looking, or unsure. Ignore brand identity and rendering quality. Request a localized cue, a plausible alternative explanation and a separate first edit. No suggested tells or examples. Accept a label with two identical non-unsure votes, abstain otherwise. Compare with the current mean score threshold on the same 12. This is a pilot with correlated judges and visible brand names. The label denotes the source bucket only.

## What the blind reviewers noticed

The three reviewers unanimously matched all 12 source buckets. Applying the existing 0.5 cutoff to the saved mean scores matched 9/12, missing three generated examples. The new reviewers saw a batch, while the original judge saw isolated pages. This comparison cannot isolate the prompt effect. Every reviewer got the first set right independently, so there is no evidence of a majority-vote advantage.

The generated examples had conspicuous problems. Reviewers pointed to source notes crossing a valuation row, forecast grids populated almost entirely by missing values, and footnotes referring to the supplied summary. References received praise for selective superscripts, stub periods and qualifications attached to the exact metric. Reviewers also found legibility issues in filings.

Across 125 rendered outputs, **90 contained language referring to supplied material** under a broad text search. We searched for “supplied” or “provided” followed in the latter case by materials, summary, excerpt or information. We also screened for three or more occurrences of ND, N.D., not provided or not disclosed. All 16 matches on the second check were also in the first group. Native text comes from its generated word proxy. This is a diagnostic on generated text, without a matched filing text baseline. A phrase such as “not supplied” might be legitimate. Never remove a disclosure to improve this score.

For a second pilot, remove the first 12 task IDs and outputs hitting either text screen. Use seed 82, one remaining example per eligible deal in block and filename order, shuffle, and use four generated slides and five filings. Use three new sessions. Majority matched 9/9 with one individual abstention. Three generated slides had collisions near the source line. The fourth had numbered notes [2] and [3] with no corresponding visible markers in the table. This is still an easy sample. The panels shared a model family. The underlying filings and visible brands may have been familiar. No human reviewers participated.

## What to change in the judge

Keep the benchmark frozen. Use the following as a separate candidate prompt for a blind first pass.

> Review each banking exhibit independently. Does it look generated, conventional for a filing, or uncertain? Ignore brand identity, resolution and compression. Locate a specific cue and give a plausible alternative explanation. Separately state the first concrete edit you would make, or none.

1. Check visible defects before scoring style. Reserve space for notes and require each numbered note to point to the intended item. Allow general source notes. Report the object and location. Rerender after edits.
2. Assess house style against same-purpose precedents. Measure rendered table type against neighboring labels, numeric alignment and selective emphasis. Penalize a repeated structure only when it obscures the transaction or differs without a reason. A dense appendix can be appropriate.
3. Ask what the slide establishes. Trace the key figure to its source, time period, unit and assumptions. Replace vague source references with verifiable citations when available. If data are missing, retain the limitation, consolidate repeated empty cells where meaningful and escalate incomplete analysis.
4. Preserve distinct results for perceived automation, template fit, presentation quality and factual support. Never infer authorship or allow a visual vote to approve a financial claim.

The [technical feedback](2026-12-21-tech-judge.md), [banking feedback](2026-12-21-banker-judge.md) and [repository review](2026-12-21-judge-repos.md) emphasize 2026 sources. A [September 2026 workplace account](https://thepromptainewsletter.substack.com/p/prompting-the-rebrand-of-ai) links compressed typography and a missing narrative to AI impressions. Its informal five-person discussion does not justify a universal type cutoff. A [May 2026 study of edited teaching slides](https://arxiv.org/abs/2605.13532) found students struggled to distinguish sources. [Research on simulated design preferences](https://arxiv.org/abs/2605.18311) gives another reason to check judgments against actual users.

## Human calibration

Run `python scripts/research_review.py` with Pillow to build corpus/research/judgepilot/Review.html. Open locally. The file includes 21 public-source exhibits, randomized each session, and collects reviewer role, impression, presentation quality and a localized comment. It never sends data. Save responses at the end and keep answer-key.json separate. The order is hidden, visible branding remains, and the cases are development examples. Do not reuse trained reviewers on these pages as a validation set.

Next test on unseen deals after correcting the obvious defects. Include clean generated pages and flawed filed pages, plus matched edits with only the footer, evidence wording or type scale changed. Ask different reviewers to see each version. Compare banker and technical responses separately, reporting agreement, abstentions, false flags and missed required edits per deal. Score circulation readiness only after reviewers have source material. Until then the pilot measures source discrimination on these examples.
