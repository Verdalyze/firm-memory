# H25 cross-review | GPT side, pending manifest

## Status and decision

Design agreed in a research exchange. The original GPT outcomes and [coverage analysis](H25-GPT-coverage.md) are known. Only new ratings can be prospective. No scoring until the fresh source manifest and scoring implementation are frozen in a separate commit. This study can flag a reviewer-dependent ranking for blinded human review. It cannot switch the default renderer or isolate self-preference from other differences between reviewers.

## Inputs and ownership

Codex owns the GPT review of the fresh public Sonnet outputs. The other session owns its own ratings. Preserve the original four interleaved runs per generator on the fixed 35 tasks across 12 deals, including failures. Require a score-free manifest of task, accession, source, rubric, run, model ID, prompt version, image and HTML hashes, route and missing reason. Verify hashes against the local public corpus and match bank pages across generators. Record any sibling accessions before freezing. Treat related filings as one deal. Stop on a mismatch. No regeneration or replacement using recovered layouts.

## Comparison

Use the [original GPT settings](../2026-12-21-h25-chatgpt.md), seven unchanged jobs per pass, two passes per candidate on identical images, reversed pair order and judge-specific real content calibration. Keep route, generator, file names, prior ratings and failure flags out of reviewer prompts. Verify exact job keys and image identity. Reuse GPT real calibration only if reference hashes, rubric, prompt and model match. Stop on quota, model drift or incomplete responses. Preserve partial results separately. Maximum 1,960 candidate jobs and 35 real calibrations for the new GPT arm. Never run the historical driver for this study.

## Analysis

Primary outcome per generator is the GPT native minus HTML AI score contrast minus the corresponding Opus contrast on identical tasks. Average ratings across passes and runs within task, then tasks within deal, then weight deals equally. Use the shared complete task intersection across all four cells. Report the waterfall and each separate cell, with all-attempt endpoint sensitivity by generator and judge. Report raw deal contrasts and a paired percentile interval from 4,000 deal resamples with seed 0, retaining all observations in each sampled deal. No vote pooling.

Flag a meaningful reviewer difference when its magnitude reaches 0.05 and the interval excludes zero. Report sign reversals separately. An interval spanning zero is inconclusive. A difference smaller than 0.05 across its whole interval would argue against a material reviewer effect on this sample. Secondary checks include calibrated omissions, order disagreements, flaws per 100 words and equivalent analyses on each generator's own complete tasks. Missing exports can hide hard pages. Do not infer accuracy from favorable style scores. Document deviations and save results separately.

### Amendment 1, before cross scoring

The other reviewer's local report at 838b007 defines the opposite sign. Preserve each original sign in its report, and explicitly negate the Opus-minus-GPT version when comparing to this document. Report registered task types at assignment, generation and intersection. A native layout family is a separate variable.

Following feedback in the research exchange, include a secondary scale check. Within the same eligible tasks, divide each reviewer's contrast by their HTML candidate minus filed-page AI separation using only the HTML jobs, averaged by task then deal. Report the signed denominator, leave-one-deal-out range and an undefined ratio at zero. Flag any sign instability and avoid interpreting an unstable ratio. The two reviewers can differ in their use of the probability scale even if they rank the pages identically. The GPT historical denominator was already inspected before this amendment.
