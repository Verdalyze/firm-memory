# Research log: does the pipeline recover a firm's real habits, at any number of deliverables?

Status: **pre-registered** 2026-12-20, before the simulator was first run. Hypotheses, metrics and decision rules below were committed before any result was seen. Results are appended later; nothing above them is edited.

## Why
Until now the learning pipeline (ingest → grade → rules) has been checked on one fictional firm of 4 deliverables (`firm-memory demo`). That says nothing about how it behaves with 2 deliverables or with 30, with Word or Excel instead of PowerPoint, or when most edits are noise. The benchmark (other log) tests whether a *standard* helps an AI; this log tests whether the *learning* finds the right standard in the first place.

A real firm's habits are unknown, so recovery cannot be measured on real data. Instead, the study generates many firm histories in which the habits are **planted**, so the truth is known, together with **noise** edits that a real review process also produces. The pipeline is run unchanged on the generated Office files.

## Simulator (`scripts/rule_recovery.py`, fixed before results)
- **Firm:** D deliverables over ⌈D/2⌉ matters. Each deliverable has 3 versions and 4 units (slides, Word sections or Excel sheets). Each version's author is drawn from partner, associate or analyst. Dates run forward one week per version.
- **Formats:** in the main condition each deliverable is .pptx, .docx or .xlsx at random. In the format condition all deliverables of a firm share one format. Half of the Word deliverables record their edits as tracked changes, the other half as plain new versions.
- **Planted habits (the truth):**
  - Slides and Word: (1) topic titles rewritten as sentence takeaways; (2) a source line added; (3) a "Key takeaways" summary removed; (4) numbers reformatted, e.g. "8.5 x" → "8.5x".
  - Excel: (5) number format changed to the multiple format; (2) a source line added.
  - Each version step applies one planted habit, where still applicable, to each unit with probability 0.35. A habit is applied to a unit at most once.
- **Noise:** each version step, each unit gets one noise edit with probability p_noise = 0.25:
  - reword a line at similar length;
  - cut lines (>20%) or add filler (>20%), each with probability one half;
  - in slides, also move a shape or change a font size up or down.
  
  A noise edit made at step 1 is undone at step 2 with probability 0.3.
- **Comments:** a planted edit gets an explaining comment on its unit with probability 0.3, a noise edit with probability 0.1.
- **Run:** ingest the folder into a temporary store, then `standard.rules_from(edits, comments)` with the current default (a pattern becomes a rule when it appears in ≥2 deliverables).

## Measures, per firm
- **Identifiable truth** T: planted habits actually applied in ≥2 deliverables of this firm. A habit seen in only one cannot be learned by design.
- **Recall** = |rules ∩ T| / |T|.
- **Precision** = |rules ∩ planted| / |rules|. A rule whose pattern is no planted habit counts as a false rule.
- **Ranking AUC:** rules ordered by `sum_grade`; the probability that a planted rule outranks a false one, over firms with both.
- Each condition is summarised by its mean over seeds, with a 95% bootstrap CI over seeds.

## Validity check of the instrument (must pass before any hypothesis is read)
**V1:** at least 95% of planted edits get the pattern label intended for them by `grade.pattern`, checked on the main condition at D = 8. If V1 fails, the simulator or the classifier is wrong. The failure is reported, the cause is fixed and V1 is re-run on **fresh seeds**. No hypothesis result from a run that failed V1 is used.

## Conditions
- **Main:** D ∈ {2, 4, 8, 16, 32}, 40 seeds each (seeds 0–39), mixed formats, p_noise 0.25.
- **Format:** D = 8, 40 seeds each, all-PowerPoint, all-Word, all-Excel.
- **Noise sensitivity (exploratory):** D = 8, p_noise 0.5.

## Hypotheses and decision rules
**H14, recall:** at D ≥ 4, mean recall is at least 0.9 in every main condition.
- Fail: the pipeline misses habits a firm has. The cause is investigated before any further learning feature is built.

**H15, precision of the current rule set:** at D = 8, mean precision is at least 0.7.
- My prediction is that it **fails**. Noise patterns (rewording, cuts, expansions, moves) also reach 2 deliverables, and nothing in `rules_from` asks whether an edit has a consistent direction.

**H16, ranking:** at D = 8, ranking AUC is at least 0.85. Even if noise becomes rules, the real habits should rank above them, because they recur, survive to the final and are explained more often.

**H17, format invariance:** at D = 8, recall is at least 0.85 for each single format, and the largest gap between formats is at most 0.10.

**H18, sample size:** with a fixed bar of 2 deliverables, precision falls as D grows (Spearman ρ between D and per-firm precision < 0; CI over seeds excludes 0). A fixed bar cannot scale: the more deliverables, the more noise patterns pass it by chance.

**Remedy R1 (pre-registered now, tested only if H15 or H18 fails):** a pattern becomes a rule only if
- (a) it appears in at least max(2, ⌈0.25·D⌉) deliverables; and
- (b) its `sum_grade` is at least twice that of its opposite pattern. The opposite pairs are: cut / expanded; size up / size down; moved left / right and up / down; lengthened / shortened; bold on / off; rows added / removed; slides added / removed; enlarged / shrunk.

R1 is evaluated on **fresh seeds 1000–1039**, never on the seeds used to discover the problem. R1 is adopted as the default only if, at every D in {4, 8, 16, 32}, mean precision is at least 0.7 and mean recall falls by at most 0.05 against the current rule on the same fresh seeds.

## Limits, stated in advance
- Synthetic histories test the pipeline's arithmetic and thresholds, not how real reviewers behave. The planted and noise rates are assumptions.
- The habits planted are the ones the classifier has names for. A real habit with no pattern name, such as a change of storyline, is invisible to this study and to the pipeline.
- A real firm's check comes from a pilot, read by a partner.
