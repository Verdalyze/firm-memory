# How memory is kept, and what it means for Firm Memory

Four literature reviews, 22 December 2026. Each was written by a separate research agent, and their citations were checked against PubMed, Crossref, Semantic Scholar or arXiv. I spot-checked four key references by hand (two arXiv ids, two DOIs). Summaries rest mostly on abstracts, not full texts. Codex's independent notes on the same questions are [memory-agents](../memory-agents.md), [memory-consolidation](../memory-consolidation.md) and [memory-retrieval](../memory-retrieval.md).

| Review | Question |
|---|---|
| [brain-memory](brain-memory.md) | How does the brain encode, consolidate, update and forget? |
| [expertise-and-taste](expertise-and-taste.md) | How do experts hold taste: chunks, exemplars, tacit knowledge? |
| [ai-memory](ai-memory.md) | How do LLM and agent systems implement memory, and how does it fail? |
| [organizational-memory](organizational-memory.md) | Where does a firm's memory live, and how is it kept or lost? |

## Where the four agree

1. **Two stores, not one.** The brain pairs a fast store of specific episodes (hippocampus) with a slow store of general structure (neocortex). Expert judgement works the same way: similarity to remembered cases, plus prototypes. AI memory is converging on episodic retrieval plus distilled rules. *For us:* a pack should hold approved exemplars, retrieved by similarity, and a short set of distilled rules that always apply. Rules alone lose the unspoken style. A cited 2025 study finds models still fail to imitate everyday authors' implicit style from instructions alone.
2. **Consolidate slowly, from independent evidence.** In the brain, a regularity becomes general knowledge when it predicts new cases, not because it is frequent. *For us:* a rule is promoted only if independent decks support it and it predicts held-out pages. Twenty copies of one template are one piece of evidence. This is Codex's *duplicate invariance* test, a direct operationalisation.
3. **Learn mainly from corrections.** Prediction error drives learning in the brain. Contrastive pairs and corrected errors are among the strongest effects in human learning, and reflection over failures works in agents. Organisational research says the "why" behind a correction is the most often lost knowledge. *For us:* the most valuable record is the draft against the partner's final, stored as "changed X to Y, because…". A one-click reason makes it teachable.
4. **Whole patterns, not atoms.** Experts remember page-level templates with slots. Chess masters remember board chunks, not single pieces. *For us:* learn page compositions (chart plus strip plus notes column), not isolated rules like "title 22pt". The page-anatomy study agrees: the biggest visible gap is composition.
5. **Updating and forgetting are features.** Recalling a memory makes it modifiable again (reconsolidation), and forgetting helps generalisation. Firms that do not deliberately unlearn keep reproducing old practice. *For us:* rules carry a last-confirmed date, a source and a version. Superseded conventions fade but stay revivable. Every change can be rolled back.
6. **Memory can be poisoned, can leak, and can homogenise.** A handful of planted texts corrupts a retrieval store. Memory can be extracted with ordinary prompts. In the BCG field study, AI made consultants' ideas more alike. *For us:* only signed-off decks become exemplars, and client identifiers are masked before anything enters the pack. Formatting rules are enforced, while storyline defaults are only suggested, and the variety between decks is tracked.

## What documents alone cannot give us

All four reviews point to the same blind spot. Finished decks show *what* the firm does, not *why*, nor which rules are hard and which soft. The partner-specific layer (transactive memory: who knows what) is also invisible in final files. That argues for two things:
- reading review traces: tracked changes, comments, draft against sent;
- short elicitation, where a partner compares two renders that differ on one feature. Their answers are checked against their actual edits, because self-reports drift.

## Candidate experiments (to be registered one at a time, with the owner's priority)

| Id | Hypothesis | Metric | Source |
|---|---|---|---|
| M1 | Rules plus nearest approved exemplars beat either alone for style | Blind preference and AI score vs the real page, set R | ai-memory, expertise, Codex consolidation |
| M2 | Promotion that requires independent support resists duplicated templates | Codex's duplicate invariance, with false and true promotion controls | brain-memory, Codex |
| M3 | Corrections stored as before/after pairs transfer better than restated rules | Edit distance to the partner's final on held-out pages | expertise, brain-memory |
| M4 | Partner-level rules predict that partner's edits better than firm-level rules | Held-out edit prediction | organizational-memory |
| M5 | Retrieval returns the right version and its provenance | Codex's joint (value, version, slide, role, date) accuracy | Codex retrieval, ai-memory |

M3 and M4 need review traces (draft against final), which our public SEC corpus does not have. They wait for pilot data. M1, M2 and M5 can run on public material.
