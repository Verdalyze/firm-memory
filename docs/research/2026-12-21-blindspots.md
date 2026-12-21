# When a flagged page wins

Offline replay of historical blind H25-GPT. Both HTML rounds cover the same 35 tasks. For each rendering I compared two saved flaw reviews against a fresh Chrome measurement and read both presentation orders in each saved pair review. No regeneration, new model calls or changes to historical scores. These are repeated measurements on the same tasks.

| Chrome text warning | Neither review flagged | One flagged | Both flagged |
|---|---:|---:|---:|
| Yes | 0 | 0 | 32 |
| No | 29 | 2 | 7 |

The saved reviews missed **zero of 32** Chrome warnings at slide level. This does not establish that each individual defect was caught. The nine apparent false alarms among 38 Chrome negatives need separate treatment. The existing audit measures overlapping text rectangles and text crossing the canvas boundary. It skips SVG, shapes, rules and small overlaps. I inspected all nine saved renders.

- Bowhead summary in both rounds, GUESS summary in round one, KORE summary and DCF in round two, and Soho precedents in round two show footer interference, a source in a table, or clipping. Bowhead round two visibly truncates its rightmost endpoint and tick. These six should go back to layout review.
- Baldwin DCF in round one and Baldwin and GUESS summaries in round two have vertical markers at or near labels. Readability impact is debatable. The latter two were flagged only once. I would review these three manually before rejecting. This inspection was informed by the warnings, so it cannot establish a calibrated false positive rate.
- The 35 original bank images drew warnings on three distinct pages across the saved reviews, Bowhead, KORE and Baldwin summaries. I checked those originals. All use vertical price markers near labels or callouts. Crossing a valuation bar serves a purpose and does not by itself obscure a number. Treat the original as a comparison, not an error-free negative control. There is no original DOM.

## What escaped

The pair prompt asks for relative board preference. It sees no flaw report. Of 26 candidates preferred in all four votes, seven had at least one overlap or clipping warning, five had two, and two also triggered Chrome. The two Chrome cases are both rounds of g75849dsp125, where the source collides with the fairness-opinion statement in round one and the selected-transactions row in round two. A unanimous win alone therefore admits visible problems. Both flaw reviews flagged 39 candidates overall. Using repeated warnings as a review queue would send five unanimous winners back for inspection. No historical scores were recomputed under that rule.

In the ten-page Soho House benchmark PDF, pages 1 and 2 map to Morgan Stanley page 18. The first puts notes on the valuation heading and spills beyond the canvas. The second writes over the peer median. Both got two flags and four losses each. Page 5 maps to bank page 19. Its source crosses the bottom table border, which both reviews caught and Chrome missed. Both pair reviews chose whichever slide appeared second. Page 3, the other version of the same exhibit, drew identical order-dependent preferences without a collision flag. Pages 7 and 9 both won unanimously against bank page 9 despite the human design concerns. An HTML versus bank comparison cannot measure a preference for the neighboring native version.

The preview assembled all rendered outputs, including known failures. Keep that archive for diagnosis. For a deliverable, hold confirmed collisions regardless of relative votes, inspect chart labels and rule crossings, and rerender after correcting the affected region. Reserve note space before laying out the table and compare the export with its bank page. Check financial completeness separately. A layout pass cannot establish that a bridge is present.

Run from the repository root with Chrome and Pillow installed.

```sh
python scripts/research_blindspots.py
python -m pytest tests/test_research_blindspots.py
```

## Screening replay

Run `python scripts/release_screen.py` in the research environment with Chrome and Pillow. It writes one entry per task and HTML attempt to the local corpus/research/h25-review-queue.json file. The browser flagged 32 renderings for repair, and the review-only warnings sent nine more to inspection. The 29 other outputs cover 22 of 35 distinct tasks. They proceed to evidence review, with no automatic approval. The screen would hold seven of 26 unanimous preference winners, including two with browser warnings. Thirteen tasks have no clear HTML candidate from either pass. This is a retrospective queue, not a claim that every warning was a defect.
