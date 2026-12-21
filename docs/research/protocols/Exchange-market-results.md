# A correct date can still be attached to the wrong price

The [frozen retriever](Exchange-market.md) failed its criterion. Joining on dates found three additional correct prices and introduced one additional confirmed error. Keep retrieval as a review aid only. No new behavior is enabled.

## Evidence

Across 19 deals the two readings agreed on 13 explicit date and amount pairs, three absences and one ambiguous case. The other two were explicit versus ambiguous. The reviewers used the proxy and original exhibit where relevant. The extractor sees proxy text only, so missing source information can limit recall. These are two model readings, without human validation.

| Rule | Correct / 13 | Wrong / 13 | Abstained / 13 | Outputs on the other six |
|---|---:|---:|---:|---:|
| Literal unaffected wording | 3 | 1 | 9 | 2 |
| Add disclosure cues | 3 | 1 | 9 | 2 |
| Join on date when no direct quote | 6 | 2 | 5 | 2 |

All six explicit development prices were retrieved by the third rule. Hall of Fame, the seventh development case, produced no result. For Soho House, $4.91 appears once in the full proxy for December 18, 2024. The drafting excerpt omitted it. Never back-solve a reference price from a rounded premium.

Two clear failures show why a quoted dollar value and the right date in one sentence are insufficient.

- Clearwater reports a $19.25 close after the news, compared with a November 10, 2025 close of $16.69. The extractor attached the later amount to the earlier date.
- LakeShore's $2.75 is a high over the preceding 52 weeks. The date marks the window end before a later proposal. The two readings selected $0.78 for the earlier offer based on the filed exhibit.

The two outputs outside the 13 confirmed pairs concern Surgery Partners and KORE. Surgery Partners has a later transaction process following earlier reports. KORE has distinct filing and offer events. Bumble, a disagreement with no selected quote, has a general sale-process report and a later named-bidder report. Preserve the event definition even when two reviewers agree on the underlying number.

## Reproduction

Use code at a1279f1 and run `python -m scripts.exchange_market`. In corpus/research/exchange/market the predictions SHA-256 is d441271709c14cdc7f34da7b9ce5e4c10b6b71e4a0ef8a91d3c0e6ddad733151. The first readings are key-a.json and key-r.json. The second is key-independent.json. Keys were read after the predictions were frozen. Both readings used the same model family. Prior analyses of the archive and repeated development checks prevent a claim of independent generalization.

```python
import json
from collections import Counter
from scripts.exchange_market import OUT

def key(*parts):
    return {r["accession"]: (r["status"], [r["date"], r["amount"]])
            for part in parts for r in json.loads((OUT / f"key-{part}.json").read_text())}

a, b = key("a", "r"), key("independent")
p = json.loads((OUT / "predictions.json").read_text())
assert a.keys() == b.keys() == p.keys() and len(p) == 19
agreed = {i for i in a if a[i] == b[i] and a[i][0] == "explicit"}
for k in range(3):
    choices = {i: p[i][k]["pair"] for i in p}
    print(Counter("abstain" if not choices[i] else "correct" if choices[i] == a[i][1]
                  else "wrong" for i in agreed),
          sum(bool(choices[i]) for i in p.keys() - agreed))
```
