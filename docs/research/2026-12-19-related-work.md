# Related work: slide generation and evaluation (surveyed 2026-12-19)

Purpose: place the Firm Memory benchmark against existing work, and turn what others found into hypotheses we can test. Sources were read through Firecrawl (papers, READMEs) and in the browser (project sites). Claims below are paraphrased; see each source for detail.

## What exists

| Work | What it measures | How | Relevance to us |
|---|---|---|---|
| **SlideBench** (slidebench.org, 2026) | Whole decks, scoped by category (consulting, finance, …) | 3 judges from 3 model families, averaged, over rendered PNGs plus vision "briefs"; separate PPTX-editability track | Argues that text-heavy evaluation over-rewards topical inclusion: our H8. Uses multiple families to cancel single-model bias; we use Claude only. |
| **PresentBench** (arXiv 2603.07244) | 238 instances, about 54 checklist items each, 5 dimensions | Each checklist item judged in **a separate call** to reduce judge load; reports better human alignment than PPTEval | Our rubric asks all items in one call. Testable: H10. |
| **SlidesGen-Bench** (arXiv 2601.09487; repo yunqiaoyang/slidesgen-bench) | Content, aesthetics, editability | Content as a **QuizBank**: a model answers 10 multiple-choice questions from the slides alone. Aesthetics as computed metrics (colour harmony, contrast, clutter). Validated on 1.5k human preferences. | An alternative content measure that needs no rubric. Computed aesthetics are judge-free, so they could serve as a style measure independent of the AI-look judge. |
| **PPTAgent / DeepPresenter** (EMNLP 2025, ACL 2026; github icip-cas/PPTAgent) | Generation | HTML source → editable PPTX; **render, review the image, revise** loop; PPTEval judge | Same HTML-first medium as ours. Its reflective loop is a generation-side intervention we have not tested: H11. |
| **AutoPresent / SlidesBench** (2025) | Generation from instructions | Python-pptx code; reference-based and reference-free metrics | Reference-based scoring, like our pair judge. |
| **VLM-SlideEval** (arXiv 2510.22045) | Model judges as slide critics | Element extraction, **controlled perturbations** (geometry, style, text), narrative order | Our E2/E2b/E4 belong to this family. They find only partial consistency under perturbation; we found strong sensitivity to wrong figures *when a reference is present*. |
| **Seeing Isn't Believing** (arXiv 2604.21523) | Evaluator models in general | 4,000 perturbed outputs; scoring vs pairwise vs reference-guided | Judges miss planted errors, sometimes more than 50%. **Pairwise and reference-guided judging are more reliable.** This matches our H2b mechanism, and supports keeping the reference in our pair judge. |
| **SlideAudit** (2025) | Design flaws | Expert taxonomy, 2,400 slides | A candidate source for a better-grounded flaw taxonomy than our 9 categories. |
| **DECKBench** (KDD 2026), **PPTBench**, **PPT-Eval**, **PPTArena**, **EditPPT** | Paper-to-deck, editing, computer-use | Various | Editing and agent benchmarks; out of scope for single-slide quality. PPTBench reports judge–human Spearman ρ 0.86–0.89. |

## What is new in ours
1. **Real professional references.** Every task has the banker's actual slide and the source facts (proxy filings). Most benchmarks above have no gold output, or use academic papers.
2. **Pre-registered validity tests of the judge itself:** noise floor, perturbation, density, rendering medium, judge versus generation noise. Most of the works above report one human-agreement number at most.
3. **A "looks AI-made" score.** None of the surveyed benchmarks measure it. We found it mixes style with error detection (H2), so it must be reported together with correctness.

## Gaps this survey exposes in our method
- **G1: no human validation.** Every published benchmark above reports judge–human agreement; we have none yet. The blind human judging page exists (`firm-memory judge`) but has no ratings. This is the largest open validity gap and needs a human rater: only the user, or a banker they choose, can close it.
- **G2: single model family.** Opus judges Sonnet output. Self-preference within a family is plausible. Cross-family judges (SlideBench style) need non-Claude access, which this project deliberately does not use (subscription only, no API keys). Stated as a limitation.
- **G3: rubric format.** We judge all rubric items in one call (H10).

## Hypotheses derived (to pre-register before running)
- **H10 (from PresentBench):** judging each rubric item in a separate call changes the content score by at most 0.05 on average, and raises test–retest agreement. If the score moves by more than 0.05, the single-call rubric is biased and the benchmark switches to per-item calls.
- **H11 (from PPTAgent):** one render, review, revise pass lowers flaws per 100 words without lowering content. This is a generation intervention. It is only worth running after C1, because the pack effect must be known first.
