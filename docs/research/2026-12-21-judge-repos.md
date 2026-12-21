# Can a web design detector identify generic banking slides?

**The obvious web styling rules barely fire on these generated slides.** For a banker-facing judge, prioritize evidence that a slide departs from the relevant house style, loses financial meaning, or requires a specific edit before review. Measure whether people perceive it as automated separately.

## Local coverage check

On December 21 I inspected the four original H25-GPT runs ending in 123657, 180321, 182352 and 185012, excluding rejudgment copies. Each successful JPG identifies one rendered attempt. The same 35 tasks recur across conditions, so the 125 outputs are dependent. The scoring process need not finish to inspect the rendered files.

| Rendered inputs | Gradient | Shadow | Rounded corners |
|---|---:|---:|---:|
| HTML round 1, 35 | 0 | 0 | 0 |
| HTML round 2, 35 | 1 | 0 | 0 |
| PowerPoint round 1, 28 | 0 | 0 | 0 |
| PowerPoint round 2, 27 | 0 | 0 | 0 |

For HTML, search each corresponding source case-insensitively for linear, radial or conic gradient functions, box-shadow and border-radius. The one repeating linear gradient draws thin gridlines at 20% intervals. For native files, [generation](../../src/firm_memory/generate.py) writes only a word-count proxy to HTML. Inspect ppt/slides/slide1.xml inside each matching PPTX for explicit a:gradFill, a:outerShdw, a:innerShdw and roundRect presets. This excludes theme inheritance, embedded images, custom vector paths and other ways to draw these effects. These are simple source checks. I did not run the upstream detectors.

An automatic flag on any match would cover 1/125 successful attempts and would flag a functional grid. With no negative class in this check, precision and specificity remain unknown. Renderer constraints may explain absent cues. Avoid teaching a judge to infer provenance from the output format.

## Seven 2026 projects worth borrowing from

Dates below are repository creation months from GitHub metadata. These are implementation leads. None validates perceived automation in investment banking. No third-party code or model was executed.

| Source | Useful mechanism | Where it can mislead |
|---|---|---|
| [Design Slop Cop](https://github.com/AdrianKrebs/design-slop-cop), April | Its [gradient rule](https://github.com/AdrianKrebs/design-slop-cop/blob/main/src/patterns/gradients.js) handles transparent stops and distinguishes headline styling from repeated backgrounds. The repo supplies a labeling interface and per-pattern evaluation. Borrow the pattern-level review loop. | A proportion of 14 website patterns is a frequency. A label confirming the presence of a pattern establishes nothing about authorship. |
| [Slop Detector](https://github.com/hayattcodes/Slop-Detector), July | Separate computed styles from measurements requiring actual browser layout. Outline the offending object so a reviewer can dispute it. | Apply overflow checks to HTML only. The optional remote reviewer is outside this project's provider and privacy boundary. |
| [PresentBench](https://github.com/PresentBench/PresentBench), March | 238 tasks with an average 54.1 binary checks each. Its [scorer](https://github.com/PresentBench/PresentBench/blob/main/scoring.py) computes category contributions and leave-one-out statistics. Remove one rule family at a time to test dependence on it. | Its full judge uses external APIs. A checklist can miss a technically correct but stylistically generic page. |
| [BizGenEval](https://github.com/microsoft/BizGenEval), March | Separate layout, text fidelity, attribute binding and reasoning. Test a swap of two peer multiples that leaves every number and all formatting present. | A commercial image score can hide the severity of one swapped figure. Report such a failure independently. |
| [SlidesGen-Bench](https://github.com/YunqiaoYang/SlidesGen-Bench), January | [Aesthetic metrics](https://github.com/YunqiaoYang/SlidesGen-Bench/blob/main/eval/aesthetics_metrics.py) include hue distributions and visual clutter. Its human preference protocol compares rankings and agreement. Test text-region contrast and repeated page structures against the same exhibit family. | The published product snapshot dates to late 2025. Its colorfulness and pacing assumptions could punish restrained, deliberately repetitive tables. Use methods only. |
| [EditJudgeBias](https://github.com/yuan4629/EditJudgeBias), September | Change one irrelevant cue, include a sham transformation and a deliberately damaged control, then measure changes in verdict. Inspect samples to ensure the intended neutral edit really is neutral. | Replacing a bank logo may affect perceived house style. Mask branding in a separate test and ask reviewers whether that altered the task. |
| [MM-JudgeBench](https://github.com/tahmedge/mm-judgebench), April | Tests reversed response order and length effects on multimodal answers including chart questions. Reuse the reversal test plus a length-matched subset. | Its task concerns answers to questions. Do not import its accuracy estimates into slide review. |

An older method worth keeping is [SlideAudit (UIST 2025)](https://github.com/zhuohaouw/SlideAudit). Its annotated examples localize design defects. Use that format for the affected object and proposed correction. Its 2,400 annotated images provide no banker authorship labels.

## Proposed local evaluation

1. **Freeze the existing benchmark.** The [current judge](../../src/firm_memory/judge.py) already compares both orders and separately rates AI likelihood, content and flaws. For each task, report opposite winners, ties changing to wins, and same-order repeat instability separately. Count contradictions as unresolved. Compare swap instability to repeat instability before attributing shifts to order.
2. **Make perception measurable.** Blind technical reviewers and bankers separately to source and model. Mix filed versus filed, generated versus generated and cross-source pairs. Ask each reviewer independently which looks automated, which would need fewer edits before a board meeting, and what single visible change would help. Allow neither, both and uncertain on automation. Filed status cannot certify human-only authorship.
3. **Test the same content under controlled edits.** Compare a no-op rerender, a table whose decimal anchors drift, a generic card layout preserving each number, a restyled table faithful to a different bank, and a polished table with two labels swapped. Ask for a localized reason before revealing controls. A reliable evaluator should detect drift, identify the house-style mismatch only when given a reference, and independently fail the swapped labels on accuracy.
4. **Test generalization.** Freeze prompts and thresholds before using unseen deals and advisers. Compare generic web flags, reference-relative typography and structure, independent visual review, and their combination. Report per-cohort agreement with blinded human votes, uncertain share, false alarms on accepted originals, and deal-clustered uncertainty. Compare against human-to-human agreement. Require an improvement over the strongest single method on held-out cases before combining votes.
5. **Keep sensitive work local.** Use public or synthetic inputs for external benchmarks. Decode document geometry and screenshots on a firm-controlled host with outbound access disabled. Keep review notes and cropped evidence in the authorized store. No external review of private slides is implied by these links.
