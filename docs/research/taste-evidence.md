# Which choices should carry over to a new exhibit?

Exploratory engineering probe, 22 December 2026. Synthetic decisions only. No private reviews, slides or new model calls.

## Where preference disappears

1. The Project Seam study used an authored deck. As recorded in [its report](seam-cim.md), the result does not measure an automatic firm's preference model.
2. In the separate automatic path, `house.variants` makes one content specification. `compose.candidates` varies arrangement and panel placement. If every candidate still shows a maturity table, ranking them cannot recover a missing runoff chart.
3. `compose.compose` filters by hard limits and score slack before choosing for diversity. `house.variants` adds a reference-style term to the arrangement score. Neither receives explicit reviewer choices. `rank.decisive` drops repeats and ties for its research fitting task, so agreement on swapped views cannot be inferred from those training pairs alone. Leave that historical experiment unchanged.
4. [R05](protocols/R05-results.md) found only 56 stable decisions across 68 reorientations. Selecting a winner on every display would turn some presentation-order differences into apparent stylistic preferences.

## Advisory comparison

In a trusted local process, present two factually sound, already checked exhibits of the same evidence. Record a specific contrast that the analyst actually reviewed. Use stable names for treatments, not left/right positions or file names. Keep audience and task context in a controlled task ID. If the alternatives change the message, do not treat that choice as a design label.

```python
from firm_memory.taste_evidence import compare

scope = dict(firm="demo", reviewer="reviewer-1", task="sell-side:cim:contract-maturity",
             left="runoff", right="maturity-bars")
votes = [dict(**scope, source="human", choice="A", deal=d, content=c)
         for d, c in [("alpha", "x"), ("beta", "y"), ("gamma", "z")]]
advice = compare(votes, **scope, deal="delta", content="w")
assert advice["choice"] == "A" and advice["wins_A"] == 3
```

Use the counts to explain why a reviewer might inspect one candidate first. A tie keeps both. This function does not change the default generator, apply preferences to unseen treatment pairs, overrule hard checks, store labels, authenticate reviewers or approve a deliverable. An upstream caller must bind the authenticated firm and reviewer to trusted records, restrict input permissions and use canonical transaction families and near-duplicate content group IDs. Distinct IDs for copies that have no linking record can still inflate support. The code cannot detect that omission from pair labels alone.

Inside the exact firm, reviewer and task, records sharing either a deal family or a content group are connected transitively. Hold out every component touching the target. For the named comparison, count each other component once. A tie or disagreement anywhere in that component makes it abstain. A provisional suggestion needs three winning groups, no other decisive winner and at least 75% of the groups including abstentions. These are conservative pilot settings, not estimates of confidence. One conflicting independent group stops the suggestion. No evidence crosses reviewer boundaries.

## Checks and limits

Run `PYTHONPATH=src .venv/bin/python -m pytest -q tests/test_taste_evidence.py tests/test_rank.py`. The tests exercise all 1,024 five-group histories of A, B, tie and conflicted votes, checking side reversal, order and duplication invariance. Exactly 22 histories support a suggestion under this artificial balanced enumeration. This figure says nothing about expected product coverage. Other controls include transitive alias links, a held-out target, 100 copies of a vote and unrelated firms, reviewers, sources and tasks.

For a future prospective pilot, split by related deal and shared assets before collecting results. Compare the suggested first exhibit with a randomly ordered alternative on new content. Report coverage, conditional agreement, time to approved slide and numerical errors separately. Preserve no-preference responses and test whether the assisted reviewer changes their choice when blinded. This follows the grouped evaluation rationale in the [R05 literature review](protocols/R05-results.md).
