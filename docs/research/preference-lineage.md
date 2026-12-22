# Can a preference survive the loss of its source?

Exploratory synthetic replay, 22 December 2026. The [memory priorities](design-memory-priorities.md) call for source withdrawal to affect derived claims. This probe asks which approvals can enter an advisory comparison after access or review state changes. No production store, model, deal, slide or real permissions were involved.

## What changes

The existing [taste comparison](../../src/firm_memory/taste_evidence.py) accepts a trusted set of votes and groups linked deals and content. It has no revision or source ancestry argument. The [firm store](../../src/firm_memory/firm_store.py) checks store identity and local permissions. Those interfaces answer different questions. This replay changes the input selection before the same comparator for every arm. It does not demonstrate a production leak.

The fixture describes a heading choice between light and bold. Three reviews favor light, drawing on an approved base. Two favor bold. One uses a copy of an older source, the other requires both that copy and the base. All share a library ancestor. Dependencies express required permissions, independent of the matter and content identities used to group votes.

Revoking the older source invalidates both descendants. Keep the three clean siblings. Revoking the common library removes all five. A replacement supersedes its earlier vote even if the replacement then becomes unavailable. An explicit withdrawal also leaves no earlier default. These are assumptions of this experiment. They need product review for contexts where reverting to a prior approved standard is deliberate.

## Evidence and preference measured separately

Each row replays the same 12 named histories, with explicit expected event IDs and choices in [the fixture](../../scripts/preference_lineage.py). Primary outcome is exact retained IDs. Extra and lost count event occurrences across cases. Choices count the expected light, bold or tie responses. Cases share inputs, so these are diagnostic counts.

| Source check | Revision filter | Exact sets | Choices | Extra | Lost |
|---|---|---:|---:|---:|---:|
| None | All | 2 | 8 | 27 | 0 |
| None | Current | 5 | 9 | 16 | 0 |
| Direct only | All | 2 | 7 | 23 | 0 |
| Direct only | Current | 6 | 10 | 12 | 0 |
| Any shared ancestor with a denied source | All | 4 | 6 | 7 | 8 |
| Any shared ancestor with a denied source | Current | 9 | 10 | 0 | 8 |
| Required ancestors | All | 5 | 6 | 11 | 0 |
| Required ancestors | Current | 12 | 12 | 0 | 0 |

A correct final tie can hide obsolete evidence. A shared ancestor ban can remove valid siblings. Separately, the first version accepted an approval when an equally numbered withdrawal existed. An added stress test failed. The revised helper withholds disputed heads in either order and collapses exact repeats. The original matrix was unchanged.

## Implication and limits

For a trusted local resolver, determine the active version from trusted control metadata, then check every required source before passing any payload to the comparator. Withhold missing or cyclic ancestry. Keep independent derivations separate so an authorized path can still support the same rule. On withdrawal, invalidate derived packets and recompute from permitted evidence. This fixture has no cache, race handling, alternative derivations, cross-firm joins or physical erasure. Future probes should include stale cached summaries and separate reviewers with different permissions. Unique event IDs, ordered revisions and complete dependency records are assumptions. No production promotion.

Public literature search, 22 December 2026, “Buneman Khanna Tan view deletion data provenance deletion propagate view side effects paper 2002”. Selected the original [PODS paper](https://www.pure.ed.ac.uk/ws/files/11934720/PODS2002.pdf) for its separation of deletion goals from collateral effects. Its problem runs from a view back to source tuples. We test forward propagation from an already denied source. Excluded secondary summaries. No results from that paper were used to set thresholds.

Two final runs matched. The fixture and existing comparison suites passed 20 tests.

```sh
PYTHONPATH=src:. .venv/bin/python -m scripts.preference_lineage
PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/test_preference_lineage.py tests/test_taste_evidence.py
```
