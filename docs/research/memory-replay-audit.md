# Can a past template or repeated edit reverse a house rule?

Exploratory diagnostic, 22 December 2026, base 2100ba0. Synthetic graded rows entered directly at the aggregation boundary. No Office extraction, private reviews, generation, new banker scores or changes to product behavior.

## Scope and prior evidence

[Rule recovery](2026-12-20-rule-recovery.md) planted stable habits amid noise. Its size edits were noise. It did not establish that a policy change survives a large backlog. [Taste evidence](taste-evidence.md) separately tests reviewer feedback and transitive duplication. Its invariance does not extend to draft rules. The [memory review](memory-retrieval.md) proposed retaining source and version together. This probe checks the consequence of discarding version at aggregation.

On 22 December 2026 I searched the public web for “LongMemEval knowledge updates temporal reasoning ICLR 2025 paper openreview”. I selected the peer-reviewed [ICLR LongMemEval paper](https://proceedings.iclr.cc/paper_files/paper/2025/hash/d813d324dbf0598bbdc9c8e79740ed01-Abstract-Conference.html) for its distinction between updating and abstaining, excluding summaries and unrelated memory benchmarks. Its conversational evaluation gives no estimate for design review. All numerical findings below come from local probes.

## Where the reversal occurs

Both callers in `cli.py` send graded rows to `standard.rules_from`. The function screens each direction for two distinct deliverables, then compares the summed grades of qualifying directions. Distinct decks determine eligibility but each edited object contributes to direction. The approved standard remains a separate publication decision. Existing serving tests confirm a new approved export becomes visible without restarting and that unapproved drafts remain outside the tool response.

First attempt. Three current matters reduced type and one enlarged it. Increasing that single matter from one to twelve edits left the direction unchanged. Its direction never met the two-deliverable threshold. Adding nine older matters enlarging type changed the draft to larger in both cases. Restricting to the current era restored smaller in both.

Second attempt, selected after that result. Six current matters reduced type and two enlarged it. Each has one book. One of the two enlargements was repeated on twelve slides in the repeat condition. The prior era adds fifteen independent matters enlarging type. Every edit has grade one. We stipulated smaller as the intended current majority. The era filter uses a known synthetic boundary. The cap keeps one edit per matter here because each matter has only one direction.

| History | Unchanged learner | Era only | Cap only | Both |
|---|---|---|---|---|
| Current, one edit each | smaller | smaller | smaller | smaller |
| Current, repeated | larger | larger | smaller | smaller |
| Both eras, one each | larger | smaller | larger | smaller |
| Both eras, repeated | larger | larger | larger | smaller |

All 16 cells returned a rule. Agreement with the stipulated direction was 1/4, 2/4, 2/4 and 4/4. The descriptive interaction is +0.25. In the current repeated case the two enlarging matters contributed 13 points against six. These hand-constructed variants overlap, and the target deliberately weights matters equally. This is a counterexample to invariance, with no population accuracy estimate. Repeated objects can reflect a legitimate coordinated redesign. A blanket cap could discard its scope.

A separate exact-pair probe gave `taste_evidence.compare` nine old independent votes for large and three current votes for small. The full history abstained with `conflicting_groups`. Restricting to current evidence returned small with three wins. The API expects the caller to establish the relevant evidence set. It does not infer approval dates. A bare recent majority cannot certify a new firm policy.

## Architecture implications

1. Keep local observation records with stable family, revision lineage, object role, time observed, effective template interval, source locator, extraction method and permissions. Distinguish a deliberate reviewer correction from an inherited template. Preserve a previous value and a superseding link so an as-of query remains possible.
2. Derive candidate summaries by approved era and task. Report both independent support and total affected objects, with contrary evidence visible even below eligibility. Split a heading from a table body before tallying font changes. Preserve abstention on ambiguous scope. A bulk edit can carry one preference and twelve affected objects.
3. Bind a served standard, exemplars and design advice to one approved snapshot per authoring session. Return its identifier on each tool response. Revalidate permissions on each call and refresh the session when approval changes. The current house response identifies its export, while rule and exemplar responses lack that identifier. Calling each across an approval change can mix vintages.
4. Test on held-out transaction families spanning independently verified template transitions. Include no-change firms, historical queries, ambiguous dates, revisions and true exceptions. Compare false activation, current-direction agreement, old-version recovery, abstention and edits required. Keep the current control until blinded reviewer results justify a change.

## Reproduction

Run the following from the checkout. The first loop uses the second attempt. For the first, change the matter upper bound from 8 to 4, the enlarged repeated matter from 7 to 3, the smaller cutoff from 6 to 3 and the old count from 15 to 9.

```sh
PYTHONPATH=src .venv/bin/python - <<'PY'
from firm_memory.standard import rules_from
from firm_memory.taste_evidence import compare
from itertools import product
def history(old,repeat):
    return [dict(matter=str(i),deliverable='book',slide=j,from_slide=j,grade=1,epoch=i>=0,pattern='font: size '+('down' if i<6 and i>=0 else 'up')) for i in range(-old,8) for j in range(repeat if i==7 else 1)]
for old,k in product((0,15),(1,12)):
    obs=history(old,k)
    for epoch,cap in product((0,1),repeat=2):
        rows=[e for e in obs if (not epoch or e['epoch']) and (not cap or e['slide']==0)]
        print(old,k,epoch,cap,[x['pattern'] for x in rules_from(rows,[])])
scope=dict(firm='f',reviewer='r',task='heading',left='small',right='large')
votes=[dict(**scope,deal=str(i),content=str(i),choice='A' if i>=0 else 'B',source='human') for i in range(-9,3)]
for seq in (votes,votes[-3:]):
    print(compare(seq,**scope,deal='new',content='new'))
PY
PYTHONPATH=src .venv/bin/python -m pytest -q tests/test_taste_evidence.py tests/test_rank.py tests/test_serve.py tests/test_standard.py tests/test_standard_flow.py
```

The targeted regression suite passed all 71 tests. The replay printed the same second-attempt table twice.
