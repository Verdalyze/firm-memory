# HOR-r1 owner-proxy: a blind model panel as the owner's stand-in

Protocol: [HOR-r1-owner-proxy.md](protocols/HOR-r1-owner-proxy.md), committed before the first panel call. Driver: `scripts/hor_proxy.py`, with a test in `tests/test_hor_proxy.py`.

The raw panel replies, per-item scoring and contact sheets stay outside the repo in `firm-memory-hor/r1-owner-proxy/`, because the real pages carry bank marks. Only aggregates appear here.

## Short version
- **Board 4.** The panel is a perfect real-page detector, not an owner model.
  - On 17 of 17 base pairs, and on all 120 masked views (both side orientations), it called the bank's page the real one.
  - Its agreement with the owner, 14/17, is exactly the owner's own hit rate: it agrees whenever he was right.
  - The fool-rate is 0 on every item, so it carries no graded signal.
  - The registered "degenerate pass" rule applies, so the proxy is **not adopted** as the round 2–3 reward. **This is a negative.**
- **Board 3.** The yes / fix / no panel says "fix" on almost everything (93 of 96 votes; "no" 3; "yes" 0), including the 4 real bank pages. That is below the majority class.
- **Centring stays off.** 6 of the 8 centred pages got "fix" and 2 got "no". All 8 were flagged for empty or unbalanced space by at least 2 of 3 judges.
- **Harness.** `hor_proxy.py reward` exists and works, but with this prompt and model it would return 0 for our current pages. Later rounds need a harder discriminator task or a different signal (see the last section).

## Board 4: real page or ours (20 unique pairs × 2 orientations × 3 judges = 120 views)

| measure | result |
|---|---|
| Agreement with the owner, 17 base items | **14/17** (Wilson 95% 0.59–0.94) |
| Agreement, all 24 questions | 21/24 |
| Agreement, 4 repeats | 4/4 (trivial: a repeat reuses its pair's six views) |
| Agreement, 3 attention items | 3/3 |
| Proxy accuracy against the truth (base) | **17/17** |
| Owner accuracy against the truth (base) | 14/17 |
| Mean fool-rate, owner-hit items (n=14) | 0.00 |
| Mean fool-rate, owner-miss items (n=3) | 0.00 |
| Point-biserial correlation, fool-rate vs owner-wrong | undefined (fool-rate is constant) |
| Base items with any fooled view | 0 of 17 |
| Side bias | 60 of 120 views said L |

- **Every view was unanimous and side-consistent.** All 6 views of every pair named the same page.
- **Exploratory, not registered:** the judges' stated confidence was slightly lower on the 3 owner-miss items (mean 0.81) than on the 14 hits (0.86). Over all views it ranged only from 0.70 to 0.93. With n = 3 this is a hint, not a signal.

**Reason tags (all 120 views, all reasons; a view gives several):**
- labels 112
- notes and source 104
- spacing and empty space 89
- type and fonts 88
- table style 88
- other 85
- colours 42
- density 35
- chart design 33
- alignment 26
- rules and lines 15

**First reason only:** other 43, labels 37, notes and source 10, type and fonts 10, spacing 6, colours 6, density 4, chart design 4.

What the tags stand for, read from the replies:
- **"labels" is mostly our defects:**
  - duplicated labels such as "Offer: $x: x" and "Median: 40%: 40%";
  - footnote markers set as plain "(1)" text instead of superscripts.
- **"other" is mostly the real page's provenance:**
  - red "For Reference Only / As Presented" stamps;
  - hand-drawn red circles;
  - client and peer company logos;
  - corner graphics.

  Our generator cannot and should not copy these. Board 4's masks cover bank marks only, so these cues stay visible to any judge.

## Board 3: would an MD send this page? (32 unique pages × 3 judges)

| measure | first showing (n=32) | all 38 |
|---|---|---|
| Exact agreement with the owner | **9/32** | 11/38 |
| Majority-class baseline (owner's "yes") | 17/32 | 19/38 |
| Cohen's kappa (unweighted / linear) | 0.04 / 0.06 | 0.04 / 0.05 |
| Proxy verdicts | fix 31, no 1 | fix 37, no 1 |
| Owner answers | yes 17, fix 8, no 7 | yes 19, fix 10, no 9 |

**Not as-is, by group (first showing): proxy vs owner.**
- real: 4/4 vs 1/4
- clean: 8/8 vs 4/8
- mild: 10/10 vs 5/10
- strong: 10/10 vs 5/10

**Leave-one-board-out.** Nothing was calibrated. Boards 1 and 2 have no yes/fix/no labels, and board 4 returned no ratings, so the raw majority verdict was used.

**Top reason tag:** "content or numbers look wrong" (120 mentions). Judges object to "the Advisor" placeholders, "n.a." cells and lowercase substitutions, which come from our anonymisation, not from layout.

**Secondary bar: not met.**

## Centring re-judgement (wave 5 AG's 8 rescued frames)
All 8 frames were re-composed under `best+centre`, and all 8 drew. Each one is centred (framed).

| | verdicts | empty-band reason from ≥2 of 3 judges |
|---|---|---|
| 8 centred pages | fix 6, no 2 | 8 of 8 |
| 2 non-centred alternatives (only SOHO3.1 frames 2 and 8 have one, from `best-calib`) | fix 2 | 2 of 2 |

- **Real comparison pages.** Only CV-DCF has a real page of the same filing and kind locally. Its content differs from our generated spec, so it was put on the contact sheet and not judged.
- **The two "no" pages** (a default-house SOHO2.1 page and MQ-DCF on citi) were rejected for content: "n.a." enterprise value, and lowercase "the Advisor" placeholders. Space was not the reason.
- **Registered rule.** "Turn on" needs ≥5 yes-or-fix AND fewer than 3 pages with an empty-space majority. That gives 6 and 8, so the recommendation is **keep off**.
- **Limit.** The panel says "fix" to nearly every page, so the count of 6 carries little weight. The 8/8 band flags agree with board 3 and with AG's own eye check.

## Checks
- **Contact sheets.** I read board 4 (two sheets), board 3 and centring by eye. The pick and fool labels match the score files.
- **Reasons spot-checked against the images:** 6 judges, 9 reasons, **9 of 9 visibly true**:
  - a duplicated median label;
  - a footnote split mid-sentence;
  - multi-colour bars;
  - a duplicated offer label;
  - a red "For Reference Only" stamp;
  - a garish attention palette;
  - "n.a." enterprise value;
  - lowercase "the Advisor".
  - One more true tell is a **masking artefact**: on one pair a grey box copied from the real page's mark position covers part of our own table. Board 4's same-boxes-on-both-sides rule can itself reveal our page.
- **Second pass.** A second script, written separately, recomputes everything from the raw logs, key and answers, matching staged images by hash. It reproduced:
  - board 4: 14/17 agreement, 17/17 accuracy, fool-rate 0 / 0, 120 views;
  - board 3: 9/32 exact, kappa 0.0429, majority 17;
  - 246 calls.
- **Cost.** 246 calls to `claude-opus-5-5`, with no retries and no invalid replies. The CLI reported $10.49 and 172k output tokens in total.

## What this means for self-play
- **Pairwise real-vs-ours is saturated today.** A fool-rate of 0 gives no gradient, so "reward = fool-rate" would be flat until our pages get much closer.
- **The panel finds the real page through cues we should not imitate** (stamps, circles, client logos), plus fixable defects of ours:
  - duplicated labels;
  - plain-text footnote markers;
  - placeholder text;
  - notes layout.
- **The fixable defects are the next renderer and content work, in that order.**
- **Next options for a graded reward** (none tested here):
  1. Mask the real pages' provenance cues too, or compare against real pages with them removed.
  2. Use the judge's stated P(real) rather than its binary pick.
  3. Count the defect-tag rate per page as a dense penalty (for example, "labels" and "content looks wrong" mentions).
- **A single-page MD-verdict judge is not usable as is.** It answers "fix" with almost no spread.

## Not checked
- Persona variants and other models (Fable, GPT) were not run.
- Only one prompt wording was tried.
- The harness `reward` command has not run end to end on a pairs folder. Only its aggregation and side mapping are unit-tested.
- Board-3 calibration could not be tested: no other board has yes/fix/no labels.
- The disclosure in the protocol stands: the owner's raw board-4 picks were visible in the request before the run, but the key was not opened until scoring.
