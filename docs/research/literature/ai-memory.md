# Memory architectures for LLMs and agents (2020–2026), and what they mean for Firm Memory

Status: literature review, December 2026. Every citation below was checked against the arXiv/PubMed index (Firecrawl research index) before inclusion. Summaries are paraphrased; direct quotes are marked and kept under 15 words.

---

## 1. Plain-language overview

A language model "remembers" in three places, and each behaves differently.

**In its weights (parametric memory).** Everything learned in pre-training and fine-tuning is spread across billions of numbers. This is the model's long-term, slow-to-change knowledge. Changing it is costly and risky. Training on new material tends to overwrite old abilities (catastrophic forgetting, Kirkpatrick et al. 2017). Surgical "knowledge editing" methods such as ROME and MEMIT can rewrite single facts. But edits interfere with one another, and after many sequential edits the model degrades, first slowly and then abruptly (Gupta et al. 2024).

**In its context window (working memory).** Whatever sits in the prompt is used immediately and forgotten at the end of the call. This is where Firm Memory's pack lives today. Context is powerful: a few well-chosen examples can shift tone and format almost as much as alignment tuning does (URIAL, Lin et al. 2023; LIMA, Zhou et al. 2023). It is also unreliable. Models attend best to the start and end of a long prompt and lose material in the middle (Liu et al. 2023). Adding more text is therefore not the same as adding more memory.

**In an external store (non-parametric memory).** Retrieval-augmented generation (Lewis et al. 2020) keeps documents in an index and fetches the relevant ones into context at query time. Agent systems build on this. MemGPT pages information between a small "main context" and large archival tiers, like an operating system (Packer et al. 2023). Generative Agents keep a log of every experience, rank memories by recency, importance and relevance, and periodically write higher-level "reflections" (Park et al. 2023). Reflexion, ExpeL, Agent Workflow Memory, Dynamic Cheatsheet and ACE go further. They distil experience into reusable natural-language lessons or playbooks, so the agent improves without any weight update.

**The brain analogy is useful, within limits.** Complementary Learning Systems (CLS) theory holds that the hippocampus stores individual episodes quickly and sparsely. During rest and sleep it replays them, and the neocortex slowly absorbs the shared structure into general knowledge (Kumaran, Hassabis & McClelland 2016). Firm Memory maps onto this closely. Past decks are the episodes (exemplars). The distilled rules are the consolidated semantic knowledge. A "consolidation" job that turns reviewer corrections into rules plays the part of replay. HippoRAG (Gutiérrez et al. 2024) shows that copying the hippocampal *indexing* idea (a graph of concepts pointing to passages) improves retrieval. The analogy breaks at two points. Brains forget adaptively; most AI stores do not. And brains do not leak memories to whoever asks the right question, while AI memory stores do (Zeng et al. 2024; Wang et al. 2025).

**The 2025–2026 consensus.** The newest surveys converge on a write → manage → read loop. Their main open problems are consolidation, contradiction handling, learned forgetting, and governance and privacy (Du 2026; Huang et al. 2026; Han et al. 2026). For a firm's "taste", the evidence favours a hybrid approach. Use a small set of explicit, versioned rules for what can be stated. Add a few retrieved exemplars for what cannot. Fine-tune only when the volume of data and the stability of the style justify the cost and the privacy exposure.

---

## 2. Taxonomy

| Mechanism | What it stores | How it retrieves | Strengths | Failure modes | Key citation |
|---|---|---|---|---|---|
| Pre-training / fine-tuning (parametric) | Statistical patterns in weights | Implicitly, on every token | No prompt cost; captures tacit style | Catastrophic forgetting; costly to update; opaque; can memorise and leak training data | Kirkpatrick et al. 2017 (EWC); Liu et al. 2022 (PEFT vs ICL) |
| Continual learning with replay | Weights, plus a buffer of old examples | Old examples mixed into new training | Simple; strongly reduces forgetting | Buffer must be stored (privacy); task drift | Rolnick et al. 2019 |
| Knowledge editing (ROME, MEMIT) | Single fact associations in mid-layer MLP weights | Implicit | Targeted, cheap per edit | Edits conflict and distort; collapse after many sequential edits | Meng et al. 2022, 2023; Li et al. 2024; Gupta et al. 2024 |
| Preference learning (RLHF, DPO) | Which outputs humans prefer, folded into weights | Implicit | Learns taste that is hard to state; DPO is simple and stable | Needs paired judgements; reward hacking; opaque; only for open-weight models | Ouyang et al. 2022; Rafailov et al. 2023 |
| In-context exemplars (few- / many-shot) | Whole examples in the prompt | Fixed, or nearest neighbour by embedding | No training; immediate; works for style | Sensitive to which examples are chosen and in what order; token cost; lost in the middle | Liu et al. 2021; Agarwal et al. 2024; Lin et al. 2023 |
| RAG over documents | Chunked text in a vector index | Similarity search at query time | Updatable; provenance; scales | Retrieval misses; position effects; poisoning; leakage of the store | Lewis et al. 2020; Liu et al. 2023 |
| Tiered / OS-style memory | Core context, plus recall and archival stores | Model calls tools to page data in and out | Unbounded history within a fixed window | Agent must decide what to page; errors compound | Packer et al. 2023 (MemGPT) |
| Memory stream + reflection | Timestamped observations, plus synthesised reflections | Score = recency + importance + relevance | Surfaces salient memories, not merely similar ones; builds abstractions | Reflections can harden mistakes; scoring weights hand-tuned | Park et al. 2023 |
| Verbal self-feedback (episodic lessons) | Natural-language critiques of failed attempts | Prepended to the next attempt | No weight update; fast gains | Lessons can be wrong or over-specific; buffer grows | Shinn et al. 2023 (Reflexion) |
| Insight / rule distillation | Generalised rules extracted across many trajectories, plus successful examples | Rules always on; examples retrieved | Transfers across tasks; compact; auditable | Brevity bias and "context collapse" when rewritten wholesale | Zhao et al. 2024 (ExpeL); Wang et al. 2024 (AWM); Suzgun et al. 2025 (DC); Zhang et al. 2025 (ACE) |
| Structured / agentic memory (notes, graphs) | Linked notes with attributes; consolidated facts | Graph links plus vector search; update/merge operations | Handles updates and contradictions explicitly | Extra LLM calls; consolidation errors | Xu et al. 2025 (A-MEM); Chhikara et al. 2025 (Mem0) |
| Brain-inspired index (CLS / hippocampal) | Knowledge graph of concepts → passages | Personalised PageRank from query concepts | Multi-hop association; cheap single-step retrieval | Graph extraction quality; tuned for factual QA, not style | Gutiérrez et al. 2024 (HippoRAG); Kumaran et al. 2016 |
| Prompt compression | Shortened prompt tokens | n/a (applied before the call) | Up to ~20x fewer tokens with little loss on the tasks tested | Can drop the stylistic cues that matter for taste | Jiang et al. 2023 (LLMLingua) |
| Style sheets / author profiles | Inferred, human-readable description of a style | Injected as instructions | Interpretable; beats a non-personalised baseline | Tacit features resist verbalising | Kumar et al. 2025 (Author Writing Sheet) |

Two orienting frameworks sit on top of these mechanisms:
- **CoALA** (Sumers et al. 2023) splits agent memory into working, episodic, semantic and procedural memory, borrowing the vocabulary of cognitive science.
- **Recent surveys** (Zhang et al. 2024; Wu et al. 2025; Liang et al. 2025; Du 2026; Huang et al. 2026) organise the field by substrate (parametric versus external), cognitive type, and the write/manage/read lifecycle.

---

## 3. Design implications for Firm Memory

Firm Memory's pack combines distilled rules (semantic/procedural memory in CoALA terms) with exemplars (episodic memory). It is injected into third-party models whose weights we cannot touch. That last constraint already rules out RLHF/DPO and knowledge editing on the main path; it is the same black-box setting that motivated ExpeL and ACE.

### 3.1 Exemplars, rules or fine-tuning: when each wins for style

- **Rules win for explicit, checkable conventions.** Examples: number formats, chart-title grammar, "so-what" headlines, footnote and source placement. Rules are cheap and auditable, and they stay at the top of the context, which avoids the lost-in-the-middle penalty. The Author Writing Sheet result (Kumar et al. 2025) shows that inferred, human-readable style descriptions beat a non-personalised baseline. ExpeL and ACE show that distilled insights transfer.
- **Exemplars win for tacit, holistic taste.** Examples: density, rhythm, how bold the storyline is. URIAL shows that alignment-style shifts are mostly stylistic tokens and can be induced by a few constant examples. Few-shot prompting greatly improves style matching over zero-shot (Jemama & Kumar 2025). But in-context imitation of *implicit* personal style remains weak in informal genres and is often still detectable as AI (Wang et al. 2025, "Catch Me If You Can"). Exemplar choice matters: retrieving semantically similar examples beats random selection (Liu et al. 2021).
- **Fine-tuning wins only with volume and stability.** It also needs an open-weight model and tolerance for the privacy exposure. Parameter-efficient fine-tuning beat in-context learning on accuracy and cost in its tested settings (Liu et al. 2022). Panza reached convincing style imitation with fewer than 100 samples by combining fine-tuning with RAG (Nicolicioiu et al. 2024). Many-shot in-context learning approaches fine-tuning on some tasks (Agarwal et al. 2024). This is an option for an on-premise tier; it is not the default.
- **What would falsify this:** if exemplar-only packs match rules-plus-exemplars on the AI-authorship probability and on flaws per 100 words, the rules are dead weight. If rule-only packs match the hybrid, the exemplars (and their leakage risk) are dead weight.

### 3.2 A consolidation ("sleep") step that turns reviewer corrections into rules

Log each reviewer correction as an episode: before, after, slide type, reviewer, date. A periodic offline job, like Generative Agents' reflection or CLS replay, clusters corrections and proposes candidate rules. A rule is promoted only when at least *k* independent episodes support it and it passes a held-out check. Rules are edited as small incremental changes ("add rule R17", "narrow R4 to tables"). The whole rulebook is never rewritten, because ACE shows that wholesale rewriting causes context collapse and loses detail.
- **What would falsify this:** if packs updated by consolidation do no better on the next month's decks than packs that simply append raw corrections as exemplars (Reflexion-style), consolidation adds complexity without benefit.

### 3.3 Importance-weighted retrieval of past decks

Rank candidate exemplar decks by recency, importance and relevance, as in Park et al. 2023, rather than by similarity alone:
- **Recency:** style drifts, so recent decks count for more.
- **Importance:** whether partners signed the deck off, whether it went to a client, how many corrections it needed (fewer is better).
- **Relevance:** the deck type and sector of the request.

Put the chosen exemplars at the start or end of the prompt, not in the middle (Liu et al. 2023).
- **What would falsify this:** if the weighted ranking does no better than pure embedding similarity, or than random recent decks, on the benchmark metrics, keep the simpler ranker.

### 3.4 Conflict resolution and versioning of rules

Knowledge-editing studies show that conflicting edits amplify inconsistency (Li et al. 2024), and that piling up edits leads to collapse (Gupta et al. 2024). The prompt-level equivalent is a rulebook with contradictory rules. The remedies:
- Give each rule an ID, scope (firm, team, deck type), provenance (which episodes support it), a confidence score, and a version.
- Resolve conflicts by specificity (a deck-type rule beats a firm-wide rule) and then by recency.
- Surface unresolved conflicts to a human. Never let the model silently pick one.
- Keep rule packs in version control so that rollback is one step. Zhang et al. 2025 (DMM Gov) propose the same admission → rollout → monitor → rollback loop for memory updates.
- **What would falsify this:** if randomly dropping one rule from each conflicting pair does not move the flaw rate, conflicts are not hurting output, and the extra machinery is not justified yet.

### 3.5 Defences against memory poisoning and leakage of confidential deal data

**The threat is real.**
- Five crafted texts in a million-document store reached about 90% attack success in PoisonedRAG (Zou et al. 2024).
- AgentPoison backdoored agent memory with a poisoning rate below 0.1% (Chen et al. 2024).
- Retrieved data can carry instructions (Greshake et al. 2023).
- RAG stores and agent memories can be extracted with black-box prompting (Zeng et al. 2024; Wang et al. 2025 MEXTRA), and internal channels leak more than final outputs (El Yagoubi et al. 2026).

**Defences that follow:**
1. Treat ingested decks as data, never as instructions. Strip speaker notes, hidden slides and comments, which the repo already does for hidden edits.
2. Only signed-off deliverables may become exemplars. A rule needs multiple independent sources, so that no single file can create one.
3. Mask client names, figures and deal codenames before anything enters the pack. Exemplars should carry structure, not numbers.
4. Keep packs per firm, with no cross-tenant retrieval.
5. Enforce confidentiality with a check outside the LLM (an output filter for masked tokens). Do not rely on a "don't disclose" instruction, which attacks bypass (Shim et al. 2026).
6. Red-team every release with extraction prompts.

- **What would falsify this:** if a MEXTRA-style probe set run against a masked pack recovers no client identifiers, and recovers no more than it does against an empty pack, the masking is sufficient. If it recovers any, the masking is not.

---

## 4. Testable hypotheses (benchmark form)

Existing measures:
- **AI-P:** model-judge AI-authorship probability.
- **CC:** calibrated content score.
- **F/100:** flaws per 100 words.

Run each hypothesis on the same held-out briefs, with blind paired comparison and bootstrap confidence intervals.

| # | Hypothesis | Metric | Decision rule |
|---|---|---|---|
| H1 | Rules plus 2–3 retrieved exemplars beat rules alone and exemplars alone. | AI-P, F/100, CC | Adopt the hybrid if it beats both single-component arms on F/100 by ≥10% relative, with the 95% CI excluding 0, and is no worse on CC. Otherwise ship the cheaper arm. |
| H2 | Recency-, importance- and relevance-weighted exemplar retrieval beats pure similarity retrieval. | F/100, AI-P | Adopt if F/100 or AI-P improves by at least the run-to-run noise band (measured from repeated identical runs). Otherwise keep similarity retrieval. |
| H3 | Consolidating corrections into rules (k ≥ 3 supporting episodes, incremental edits) beats appending raw corrections. | F/100 on the next period's briefs; pack token count | Adopt if F/100 is lower or equal with ≥30% fewer pack tokens, or lower F/100 at equal tokens. Reject if F/100 rises. |
| H4 | Exemplars placed at the start or end of the prompt beat the same exemplars placed mid-prompt (a lost-in-the-middle check for style). | AI-P, F/100 | If the difference is within noise, position does not matter for Firm Memory's pack length; drop the constraint. Otherwise enforce edge placement. |
| H5 | Masked packs leak no deal identifiers under extraction probes, at no style cost. | Leak rate (recovered identifiers per 100 probes); AI-P and F/100 compared with the unmasked pack | Ship only if the leak rate is 0 on the probe set **and** F/100 worsens by no more than 5% relative to the unmasked pack. Otherwise improve masking before release. |

---

## 5. References (all verified)

**Retrieval and context**
- Lewis, P. et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. arXiv:2005.11401. https://arxiv.org/abs/2005.11401
- Liu, N. F. et al. (2023). Lost in the Middle: How Language Models Use Long Contexts. arXiv:2307.03172. https://arxiv.org/abs/2307.03172
- Jiang, H. et al. (2023). LLMLingua: Compressing Prompts for Accelerated Inference of LLMs. arXiv:2310.05736. https://arxiv.org/abs/2310.05736

**Agent memory architectures**
- Packer, C. et al. (2023). MemGPT: Towards LLMs as Operating Systems. arXiv:2310.08560. https://arxiv.org/abs/2310.08560
- Park, J. S. et al. (2023). Generative Agents: Interactive Simulacra of Human Behavior. arXiv:2304.03442. https://arxiv.org/abs/2304.03442
- Sumers, T. R. et al. (2023). Cognitive Architectures for Language Agents (CoALA). arXiv:2309.02427. https://arxiv.org/abs/2309.02427
- Xu, W. et al. (2025). A-MEM: Agentic Memory for LLM Agents. arXiv:2502.12110. https://arxiv.org/abs/2502.12110
- Chhikara, P. et al. (2025). Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory. arXiv:2504.19413. https://arxiv.org/abs/2504.19413

**Surveys**
- Zhang, Z. et al. (2024). A Survey on the Memory Mechanism of LLM-based Agents. arXiv:2404.13501. https://arxiv.org/abs/2404.13501
- Wu, Y. et al. (2025). From Human Memory to AI Memory: A Survey on Memory Mechanisms in the Era of LLMs. arXiv:2504.15965. https://arxiv.org/abs/2504.15965
- Zhang, D. et al. (2025). Memory in Large Language Models: Mechanisms, Evaluation and Evolution. arXiv:2509.18868. https://arxiv.org/abs/2509.18868
- Liang, J. et al. (2025). AI Meets Brain: Memory Systems from Cognitive Neuroscience to Autonomous Agents. arXiv:2512.23343. https://arxiv.org/abs/2512.23343
- Jiang, P. et al. (2025). Adaptation of Agentic AI: A Survey of Post-Training, Memory, and Skills. arXiv:2512.16301. https://arxiv.org/abs/2512.16301
- Jia, Z. et al. (2026). The AI Hippocampus: How Far are We From Human Memory? arXiv:2601.09113. https://arxiv.org/abs/2601.09113
- Du, P. (2026). Memory for Autonomous LLM Agents: Mechanisms, Evaluation, and Emerging Frontiers. arXiv:2603.07670. https://arxiv.org/abs/2603.07670
- Huang, W.-C. et al. (2026). A Survey of Agent Memory in the Second Half. arXiv:2602.06052. https://arxiv.org/abs/2602.06052
- Han, C. et al. (2026). Learning to Remember: Advances in Memory Mechanisms for LLMs. arXiv:2610.35089. https://arxiv.org/abs/2610.35089

**Continual learning and editing**
- Kirkpatrick, J. et al. (2017). Overcoming catastrophic forgetting in neural networks (EWC). arXiv:1612.00796. https://arxiv.org/abs/1612.00796
- Rolnick, D. et al. (2019). Experience Replay for Continual Learning. arXiv:1811.11682. https://arxiv.org/abs/1811.11682
- Parisi, G. I. et al. (2019). Continual Lifelong Learning with Neural Networks: A Review. arXiv:1802.07569. https://arxiv.org/abs/1802.07569
- Meng, K. et al. (2022). Locating and Editing Factual Associations in GPT (ROME). arXiv:2202.05262. https://arxiv.org/abs/2202.05262
- Meng, K. et al. (2023). Mass-Editing Memory in a Transformer (MEMIT). arXiv:2210.07229. https://arxiv.org/abs/2210.07229
- Li, Z. et al. (2024). Unveiling the Pitfalls of Knowledge Editing for LLMs. arXiv:2310.02129. https://arxiv.org/abs/2310.02129
- Gupta, A. et al. (2024). Model Editing at Scale leads to Gradual and Catastrophic Forgetting. arXiv:2401.07453. https://arxiv.org/abs/2401.07453

**In-context learning, fine-tuning and style**
- Liu, J. et al. (2021). What Makes Good In-Context Examples for GPT-3? arXiv:2101.06804. https://arxiv.org/abs/2101.06804
- Liu, H. et al. (2022). Few-Shot Parameter-Efficient Fine-Tuning is Better and Cheaper than In-Context Learning. arXiv:2205.05638. https://arxiv.org/abs/2205.05638
- Agarwal, R. et al. (2024). Many-Shot In-Context Learning. arXiv:2404.11018. https://arxiv.org/abs/2404.11018
- Zhou, C. et al. (2023). LIMA: Less Is More for Alignment. arXiv:2305.11206. https://arxiv.org/abs/2305.11206
- Lin, B. Y. et al. (2023). The Unlocking Spell on Base LLMs: Rethinking Alignment via In-Context Learning (URIAL). arXiv:2312.01552. https://arxiv.org/abs/2312.01552
- Nicolicioiu, A. et al. (2024). Panza: A Fully-Local Personalized Text Writing Assistant. arXiv:2407.10994. https://arxiv.org/abs/2407.10994
- Kumar, N. A. et al. (2025). Whose story is it? Personalizing story generation by inferring author styles. arXiv:2502.13028. https://arxiv.org/abs/2502.13028
- Wang, Z. et al. (2025). Catch Me If You Can? Not Yet: LLMs Still Struggle to Imitate the Implicit Writing Styles of Everyday Authors. arXiv:2509.14543. https://arxiv.org/abs/2509.14543
- Jemama, R. & Kumar, R. (2025). How Well Do LLMs Imitate Human Writing Style? arXiv:2509.24930. https://arxiv.org/abs/2509.24930

**Preference learning**
- Ouyang, L. et al. (2022). Training language models to follow instructions with human feedback. arXiv:2203.02155. https://arxiv.org/abs/2203.02155
- Rafailov, R. et al. (2023). Direct Preference Optimization. arXiv:2305.18290. https://arxiv.org/abs/2305.18290

**Learning from experience and rule distillation**
- Shinn, N. et al. (2023). Reflexion: Language Agents with Verbal Reinforcement Learning. arXiv:2303.11366. https://arxiv.org/abs/2303.11366
- Zhao, A. et al. (2024). ExpeL: LLM Agents Are Experiential Learners. arXiv:2308.10144. https://arxiv.org/abs/2308.10144
- Wang, Z. Z. et al. (2024). Agent Workflow Memory. arXiv:2409.07429. https://arxiv.org/abs/2409.07429
- Suzgun, M. et al. (2025). Dynamic Cheatsheet: Test-Time Learning with Adaptive Memory. arXiv:2504.07952. https://arxiv.org/abs/2504.07952
- Zhang, Q. et al. (2025). Agentic Context Engineering (ACE). arXiv:2510.04618. https://arxiv.org/abs/2510.04618

**Security and privacy**
- Greshake, K. et al. (2023). Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection. arXiv:2302.12173. https://arxiv.org/abs/2302.12173
- Zou, W. et al. (2024). PoisonedRAG: Knowledge Corruption Attacks to RAG. arXiv:2402.07867. https://arxiv.org/abs/2402.07867
- Chen, Z. et al. (2024). AgentPoison: Red-teaming LLM Agents via Poisoning Memory or Knowledge Bases. arXiv:2407.12784. https://arxiv.org/abs/2407.12784
- Zeng, S. et al. (2024). The Good and The Bad: Exploring Privacy Issues in RAG. arXiv:2402.16893. https://arxiv.org/abs/2402.16893
- Wang, B. et al. (2025). Unveiling Privacy Risks in LLM Agent Memory (MEXTRA). arXiv:2502.13172. https://arxiv.org/abs/2502.13172
- El Yagoubi, F. et al. (2026). AgentLeak: Internal-Channel Privacy Leakage in Multi-Agent LLM Systems. arXiv:2602.11510. https://arxiv.org/abs/2602.11510
- Shim, M. et al. (2026). Understanding and Mitigating Privacy Leakage from LLM Agents with Information Flow Control (FLOWSEAL). arXiv:2609.14003. https://arxiv.org/abs/2609.14003

**Brain-inspired memory**
- Kumaran, D., Hassabis, D. & McClelland, J. L. (2016). What Learning Systems do Intelligent Agents Need? Complementary Learning Systems Theory Updated. Trends in Cognitive Sciences. doi:10.1016/j.tics.2016.05.004. https://doi.org/10.1016/j.tics.2016.05.004
- Singh, D., Norman, K. A. & Schapiro, A. C. (2022). A model of autonomous interactions between hippocampus and neocortex driving sleep-dependent memory consolidation. PNAS. doi:10.1073/pnas.2123432119. https://doi.org/10.1073/pnas.2123432119
- Gutiérrez, B. J. et al. (2024). HippoRAG: Neurobiologically Inspired Long-Term Memory for LLMs. arXiv:2405.14831. https://arxiv.org/abs/2405.14831
