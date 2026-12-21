# H25 cross-review | Claude side, registered 21 December before any scoring

Mirror of [the GPT side](H25-cross-GPT.md). Claude Opus judges the four H25-GPT runs (gpt-6.1-sol generator) with the unchanged seven jobs per pass. The GPT side judges the fresh Claude block. Together they form a 2×2 of generator by judge. The historical GPT scores are known, so only these new ratings are prospective. Like the GPT side, this study can flag a reviewer-dependent ranking for blinded human review. It cannot switch the default renderer or attribute a difference to self-preference alone.

## Inputs

- Candidates: the 125 rendered images of `gpt-6.1-sol-xbank-v3b-{,native-}*` under `corpus/bench/h25-chatgpt`, with their HTML or word-list companions. Missing exports stay missing; no regeneration and no recovered layouts.
- Before any call, write an input-only manifest (no scores): task, accession, run, route, generator model id, image and HTML SHA-256, missing reason. Copy the files into a separate root, `corpus/bench/h25-cross-claude`, so no judgement is ever appended to the GPT archive. Stop if any copied hash differs from the manifest.
- Judge: `claude-opus-5-5`, pinned. A reply from any other model stops the run (llm.ask refuses it).
- Pass 2 judges a byte-identical copy (perturb rejudge after b8fc64a). Reversed pair order as in the original jobs.
- Calibration: the existing real-content scores were made with the `opus` alias at a time when the alias's model was not logged. The 35 real slides of set R are therefore rescored once with `claude-opus-5-5` for this study.
- Prompts never show route, generator, file names, prior ratings or failure flags. Same as the existing jobs.

## Order and budget

Run only after the fresh Claude block has finished judging. Maximum 125 × 7 × 2 = 1,750 candidate jobs plus 35 calibration jobs. A service stop pauses the run; resume within the same root (judging skips finished jobs). Partial results are reported as partial.

## Analysis

The same estimand as the GPT side: per generator, the Opus native-minus-HTML AI-score contrast minus the GPT contrast on identical tasks. Averaging goes passes and runs within a task, then tasks within a deal, then deals weighted equally. The interval is a paired percentile from 4,000 deal resamples, seed 0. A reviewer difference is meaningful when its magnitude is ≥ 0.05 and its interval excludes zero.

Secondary analyses:
- **Scale-normalised contrast.** Divide each judge's native-minus-HTML contrast by that judge's own separation between HTML candidates and real slides: the mean `ai_candidate` on HTML minus the mean `ai_real`, on the same tasks. Two judges can rank identically yet use different ranges of the probability scale; the raw difference would call that a reviewer effect.
- Each generator's own complete tasks, plus the all-attempt endpoint bounds per generator and judge (as in H25-GPT-coverage).
- Calibrated content, flaws per 100 words, order disagreements.
- No pooling of votes across judges.
