# Head of research: synthesis of rounds 1-3

Date: 2026-12-22. Branch `hor-synthesis`, off `research/benchmark-validity` (cbdd99d). Nothing pushed.

**Objective.** On board 4 the owner picked the real bank page over our best render on 14 of 17 pairs, and was consistent on all 4 repeats. The goal was to close that gap while keeping 0 invented numbers.

**Bottom line.** Three rounds ran 12 experiments, each on its own branch. A verifier confirmed all 12 results, but none moved the gap by a measured amount. Two renderer arms removed visible tells. The other ten either failed their registered bars or gave negative evaluation results. The project still has no automatic reward that tracks the owner. The next round should get a human signal (board 5), not run more generator arms on an unmeasured objective.

This document holds aggregates only. Owner labels stay in the private folder.

## 1. How arms were chosen

Each round, the head of research gave every arm an expected gain and an uncertainty, then scored it with

`UCB = expected_gain + 0.5 * uncertainty / sqrt(1 + pulls_of_arm)`

The top four arms ran in parallel, each with its own files. A separate verifier scored each result from 0 to 1. Rewards are capped at 0.1 for a solid negative result and about 0.15 for a supported result with no measured effect on the owner gap. The ledger is kept outside the repo, at `firm-memory-hor/ledger.json`.

| Round | Experiment | Arm | Expected gain | Uncertainty | UCB | Outcome | Reward |
|---|---|---|---|---|---|---|---|
| 1 | owner-proxy | owner-proxy | 0.60 | 0.60 | 0.90 | not supported | 0.10 |
| 1 | board4-tells | renderer-fit | 0.45 | 0.40 | 0.65 | supported | 0.15 |
| 1 | bank-chart | chart-design | 0.35 | 0.50 | 0.60 | not supported | 0.15 |
| 1 | fill-density | content/writing | 0.30 | 0.50 | 0.55 | not supported | 0.15 |
| 2 | graded-proxy | evaluation | 0.45 | 0.60 | 0.75 | not supported | 0.10 |
| 2 | integrate-tells | renderer-fit | 0.40 | 0.40 | 0.54 | supported | 0.12 |
| 2 | vertical-ff | chart-design | 0.30 | 0.50 | 0.48 | not supported | 0.10 |
| 2 | clean-copy | content/writing | 0.30 | 0.40 | 0.44 | not supported | 0.10 |
| 3 | bankmade-reward | evaluation | 0.45 | 0.50 | 0.63 | not supported | 0.10 |
| 3 | table-grammar | table-design | 0.35 | 0.50 | 0.60 | not supported | 0.10 |
| 3 | stack-board5 | renderer-fit | 0.45 | 0.40 | 0.57 | not supported | 0.10 |
| 3 | dense-compose | content/writing | 0.35 | 0.45 | 0.48 | not supported | 0.10 |

Arms not chosen:
- **Native extraction** (UCB 0.35) every round: there is no bank .pptx with permissive terms.
- **Owner-proxy** (UCB 0.38) in rounds 2 and 3: the r1 panel was degenerate.
- **Chart design** (UCB 0.39) in round 3: r2 showed that picking a one-off chart form needs a signal from the firm.

**Why each round went the way it did.**
- **Round 1** bet on a model panel as a stand-in for the owner, so that later rounds could do self-play. The other three arms went after the tells we could already see: labels, notes, charts and density.
- **Round 2** turned to a graded scorer after the panel failed. The generator arms were judged against objective bars registered in advance.
- **Round 3** tried a stronger graded score (bank_made with 5 judges) and opened a new table-design arm. Model judges had tagged table style on 88 of 120 board-4 views.

**Final arm means** (pulls, mean reward):

| Arm | Pulls | Mean reward |
|---|---|---|
| renderer-fit | 3 | 0.123 |
| chart-design | 2 | 0.125 |
| content/writing | 3 | 0.117 |
| evaluation | 2 | 0.100 |
| owner-proxy | 1 | 0.100 |
| table-design | 1 | 0.100 |
| native-extraction | 0 | none |

The overall mean is 0.114 over 12 pulls. The arm means are too close together to separate, so the bandit has learned little beyond "nothing here is measured against the owner".

## 2. What held under verification

All 12 verdicts are "holds".
- **Registration:** every protocol was committed before the data that decided it.
- **Bars:** no success bar was moved after data existed.
- **Private labels:** none entered the repo.
- **Numbers:** a verifier recomputed the headline numbers from raw outputs for owner-proxy, graded-proxy, bankmade-reward, fill-density and table-grammar.

These caveats affect how the results should be read:

- **Supported results**
  - **r1 board4-tells:** passed only with deviation D1, a post-hoc rule. As registered, it shrank type on MS-DCF and MS-PREC.
  - **r2 integrate-tells:** the claim that MS-FF has a single merged reference label is overstated, because a stray duplicate label remained. The continuation-pair count in K dropped from 47 to 0 without explanation.
- **Durable findings**
  - **Each filing has its own chart grammar** (r1 bank-chart, r2 vertical-ff). With an oracle the forms draw correctly, scoring 5.83 of 6. But one-off designs such as JPM's vertical football field cannot be learned from the rest of the book or from a prior pooled across banks.
  - **Table style differs by page type within a book** (r3 table-grammar). Learning style per book gives +1.15 of 7 attributes by the author's count. A blind rater gives only +0.46.
  - **Copy cleaning works on text** (r2 clean-copy: 708 tells down to 5), and r3 dense-compose kept 271 of 283 pages clean. But removing content changes table shapes and loses frames. Composing again after a removal, as r3 dense-compose did, still loses 10 frames.
  - **The ink-ratio density measure is flawed.** It penalises chart-led pages and the Goldman pages with filled backgrounds. Density stayed around 0.58-0.63 of real.
  - **0 invented numbers in every arm**, on several hundred drawn pages each.
- **Stacking renderer fixes stopped paying off** (r3 stack-board5). Only 4 of 17 pages lost a tell, 2 new defects appeared, and K got slightly worse.

## 3. Can the owner-proxy be trusted?

**No.** No automatic stand-in for the owner passed its registered bar.

- **Picking the real page (r1).** Claude Opus picks the real bank page in 17 of 17 pairs, on 120 of 120 views. It agrees with the owner on 14 of 17 only because the owner was right on those 14. No view was fooled, so it gives no graded signal. On board 3 it answers "fix" on 93 of 96 votes (kappa 0.04).
- **Counting tells (r2), 3 judges.** Rankings are stable (Spearman 0.87), but the score moves by about 1 tell on byte-identical pages. That is as large as the effect being measured.
- **Bank_made confidence (r3), 5 judges.**
  - It separates real pages from ours: 58.5 against 40.2, 95% CI of the gap 6.4 to 29.8.
  - Ranking is stable (Spearman 0.90).
  - It fails stability: on byte-identical pages the median change is 3.2 points, and 3 of 7 pages moved by 11 to 15 points.
  - Judges listing the same tells gave confidences from 22 to 65.
  - Identical pages rose about as much as changed pages (+6.7 against +7.8). So r2's unregistered "8 of 10 improved" was likely noise.

**What the proxies can still do (not registered).** bank_made can describe how far our pages are from real ones across a whole set, averaged over many pages, but not reward a single edit. The exploratory n=3 against 14 split hints that the pages the owner missed already scored higher before any fix (36 against 25). That rests on 3 items.

**Masking is itself a tell.** Grey boxes copied to both sides, leftover marks after erasing, and asymmetric logo masks all leaked which page was ours. Board 5 drops the 5 pairs that cannot be masked cleanly.

**Centring decision.** Keep it off. All 8 centred frames got an empty-band flag from at least 2 of 3 judges (r1). This matches the owner's call.

## 4. Recommended next round (r4)

UCB estimates for r4, using the same formula and final pull counts:

| Arm | Plan | Expected gain | Uncertainty | Pulls | UCB |
|---|---|---|---|---|---|
| evaluation | **Show board 5 to the owner** (kit built in r3 stack-board5: 12 base items, 4 repeats, 3 attention items). Pre-register an arm-level bank_made comparison against it, averaged over all pages | 0.50 | 0.50 | 2 | 0.644 |
| table-design | Grammar per book and page type (DCF / comps / precedents), with a fallback to the same page type across books when a book has fewer than 2 pages of that type | 0.30 | 0.45 | 1 | 0.459 |
| chart-design | Choose the chart form from one example page the firm supplies, not a mined prior. This is the product path r2's oracle pointed to | 0.30 | 0.50 | 2 | 0.444 |
| renderer-fit | Combine only the fixes that passed (r1 dedupe/hang, r2 superscript/pad_scale) into one opt-in profile. No new fixes | 0.30 | 0.30 | 3 | 0.375 |
| native-extraction | Still blocked on licensing | 0.15 | 0.40 | 0 | 0.350 |
| content/writing | Add a fill rung with no side column, and a better density measure | 0.20 | 0.40 | 3 | 0.300 |
| owner-proxy | Pairwise panel; degenerate | 0.15 | 0.40 | 1 | 0.291 |

**Recommendation.** Run evaluation first, and run it with the owner. Three rounds of generator work have no measured effect on the 14 of 17 gap, because every automatic reward failed. Board 5 is ready.

The owner's answers on board 5 should drive two things:
1. **The decision.** If the identification rate drops below 14 of 17 with a Wilson interval that excludes it, the combined fixes count as a real gain.
2. **Calibration.** Test arm-level bank_made against the answers before any more self-play.

While the owner rates, run table-design per page type and the firm-example chart pick in parallel. Both have clear, objective bars, and both go after the tells the judges named most often (table style, chart design).

Stop pulling owner-proxy and content/writing until a reward is validated.

## Sources

Branches with their write-ups and protocols under `docs/research/` and `docs/research/protocols/`:
- hor-r1-owner-proxy (ff54623)
- hor-r1-board4-tells (2ea53fc)
- hor-r1-bank-chart (f920104)
- hor-r1-fill-density (4fcd49e)
- hor-r2-graded-proxy (4b5c321)
- hor-r2-integrate-tells (7e8fe90)
- hor-r2-vertical-ff (2de9cd3)
- hor-r2-clean-copy (e9bc28f)
- hor-r3-bankmade-reward (6061ecc)
- hor-r3-table-grammar (686b0c4)
- hor-r3-stack-board5 (0c2be4e)
- hor-r3-dense-compose (4b00c6c)

None of these branches has been merged into `research/benchmark-validity`. Private outputs are in `firm-memory-hor/<round>-<name>/`.
