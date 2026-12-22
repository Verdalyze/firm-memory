# What could go stale even with the correct template?

22 December 2026. Follow-up on the [six SEC books and source links](raster-roles.md). In the earlier comparison, the OCR heading and body independently chose the same correct prior role on 45 of 54 later pages. We tested only those 45 accepted examples here. No actual values were rolled into a deck. This is a proxy for review burden, with no estimate of production error rates.

| Pair | Accepted | Changed set of financial tokens | At least one old token gone | Changed token counts |
|---|---:|---:|---:|---:|
| Priority | 26 | 8 | 5 | 9 |
| Utz | 12 | 11 | 11 | 11 |
| IHS | 7 | 6 | 6 | 6 |
| Total | 45 | 25 | 22 | 26 |

Normalize decimal formatting and preserve the unit for each dollar, percentage and multiple. The simple set comparison flagged 25 pages. Comparing multiplicities raised this to 26. Neither method establishes that an amount is assigned to the right series. These are related page pairs from only three transactions. A financial token includes an axis tick as well as a valuation. Formatting, hidden text, exclusions, dates, currency, signs and unadorned numbers need separate review.

## Two source checks

**Priority guidance, January image 7 and February image 8.** The title and chart structure survive. The same set of figures appears. The first text layer contains two $224 labels, the second only one. On visual review, both pages retain the $224 consensus point for Q2. January also prints $224 at the final teal company forecast mark. February drops that amount and retains the $225 consensus diamond. A reference-only agent could wrongly restore a removed annotation even when every distinct number appears somewhere on the new page. This does not establish that the forecast itself changed.

**Priority DCF before tax loss benefits, January image 19 and February image 20.** The same presentation structure contains updated values. Terminal present value rises from $1,143m to $1,155m. Discounted forecast flows rise from $652m to $656m. Together they explain the $16m change in enterprise value from $1,795m to $1,811m. The reported implied share price changes from $9.36 to $9.55. Use the reported share prices because the displayed share count is rounded.

## Product implication

Separate reusable geometry from every bound label. For each annotation require current evidence for the metric, series, period, scenario, basis and unit. Preserve the old source location for audit. If the current evidence omits a marker, keep the annotation unresolved until reviewed. A historical example should never populate the value automatically. A future regression set should hold the numeric set and counts fixed while swapping assignments between series.

## Replay

After the [raster role replay](raster-roles.md) including IHS, run from the checkout with PYTHONPATH=src:. and the repository interpreter. The simple date probe recognizes slash-formatted dates only and is excluded from conclusions.

```python
from scripts import raster_roles as r
from scripts.reference_book import changes
from decimal import Decimal
from collections import Counter
import json, re


def nums(text):
    vals = re.findall(
        r"\$[^\S\r\n]*\d+(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?[^\S\r\n]*(?:%|x\b)",
        text.replace("×", "x"),
    )
    return Counter(
        (v[0] if v.startswith("$") else v[-1], Decimal(re.sub(r"[^\d.]", "", v))) for v in vals
    )


def run():
    pages = r.load()
    for g, key in r.KEY.items():
        records = [
            row
            for row in json.loads((r.ROOT / "results.json").read_text())
            if row[:2] == [g, "both"] and row[4] is not None
        ]
        groups = Counter()
        for _, _, n, t, k, m in records:
            assert t == k
            a, b = pages[g, 0, k]["text"], pages[g, 1, n]["text"]
            old, new = nums(a), nums(b)
            groups["scored"] += 1
            groups["set"] += old.keys() != new.keys()
            groups["multiset"] += old != new
            groups["no tokens"] += not old and not new
            groups["lost"] += bool(old.keys() - new.keys())
            groups["dates"] += set(re.findall(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b", a)) != set(
                re.findall(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b", b)
            )
            if old.keys() == new.keys() and old != new:
                print("count change", g, n)
        print(g, groups)


run()
r.ROOT = r.ROOT / "ihs"
r.BOOKS = {"i": ("0001104659-26-063825/tm2611054d2_ex99-c", ("4", "5"))}
r.KEY = {"i": {j: j for j in (4, 5, 7, 8, 9, 10, 11, 13, 14, 15)}}
run()

```
