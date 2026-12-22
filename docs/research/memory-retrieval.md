# Can Firm Memory retrieve the right version and prove where it came from?

In the [IHS operating projections](protocols/IHS-projection-evidence.md), management and Street both show $1.9bn of revenue for 2027E. Their growth rates are 5.6% and 7.1%. A system can return the right dollar figure from the wrong row, pass a numeric check and then explain the wrong forecast. **Score the answer together with the source that supports it.**

## What human experiments suggest

- In [four source-memory experiments, Chen et al. (2026)](https://pubmed.ncbi.nlm.nih.gov/42204016/), people confused how a familiar item had been presented more often when it had appeared in different formats. Errors persisted with one item per trial. A useful control repeats identical content under conflicting source labels.
- [Context reinstatement experiments (2026)](https://pubmed.ncbi.nlm.nih.gov/41577941/) found that repeating a background helped participants detect a changed word association and recall both responses. [Cox et al. (2026)](https://pmc.ncbi.nlm.nih.gov/articles/PMC13751585/) found distinct interference patterns across delays. Older answers intruded more often on delayed tests of newer associations. Recalling that a change occurred helped distinguish the two. Test retrieval of both versions and their order.
- [Anderson, Bjork and Bjork (1994)](https://pubmed.ncbi.nlm.nih.gov/7931095/) found that selectively practicing some category members impaired later recall of related unpracticed members compared with untouched categories. The effect varied by item frequency. Check whether overrepresented examples crowd out a valid exception.

These human findings motivate controls. They do not establish a software forgetting mechanism, an appropriate decay rate or the value of a particular index.

## Three proposed local tests

1. **Source attribution.** Build matched questions with equal and unequal values across two sources. Compare plain text search with the same search retaining row, unit, basis, date, document and page on each result. Require the correct value and supporting row together. Report the share of numerically correct answers with a wrong citation. Withhold the correct row on a second pass and count unsupported answers.
2. **Changed instructions.** Seed an approved formatting rule, its dated replacement, a later unapproved draft and a concurrent exception for another exhibit. Ask what applied before and after the change. Cross a version link on/off with recency weighting on/off. Hold authorization and approval checks fixed. Measure stale answers, future information used on historical queries and correct abstentions on unresolved conflicts. Vary dates independently of the number of intervening documents. The [current edit grader](../../src/firm_memory/grade.py) halves one factor each year. That is a comparator for ranking, never a retention policy.
3. **Coverage under repetition.** Add 0, 5 or 20 copies of the common case. Keep an unrelated rule as a control. Compare the [two highest-graded eligible examples](../../src/firm_memory/standard.py) with two selected from distinct applicable contexts. Score exception recall at two, ordinary-case accuracy and how often the exception gets applied outside its scope. Freeze grades to isolate selection, then recompute them to measure any additional effect from repeated evidence.

Use synthetic histories first. Keep retrieved examples local and enforce firm and matter permissions before ranking. Freeze answer keys and unseen deal families before a decision run. Pair variants on the same questions and evidence budget, average within deal, and report paired differences by family. The primary outcome is joint answer-and-source accuracy. Reject any variant that retrieves unauthorized evidence, even if it abstains afterward.

## Evidence scope

Targeted search on 22 December 2026 across PubMed, PubMed Central and publisher pages using “source monitoring source attribution errors”, “proactive interference change recollection”, “context-cued study-phase retrievals” and “retrieval induced forgetting”. Selected primary human experiments with directly testable contrasts, prioritizing 2025–26 and the classic selective-practice study. Used the Cox full text and indexed abstracts for the other three. Excluded reviews, animal work and neural associations without a corresponding behavioral contrast. These are proposals, separate from the [agent-memory evidence review](memory-agents.md).
