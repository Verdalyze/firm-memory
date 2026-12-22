# How the brain keeps things, and what Firm Memory should copy

Literature review, 22 December 2026. Scope: encoding, storage, consolidation, retrieval, updating and forgetting in the brain, read for design lessons for the pack (rules plus exemplars). Every reference below was checked against PubMed, bioRxiv or arXiv metadata (authors, year, venue, DOI) on the date above. A companion note, `docs/research/memory-consolidation.md`, covers detail retention and schema-driven distortion; this note is broader and does not repeat it.

A caution that applies throughout: biology motivates designs but does not select them. Nothing here proves that a software architecture will work. Each mapping in section 3 therefore names its own falsification test.

---

## 1. Plain-language explanation: how something gets kept in the brain

When you live through something, say a meeting where a partner rejects your slide, the brain does not file a recording. A small, sparse set of neurons, spread across several regions, becomes active together and the connections among them strengthen. That set is called an engram. The hippocampus, a seahorse-shaped structure deep in the temporal lobe, acts as a fast index. It binds together the pieces (who, where, what the slide looked like, what was said) in a single shot, so that a partial cue later, such as seeing the same chart type, can reactivate the whole pattern. This is pattern completion. To avoid confusing similar episodes (two nearly identical meetings), the hippocampus also pushes similar inputs apart into distinct codes; this is pattern separation.

The neocortex, the brain's outer sheet, learns differently: slowly, by small adjustments, and across many episodes. That slowness is a feature. If the cortex rewrote itself after every single experience, each new lesson would overwrite older knowledge. In neural networks this failure is called catastrophic interference. So the brain runs two systems: a fast one for specific episodes and a slow one that extracts what episodes have in common.

The bridge between them is replay. During rest and especially during deep sleep, the hippocampus re-fires compressed versions of recent episodes in brief bursts (sharp-wave ripples). These replays interleave with existing knowledge and gradually teach the cortex. Over time, memories become less dependent on the hippocampus and lose detail: they turn into gist and general knowledge ("partners here hate stacked bars"). This is consolidation, and the loss of detail is semanticisation.

Consolidation is not always slow. If new information fits a well-learned framework, a schema, the cortex can absorb it within a day or two. Information that clashes with expectations gets extra hippocampal attention instead, because it is surprising. Surprise, or prediction error, is the central learning signal: the brain constantly predicts, and learns most where predictions fail.

Stored memories are not frozen. When a memory is recalled under conditions that partly mismatch what it predicts, it can become briefly unstable and is then re-stored, possibly with updates. This is reconsolidation. Finally, forgetting is partly active and useful: letting outdated or overly specific details fade helps the brain generalise and adapt to a changing world. Some "forgotten" memories are not erased, only harder to reach.

Separately, skills and habits (how to format a slide quickly without thinking) are learned by different circuits, involving the striatum, than the facts and events you can describe. A firm's "taste" lives in both.

---

## 2. Findings table

Evidence strength: **Strong** = replicated across labs, species or methods, including causal manipulations. **Moderate** = good evidence with open debates on mechanism or generality. **Emerging** = recent models or limited data; treat as hypothesis.

| # | Claim | Evidence strength | Key citations |
|---|-------|-------------------|---------------|
| 1 | Two complementary systems: a fast hippocampal learner of specific episodes and a slow neocortical learner of shared structure. Interleaved replay from the first trains the second without catastrophic interference. | Strong (lesion and modelling); the specific division is still refined | McClelland, McNaughton & O'Reilly 1995; Kumaran, Hassabis & McClelland 2016 |
| 2 | The updated CLS view: the hippocampus also supports generalisation (replay of recombined experiences) and the neocortex can learn quickly when new information is consistent with prior knowledge. | Moderate | Kumaran, Hassabis & McClelland 2016 |
| 3 | Only part of what is stored should be consolidated. Transferring everything, including unpredictable or noisy specifics, harms generalisation; regulated consolidation of the predictable part is optimal. | Emerging (theory with consistency checks against data) | Sun et al. 2023; Fountas et al. 2026 (preprint) |
| 4 | Hippocampal ensembles replay waking activity during subsequent sleep. | Strong | Wilson & McNaughton 1994; Chen & Wilson 2023 (review) |
| 5 | Sharp-wave ripples are causally involved in consolidation: suppressing them after learning impairs memory. | Strong (causal, rodent) | Girardeau et al. 2009; Buzsáki 2015 |
| 6 | Sleep actively consolidates memory, transforming as well as stabilising it (abstraction, integration, rule extraction). | Strong for the benefit, moderate for mechanism | Diekelmann & Born 2010; Rasch & Born 2013; Brodt et al. 2023; Lutz, Harkotte & Born 2025 |
| 7 | Replay of overlapping memories can extract shared structure and build schemas. | Moderate (theory plus behavioural support) | Lewis & Durrant 2011 |
| 8 | Replay is prioritised, not uniform: experiences with the most expected value for future behaviour are replayed first. Awake replay may tag memories for later sleep consolidation. | Moderate | Mattar & Daw 2018; van der Meer & Bendor 2025 |
| 9 | Recent memories depend on the hippocampus and remote memories increasingly on cortex (systems consolidation). Trace-transformation accounts add that detailed episodic versions can persist alongside the gist. | Strong for the time gradient; the two accounts still debated | Frankland & Bontempi 2005; Moscovitch et al. 2016 |
| 10 | With a prior schema, new associations can become hippocampus-independent within about 48 hours rather than weeks. | Strong (causal lesion study, rodent); human analogues supportive | Tse et al. 2007 |
| 11 | Schema-congruent information is consolidated through medial prefrontal routes; incongruent, novel information leans on the medial temporal lobe (the SLIMM framework). | Moderate | van Kesteren et al. 2012; Gilboa & Marlatte 2017 |
| 12 | Recalled memories can become labile and must be re-stored; blocking protein synthesis after recall in rodents erased a consolidated fear memory. | Strong (rodent); human boundary conditions debated | Nader, Schafe & LeDoux 2000; Lee, Nader & Schiller 2017 |
| 13 | Prediction error at retrieval is a key condition for reconsolidation and updating; incomplete reminders are more likely to open a memory than complete ones. | Moderate | Exton-McGuinness, Lee & Reichelt 2015; Sinclair & Barense 2019 |
| 14 | Learning is driven by prediction error: dopamine neurons signal reward prediction errors; cortical hierarchies can be modelled as passing predictions down and errors up. | Strong (dopamine RPE); moderate (cortical predictive coding as general theory) | Schultz, Dayan & Montague 1997; Rao & Ballard 1999; Friston 2005 |
| 15 | Memories are stored in sparse engram ensembles; reactivating engram cells can drive recall, and some apparently lost memories are retrievable by direct stimulation. | Strong (rodent optogenetics) | Josselyn & Tonegawa 2020 |
| 16 | Forgetting is adaptive: it supports generalisation and flexibility by clearing outdated or overfitted detail. | Moderate (strong mechanisms, functional claim partly theoretical) | Richards & Frankland 2017; Ryan & Frankland 2022 |
| 17 | Forgetting can be actively controlled: prefrontal control can suppress retrieval of unwanted memories. | Moderate-strong (human) | Anderson & Hulbert 2021 |
| 18 | Distributed networks trained sequentially suffer catastrophic interference; protection comes from interleaving, replay or protecting important weights. | Strong (computational) | French 1999; Kirkpatrick et al. 2017; van de Ven, Siegelmann & Tolias 2020 |
| 19 | The hippocampus performs pattern separation (orthogonalising similar inputs) and pattern completion (recovering a whole from a cue). | Strong | Yassa & Stark 2011 |
| 20 | Declarative (facts and events) and procedural or habit memory rely on separable systems; amnesic patients can learn a probabilistic habit task that Parkinson's patients cannot. | Strong | Squire 2004; Knowlton, Mangels & Squire 1996 |
| 21 | Consolidation can be modelled as hippocampal replay training a generative cortical model, which explains gist, imagination and schema-based distortion; storage of the unique and unpredictable stays hippocampal. | Emerging (models) | Spens & Burgess 2024; D'Alessandro et al. 2026 |
| 22 | Episodic and semantic memory sit on a continuum; consolidation gradually semanticises episodes. | Moderate (conceptual) | Gentry & Buckner 2024; Moscovitch et al. 2016 |
| 23 | Schemas span levels of abstraction, from near-episodic to fully general, in both brains and AI systems. | Emerging (review) | Samiei, Precup & Richards 2026 |

---

## 3. Design implications for Firm Memory

Each mapping says what we would build, which finding motivates it, and what result would falsify it. "Approved deck" means a deliverable the firm signed off; "reviewer correction" means a recorded edit or rejection on a draft.

### 3.1 Fast exemplar store plus slow rule distillation (CLS; rows 1, 2, 21)

**Build.** Keep two stores in the pack. The *episodic* store holds each approved exhibit verbatim, with context tags (deal type, exhibit family, client, date, reviewer). Ingest is immediate and one-shot. The *semantic* store holds compact rules ("value labels sit on bars, not in a legend, for 2–6 series"). Rules change only by batch distillation over many exemplars, never by one deck. At generation time, retrieve rules always and exemplars only when the cue matches closely (pattern completion), so specifics come from exemplars and defaults come from rules.

**Falsify.** On held-out matters, rules plus matched exemplars do no better than the better of rules alone or exemplars alone on the blinded preference score and the spec-violation count (see H-BM1). If exemplars alone win everywhere, the rule layer is dead weight. If rules alone win, retrieval is importing noise.

### 3.2 Consolidation passes: many approved decks into compact rules (rows 3–8)

**Build.** A scheduled offline "sleep" job that replays the episodic store, interleaving new exemplars with a sample of old ones, and proposes rule additions, edits or merges. Two lessons from the literature shape it. First, regulate: promote a regularity to a rule only if it *predicts held-out exemplars* (Sun et al. 2023). A feature seen in many copies of one deal, or only in one client's work, stays episodic. Second, prioritise: replay first the exemplars with the highest expected future use (frequent exhibit families) and the most recent corrections (Mattar & Daw 2018), not in upload order. Mark corrected exemplars at review time as "tagged for consolidation".

**Falsify.** Rules produced by the predictive-gate pass do not beat ungated frequency counting on held-out prediction of exhibit attributes, or they raise wrong-carryover errors (a client's one-off exception appearing elsewhere). Also falsified if rule-set size grows linearly with decks ingested; consolidation should compress.

### 3.3 Fast absorption of schema-congruent material (rows 10, 11)

**Build.** Score each new approved deck for congruence with the current rule set (share of its attributes predicted by existing rules). Congruent decks may update rule *confidence and scope* in the same day, without waiting for the batch pass. Incongruent decks go to the episodic store flagged as novel and are not allowed to touch rules until the consolidation pass sees supporting evidence. This mirrors the SLIMM split: congruent through the fast cortical route, novel through the slow, hippocampus-like route.

**Falsify.** Fast-tracked congruent updates prove no more accurate than holding them for the batch pass, or the fast route lets a drifting style creep in unnoticed (measured as agreement with a later, gold-standard batch pass).

### 3.4 Updating a rule on retrieval, with safeguards (reconsolidation; rows 12, 13)

**Build.** When a rule is retrieved to generate a draft and the reviewer's outcome mismatches its prediction, open that rule for update. Only a mismatch opens it; recall without surprise leaves it untouched. Safeguards follow the biology of boundary conditions: (a) keep the prior version (reconsolidation in software should be reversible, unlike in the amygdala); (b) the update window closes after N subsequent drafts or a fixed time; (c) the update must survive the next consolidation pass against the episodic store, or it is rolled back; (d) never update from a single reviewer's single correction if it conflicts with many approved exemplars; scope it instead ("this client" or "this reviewer").

**Falsify.** Rules updated on retrieval drift away from what senior reviewers approve over a replayed timeline. Measure accuracy on later held-out approvals versus a frozen-rule baseline. Also falsified if rollback rates are high, since that would mean the open-on-mismatch trigger fires on noise.

### 3.5 Deliberate forgetting of stale conventions (rows 15–17)

**Build.** Each rule and exemplar carries an accessibility weight that decays when it goes unused and drops sharply when superseded (for example, a new template, rebrand or house-style memo). Following Ryan & Frankland, forgetting lowers accessibility; it does not delete. Superseded items are archived, still auditable, and can be revived if a reviewer reinstates them. Allow explicit suppression ("never use the 2023 colour palette"), the analogue of prefrontal retrieval suppression.

**Falsify.** After a documented style change, the decaying pack shows no fewer obsolete choices than a non-decaying pack, or it loses durable conventions that were simply used rarely (measured on rare but stable exhibit families such as football fields).

### 3.6 Prediction-error-driven updates when a reviewer corrects a draft (rows 13, 14)

**Build.** Treat the draft as the pack's prediction and the approved final as the outcome. Diff them at attribute level (fonts, label placement, chart choice, number formats, storyline order). Update strength is proportional to the size of the error *and* the confidence the rule had: a confident rule that is contradicted is the most informative signal. Unchanged attributes are weak confirmation; they count, but less. Corrections, not raw uploads, become the primary learning signal once a pack exists.

**Falsify.** Learning from diffs moves held-out acceptance no more, per reviewed draft, than simply adding the approved final as another exemplar.

### 3.7 Pattern separation for look-alike exhibits (row 19)

**Build.** Before retrieval, deduplicate near-identical exemplars (sibling versions of one deck, reused templates) and store distinguishing tags, so two similar exhibits with different conventions (for example, line chart with direct labels versus paired bars with a legend) are kept apart rather than averaged.

**Falsify.** Deduplication and tagging do not reduce imports of a conflicting feature from a similar-looking exemplar (the "plausible but wrong detail" test in `memory-consolidation.md`).

### 3.8 Procedural versus declarative taste (row 20)

**Build.** Split the pack into declarative rules the model can read and explain ("titles are action titles, at most two lines") and procedural checks that run silently as code after generation (alignment grid, font set, number formats). Habit-like conventions belong in the checker, not in prompt text.

**Falsify.** Moving a convention from prompt text to a post-hoc checker does not reduce its violation rate, or it raises other violations through repair side effects.

---

## 4. Testable hypotheses (pre-registration style)

Shared protocol for all five, consistent with the existing benchmark: hold out whole later matters within each firm, keep sibling versions together, freeze renderer, model versions and context budget before data, pair by matter, report 95% bootstrap intervals clustered by matter, and use blinded reviewer pairwise preference as the primary human endpoint where noted. Freeze this protocol and held-out IDs before scoring.

**H-BM1 (complementary stores).**
Hypothesis: rules plus cue-matched exemplars beat both rules-only and exemplars-only.
Metric: blinded pairwise win rate against each single-store arm; secondary, spec-violation count per slide.
Decision rule: adopt the two-store design if the win rate is above 50% against *both* single-store arms with the lower bound of the 95% interval above 50%, and violations are not higher than the better single arm by more than 0.2 per slide. Otherwise keep the better single store.

**H-BM2 (regulated consolidation).**
Hypothesis: promoting a regularity to a rule only when it predicts held-out exemplars yields fewer wrong carryovers than frequency-threshold promotion, at no loss of accuracy.
Metric: wrong-carryover rate (a one-off client or deal exception applied to an unrelated matter), and attribute-prediction accuracy on held-out approved exhibits.
Decision rule: adopt predictive gating if wrong carryover falls by at least 30% relative to the baseline, with the interval excluding zero, and accuracy is non-inferior within 2 percentage points.

**H-BM3 (schema-congruent fast path).**
Hypothesis: same-day updates from schema-congruent decks match the accuracy of waiting for the batch pass, while giving earlier gains.
Metric: attribute-prediction accuracy on the next k = 5 held-out drafts after each ingest, compared between fast path and batch-only.
Decision rule: keep the fast path if it is non-inferior within 2 points on congruent decks *and* inferior by more than 2 points on incongruent decks routed through it in a control arm. The control establishes that congruence gating, not speed, is doing the work. Otherwise route everything through batch.

**H-BM4 (correction-driven updating).**
Hypothesis: attribute-level prediction-error updates from reviewer corrections improve next-draft acceptance faster than adding the approved final as a plain exemplar.
Metric: first-pass acceptance (no reviewer edits on a given attribute class) on the next held-out draft, as a function of number of corrections ingested (learning curve, 1–20 corrections).
Decision rule: adopt if the area under the learning curve is higher with interval excluding zero, and rollback rate of updated rules at the next consolidation pass stays under 20%.

**H-BM5 (adaptive forgetting).**
Hypothesis: accessibility decay with explicit supersession reduces obsolete choices after a documented style change without losing rare stable conventions.
Metric: obsolete-choice rate on matters dated after the change; rare-convention recall on stable low-frequency exhibit families.
Decision rule: adopt if obsolete choices fall by at least 50% with the interval excluding zero, and rare-convention recall is non-inferior within 5 points. If recall drops more, keep supersession and drop time decay.

---

## 5. References

All DOIs resolved to PubMed, bioRxiv or arXiv records on 22 December 2026.

1. McClelland JL, McNaughton BL, O'Reilly RC (1995). Why there are complementary learning systems in the hippocampus and neocortex. *Psychological Review* 102(3). https://doi.org/10.1037/0033-295X.102.3.419
2. Kumaran D, Hassabis D, McClelland JL (2016). What learning systems do intelligent agents need? Complementary learning systems theory updated. *Trends in Cognitive Sciences* 20(7). https://doi.org/10.1016/j.tics.2016.05.004
3. Sun W, Advani M, Spruston N, Saxe A, Fitzgerald JE (2023). Organizing memories for generalization in complementary learning systems. *Nature Neuroscience*. https://doi.org/10.1038/s41593-023-01382-9
4. Fountas Z, Oomerjee A, Bou-Ammar H, Wang J, Burgess N (2026). Why the brain consolidates: predictive forgetting for optimal generalisation. arXiv preprint, not peer reviewed. https://arxiv.org/abs/2603.04688
5. Wilson MA, McNaughton BL (1994). Reactivation of hippocampal ensemble memories during sleep. *Science* 265. https://doi.org/10.1126/science.8036517
6. Chen ZS, Wilson MA (2023). How our understanding of memory replay evolves. *Journal of Neurophysiology*. https://doi.org/10.1152/jn.00454.2022
7. Girardeau G, Benchenane K, Wiener SI, Buzsáki G, Zugaro MB (2009). Selective suppression of hippocampal ripples impairs spatial memory. *Nature Neuroscience* 12. https://doi.org/10.1038/nn.2384
8. Buzsáki G (2015). Hippocampal sharp wave-ripple: a cognitive biomarker for episodic memory and planning. *Hippocampus* 25. https://doi.org/10.1002/hipo.22488
9. Diekelmann S, Born J (2010). The memory function of sleep. *Nature Reviews Neuroscience* 11. https://doi.org/10.1038/nrn2762
10. Rasch B, Born J (2013). About sleep's role in memory. *Physiological Reviews* 93. https://doi.org/10.1152/physrev.00032.2012
11. Brodt S, Inostroza M, Niethard N, Born J (2023). Sleep: a brain-state serving systems memory consolidation. *Neuron*. https://doi.org/10.1016/j.neuron.2023.03.005
12. Lutz ND, Harkotte M, Born J (2025). Sleep's contribution to memory formation. *Physiological Reviews*. https://doi.org/10.1152/physrev.00054.2024
13. Lewis PA, Durrant SJ (2011). Overlapping memory replay during sleep builds cognitive schemata. *Trends in Cognitive Sciences* 15. https://doi.org/10.1016/j.tics.2011.06.004
14. Mattar MG, Daw ND (2018). Prioritized memory access explains planning and hippocampal replay. *Nature Neuroscience* 21. https://doi.org/10.1038/s41593-018-0232-z
15. van der Meer MAA, Bendor D (2025). Awake replay: off the clock but on the job. *Trends in Neurosciences*. https://doi.org/10.1016/j.tins.2025.02.006
16. Frankland PW, Bontempi B (2005). The organization of recent and remote memories. *Nature Reviews Neuroscience* 6. https://doi.org/10.1038/nrn1607
17. Moscovitch M, Cabeza R, Winocur G, Nadel L (2016). Episodic memory and beyond: the hippocampus and neocortex in transformation. *Annual Review of Psychology* 67. https://doi.org/10.1146/annurev-psych-113011-143733
18. Tse D, Langston RF, Kakeyama M, Bethus I, Spooner PA, Wood ER, Witter MP, Morris RGM (2007). Schemas and memory consolidation. *Science* 316. https://doi.org/10.1126/science.1135935
19. van Kesteren MTR, Ruiter DJ, Fernández G, Henson RN (2012). How schema and novelty augment memory formation. *Trends in Neurosciences* 35. https://doi.org/10.1016/j.tins.2012.02.001
20. Gilboa A, Marlatte H (2017). Neurobiology of schemas and schema-mediated memory. *Trends in Cognitive Sciences* 21. https://doi.org/10.1016/j.tics.2017.04.013
21. Nader K, Schafe GE, LeDoux JE (2000). Fear memories require protein synthesis in the amygdala for reconsolidation after retrieval. *Nature* 406. https://doi.org/10.1038/35021052
22. Lee JLC, Nader K, Schiller D (2017). An update on memory reconsolidation updating. *Trends in Cognitive Sciences* 21. https://doi.org/10.1016/j.tics.2017.04.006
23. Exton-McGuinness MTJ, Lee JLC, Reichelt AC (2015). Updating memories: the role of prediction errors in memory reconsolidation. *Behavioural Brain Research* 278. https://doi.org/10.1016/j.bbr.2014.10.011
24. Sinclair AH, Barense MD (2019). Prediction error and memory reactivation: how incomplete reminders drive reconsolidation. *Trends in Neurosciences* 42. https://doi.org/10.1016/j.tins.2019.08.007
25. Schultz W, Dayan P, Montague PR (1997). A neural substrate of prediction and reward. *Science* 275. https://doi.org/10.1126/science.275.5306.1593
26. Rao RPN, Ballard DH (1999). Predictive coding in the visual cortex. *Nature Neuroscience* 2. https://doi.org/10.1038/4580
27. Friston K (2005). A theory of cortical responses. *Philosophical Transactions of the Royal Society B* 360. https://doi.org/10.1098/rstb.2005.1622
28. Josselyn SA, Tonegawa S (2020). Memory engrams: recalling the past and imagining the future. *Science* 367. https://doi.org/10.1126/science.aaw4325
29. Richards BA, Frankland PW (2017). The persistence and transience of memory. *Neuron* 94. https://doi.org/10.1016/j.neuron.2017.04.037
30. Ryan TJ, Frankland PW (2022). Forgetting as a form of adaptive engram cell plasticity. *Nature Reviews Neuroscience* 23. https://doi.org/10.1038/s41583-021-00548-3
31. Anderson MC, Hulbert JC (2021). Active forgetting: adaptation of memory by prefrontal control. *Annual Review of Psychology* 72. https://doi.org/10.1146/annurev-psych-072720-094140
32. French RM (1999). Catastrophic forgetting in connectionist networks. *Trends in Cognitive Sciences* 3. https://doi.org/10.1016/S1364-6613(99)01294-2
33. Kirkpatrick J, Pascanu R, Rabinowitz N, et al. (2017). Overcoming catastrophic forgetting in neural networks. *PNAS* 114. https://doi.org/10.1073/pnas.1611835114
34. van de Ven GM, Siegelmann HT, Tolias AS (2020). Brain-inspired replay for continual learning with artificial neural networks. *Nature Communications* 11. https://doi.org/10.1038/s41467-020-17866-2
35. Yassa MA, Stark CEL (2011). Pattern separation in the hippocampus. *Trends in Neurosciences* 34. https://doi.org/10.1016/j.tins.2011.06.006
36. Squire LR (2004). Memory systems of the brain: a brief history and current perspective. *Neurobiology of Learning and Memory* 82. https://doi.org/10.1016/j.nlm.2004.06.005
37. Knowlton BJ, Mangels JA, Squire LR (1996). A neostriatal habit learning system in humans. *Science* 273. https://doi.org/10.1126/science.273.5280.1399
38. Spens E, Burgess N (2024). A generative model of memory construction and consolidation. *Nature Human Behaviour* 8. https://doi.org/10.1038/s41562-023-01799-z
39. D'Alessandro M, D'Amato L, Elkano M, Uriz M, Pezzulo G (2026). GENESIS: a generative model of episodic-semantic interaction. *Neuroscience & Biobehavioral Reviews*. https://doi.org/10.1016/j.neubiorev.2026.106627
40. Gentry H, Buckner C (2024). Transitional gradation and the distinction between episodic and semantic memory. *Philosophical Transactions of the Royal Society B*. https://doi.org/10.1098/rstb.2023.0407
41. Samiei M, Precup D, Richards BA (2026). The schema spectrum: emergent structures and levels of abstraction in AI and the brain. *Neuron*. https://doi.org/10.1016/j.neuron.2026.05.007
