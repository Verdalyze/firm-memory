# Transaction exposure before a new study

The [shared ledger](exposure-ledger.csv) starts with the 15 H26-strip candidates, Nordstrom and the Soho House rendering study. It is deliberately incomplete. Absence from this list means unknown. An untouched generation prompt does not make a transaction new to the research team.

As of 23 December 2026, four of the 15 screened families occurred in the v3 pack. Six of the other 11 were also R02 packet subjects. All 15 have already supplied diagnostic evidence. Nordstrom's reference amounts and pages were previously inspected. Under a definition that excludes prior diagnostic use, **zero of these 16 H26 candidates are fresh**. Under the [original pack-only definition](protocols/H26.md), that same diagnostic work does not disqualify a candidate. Preserve the historical definition and label any reruns accordingly.

## Before a new comparison

- Identify the subject and transaction. Check aliases, joint filers, related bids, revised filings, identical images and adviser template reuse. This seed uses a representative filing per family. A different accession alone does not clear a candidate.
- Record the reference accession and known exposure before assigning roles. Use 1 for observed, 0 for a checked absence within the named source, and unknown for unverified fields. Keep private matters and reviewer identities out of this public ledger.
- The v3 column reproduces the shortlist exposure field. The packet column checks subject CIK membership in R02, without measuring who read an individual packet. The diagnostic column includes eligibility review of page images or terms. The evidence path is relative to this directory.
- Commit the ledger snapshot and hash it with the protocol and role-specific input lists. Freeze new cases before inspecting outcomes. A previously inspected family can support a development comparison, with claims limited to that context.
- For the proposed rules study, compare no rules, approved rules, scoped rules with counterexamples and length-matched shuffled rules from a different **synthetic** firm. Never pass another client's rules to the target firm. Keep the evidence, reviewer context, time and model fixed. Split by transaction family, weight deals equally and count failures explicitly.

Reproduce the six overlaps from local public evidence with the Python snippet below. No recorded owner ratings are required.

```python
from pathlib import Path
import json
root = Path("corpus/research")
candidates = json.loads((root / "exchange/strip/shortlist.json").read_text())
subjects = json.loads((root / "r02/packets.json").read_text())
print([r["company"] for r in candidates if not r["pack_exposure"] and r["cik"] in subjects])
```
