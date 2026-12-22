# Can a template change one field at a time?

Exploratory public replay, 22 December 2026. Use the [dated source mapping](design-history-replay.md). No slide generation, private inputs, client preferences or production changes. The public observations come from 45 pages in 20 editions, with 36 later-page comparisons. Each query can use strictly earlier editions of the same series and reviewed role. The series and their changes were already known during design. This tests updating after ingestion, with no blind scores.

## Predicting the next observed profile

A complete match requires the same canvas, heading font with size and color, dominant body font with size, and upper-left heading box. Equality uses the stored precision. Small changes in text encoding can move the heading box even when appearance seems identical. The four publication series are the relevant units. Fixed income has six pages per edition, only four transitions. All five policies matched all 24 fixed income observations and the single transportation pair. They diverged on the two changing series.

| Policy | Cybersecurity complete / 6 | Chemicals complete / 5 | Headings / 11 | Unseen combinations / 11 | Planted errors accepted / 54 |
|---|---:|---:|---:|---:|---:|
| First profile forever | 0 | 0 | 0 | 0 | 0 |
| Latest profile | 0 | 2 | 8 | 0 | 54 |
| Two editions per field | 1 | 1 | 5 | 4 | 0 |
| Immediate heading and canvas reset | 1 | 3 | 8 | 3 | 28 |
| Two editions then nearest real example | 1 | 2 | 5 | 0 | 5 |

The two-edition rule starts with the first page and changes a field only after two consecutive distinct files in different sampled editions show the same value. Missing quarters do not break the sequence. The hybrid accepts headings immediately and resets all fields on a canvas change. This avoids placing old portrait coordinates on a new landscape page. The adaptive fifth arm takes the actual prior example matching the most confirmed fields, preferring recent ties.

In cybersecurity, the switch to Segoe UI Light repeated while the measured heading origin moved from y43.4 to y47.8. Confirming separately retained the obsolete y20.5 origin alongside the newer heading. The fifth arm removes such combinations by construction, but also accepts five corrupted origins on ties. The hybrid accepts all 27 corrupted heading sizes and one corrupted origin during the canvas change. The unchanged first profile rejects faults simply because it cannot learn. No policy warrants automatic promotion here.

## Stress and reproducibility

For each query with at least two earlier observations, add 5 pt to the latest heading size or heading y position in separate trials. Count adoption of the injected value, independently of target accuracy. These 27 pairs are synthetic and correlated. The earlier history is clean. Repeated mistakes across independent issues, a corrupted first observation, approval conflicts and cross-client authorization remain untested. Reversing arrival order and inserting 20 exact copies of the latest observation left every prediction unchanged. The initial duplicate check used only source digest. A separate failing test exposed two distinct files from the same issue confirming each other. The final replay checks both issue and digest, and rejects conflicting profiles at either key.

Run `.venv/bin/python -m scripts.design_updates` from the checkout with the existing public replay observations, SHA-256 `4ebe02e5a6ad9355f18df919fefad7bd086d0e51d9c2254adc72cbd1f1731b97`. Columns after series and policy are comparisons, complete matches, canvas, heading, body, origin, unseen combinations, injected errors, adopted heading errors and adopted origin errors. Two runs agreed exactly. Five tests passed with `PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/test_design_updates.py`.

Targeted reference check on 22 December 2026, [LongMemEval](https://arxiv.org/abs/2410.10813), using the original abstract for the distinction between knowledge updates and temporal reasoning. This replay uses independently designed rules and no conversational scores.

For the next study, return one dated whole example alongside a list of contested fields. Mark changed but unconfirmed attributes for review before a client rule can change. Test separate signer approvals and reversals against later issues from new publishers.
