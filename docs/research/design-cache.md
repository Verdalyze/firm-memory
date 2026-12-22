# A correct-looking recommendation can have stale evidence

Exploratory replay on 22 December 2026. No slide generation, model calls, private records or production cache changes. This combines the [public profile histories](design-updates.md) with [synthetic approval lineage](preference-lineage.md). It tests which changes require rebuilding a derived recommendation.

## Replay

Group the existing 45 observations into nine series and role histories. Six belong to the same fixed income publication. For each history, reset and apply twelve paired transitions. Controls are no change, identical duplicate events and a sibling denial. Interventions deny the newest source, its parent or the root, restore the parent, replace or withdraw approval, add a conflicting head, deny a replacement, or change approval and access together. A replacement increases heading size by five points. Each event here represents approval of its associated observation. No human feedback is inferred from the public pages.

The fixture specifies the expected eligible IDs independently. The existing resolver must agree before scoring. The cache contains all eligible contributing records plus the derived profile. A hit uses the prior contributor set with immutable observation versions. A rebuild resolves the current set. Both use the same deterministic profile reducer, so the visible check measures divergence from fresh replay and cannot certify the reducer's quality. Exact means equal eligible IDs and profile. Extra and missing count individual event occurrences across fixtures. The tests are deliberately constructed, with no estimate of real-world frequencies or latency.

## Results for the reducer that projects confirmed fields onto one observed page

| Invalidation trigger | Hits | Visible matches / 108 | Exact / 108 | Extra | Missing |
|---|---:|---:|---:|---:|---:|
| Never | 108 | 90 | 27 | 144 | 27 |
| Direct source access | 90 | 99 | 45 | 90 | 18 |
| Required ancestor or source access | 63 | 108 | 72 | 36 | 9 |
| Approval history changes | 63 | 99 | 72 | 63 | 9 |
| Both triggers, either sufficient | 27 | 108 | 108 | 0 | 0 |
| Always replay | 0 | 108 | 108 | 0 | 0 |

Ancestry alone left 36 incorrect evidence sets invisible to profile comparison. Never rebuilding yielded 67 visible matches with the latest-page reducer and 90 with per-field confirmation. All three reducers retained only 27 exact sets under unconditional reuse. The 27 combined hits are the three controls across nine histories. Monitoring denied inputs matters as well as authorized ones because restoring a source can make its evidence eligible again.

## Counterexample to both triggers

The table assumes static dependency links and immutable source contents. In a separate test, keep the same approved event on copy and deny new throughout. Add new as a required parent of copy. The eligible set changes from one to zero although neither the denial set nor the event set changes. Both triggers would miss this edit. Include dependency and source versions in the cache validity check or recompute on graph edits. This is an experimental recommendation. The exercise does not test real permissions, concurrency, tenant isolation or availability during invalidation.

## Reproduce

Use the existing local observations from the [history study](design-history-replay.md). Two runs matched exactly.

```sh
PYTHONPATH=src:. .venv/bin/python -m scripts.design_cache
PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/test_design_cache.py tests/test_design_updates.py tests/test_preference_lineage.py
```
