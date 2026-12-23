# Board 2 independent layout review

Exploratory extension of [R05](protocols/R05.md), 22 December 2026. A coordinator aware of prior aggregate outcomes extracted only the public display list (const Q) and its 72 PNG appearances. The SHA-256 of the exact JSON array text followed by original left and right PNG bytes in display order is `5b7d0bb0e63389c10cb01230940e9bd234aad4ab4d720f92e3f30a6d0ab93569`. The private assignment key and individual owner responses were left unopened. This is separate from the frozen 78-pair replay.

Three fresh OpenAI contexts saw pairs 1–12, 13–24 and 25–36 respectively in order, resized within 800 × 640 per side with a neutral six-pixel gutter. The prompt asked which side would need fewer layout edits for a top-bank board book, allowing ties, with a reason and separate as-is acceptability for each side. All 36 records were valid on the first pass. No regeneration or voting across readers. This variant did not offer a fourth “both wrong” relative preference. Two absolute rejections were allowed.

| Measure | Result |
|---|---:|
| Unique image pairs by original byte hashes | 30 |
| First appearances, left / right / tie | 11 / 19 / 0 |
| First appearances accepted as delivered | 29 / 60 |
| Swaps retaining the same underlying winner | 6 / 6 |
| Individual slide acceptance retained on swaps | 10 / 12 |

The reviewer can prefer one layout consistently while changing its readiness judgment. Six repeats are scant evidence. Preference stability does not establish agreement with the owner or with bankers. Do not use this as a production ranker. Images, records and verification stay in the local b2-review directory. Shared the path with the local research inbox in codex-048.

## Protocol cross-reference, 23 December 2026

[Board 2 amendment 1](protocols/Board2-human.md) designated an R05-style OpenAI reviewer as the H-gpt arm. The descriptive work above is the candidate record for that arm. The custodian was asked to verify assignment, timing and answer compatibility before scoring against frozen responses. Until that review, do not treat this as a scored human comparison or use it to validate a ranking weight.
