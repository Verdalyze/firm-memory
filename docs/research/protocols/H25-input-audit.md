# H25-GPT | Repeated inputs before cross-review

Offline exploratory audit of the [historical GPT archive](../2026-12-21-h25-chatgpt.md). No ratings or new model calls. Input identities below describe local files and reconstructed review jobs. The archive does not establish the bytes received by a provider.

The four runs have 125 distinct candidate JPEGs. None matches any of the 35 distinct reference JPEGs by SHA-256. All 125 repeat images match the original candidates. On each pass every candidate appears five times and its reference four times, counting both pair orders. Across 1,750 planned review jobs that gives 1,250 candidate and 1,000 reference placements. Six references appear 16 times each, three appear 24 times and 26 appear 32 times. The separate real-content calibration adds one placement per reference.

Only 695 distinct prompt and ordered attachment combinations occur before calibration. Each pair order matters. Swapping A and B preserves the set of images while reversing their meaning. Repeated reference-only jobs share the same images and prompts across runs. Use run, pass, task, judge, job kind, subject and order for checkpoints. A content-only cache would discard intended repeat measurements. Compute per-task averages before weighting deals, so references with the most successful renders do not dominate.

Set R has 35 unique rubrics but only 14 unique proxy fact strings, each confined to one of 12 issuer groups. Nine fact strings occur three times, three twice and two once. Accession, proxy issuer CIK and company groupings agree. The 30 set A tasks share no exact reference JPEG, fact string, rubric, accession, company label or proxy CIK with R. Three known adviser labels overlap after case, punctuation and spacing normalization. Six R pages lack adviser labels. Exact matches cannot rule out crops, reused templates, sibling deals under other issuers or paraphrases.

The requested subject and chosen layout differ. Each native run assigns the football-field layout to 11 football-field tasks and the one valuation summary. Ten of 22 requested football-field attempts were missing, or 10 of 24 by chosen layout. Among the 26 common tasks, 6 of 11 football fields, 6 of 8 DCFs, 8 of 8 precedents, 4 of 5 trading comparisons, 1 of 1 dividend discount models, 1 of 1 valuation summaries and 0 of 1 premiums analyses remain. Report subject mix and layout coverage separately in the [cross-review](H25-cross-GPT.md).

## Offline replay

Run from the repo root in the project environment. Prompt identities use the common GPT prefix implicitly, since its only varying input is the sorted list of attachment names.

```python
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json, re
from scripts.h25_chatgpt import MODEL, PACK, ROOT, RUNS, judge, tasks

def digest(p):
    return sha256(p.read_bytes()).hexdigest()

def selected(name):
    ids = Path(f"corpus/bench/set-{name}.txt").read_text().splitlines()
    rows = [t for t in tasks.load_tasks(Path("corpus")) if t["id"] in ids]
    assert len(rows) == len(set(ids)) == len(ids)
    return rows

a, r = selected("a"), selected("r")
frozen = sha256((MODEL + PACK.read_text() + json.dumps(r)).encode()).hexdigest()
assert frozen == (ROOT / "inputs.sha256").read_text()
def cik(t):
    return t["facts_source"].split("/data/")[1].split("/")[0]

def bank(t):
    return re.sub("[^a-z]", "", (t["bank"] or "").lower())

for key in (cik, lambda t: t["accession"], lambda t: t["company"], lambda t: t["facts"],
            lambda t: tuple(t["rubric"]), lambda t: digest(Path("corpus") / t["slide"])):
    assert not set(map(key, a)) & set(map(key, r))
    print(len(set(map(key, r))))
print(len((set(map(bank, a)) & set(map(bank, r))) - {""}), sum(not bank(t) for t in r))
print(Counter(Counter(t["facts"] for t in r).values()))
for x in r:
    for y in r:
        same = cik(x) == cik(y)
        assert same == (x["accession"] == y["accession"]) == (x["company"] == y["company"])
        assert same or x["facts"] != y["facts"]

refs = {digest(ROOT / t["slide"]) for t in r}
runs = json.loads((ROOT / "results.json").read_text())["runs"]
jobs, hits, images, layout = (Counter() for _ in range(4))
for run, repeat in runs:
    src, dst = RUNS / run, RUNS / repeat
    assert {p.name for p in src.glob("*.jpg")} == {p.name for p in dst.glob("*.jpg")}
    for t in r:
        p = src / (t["id"] + ".jpg")
        if "-native-" in run:
            kind = json.loads(p.with_suffix(".spec.json").read_text())["slides"][0]["layout"]
            layout[t["slide_type"], kind, p.exists()] += 1
        if not p.exists():
            continue
        assert digest(p) == digest(dst / p.name)
        images[digest(p)] += 1
        for folder in (src, dst):
            for j in judge.jobs(t, folder):
                attachments = tuple((n, digest(f)) for n, f in sorted(j["images"].items()))
                jobs[j["prompt"], attachments] += 1
                hits.update(h for n, h in attachments)
assert not refs.intersection(images)
print(len(images), images.total(), len(jobs), jobs.total())
print(Counter(hits[h] for h in refs), Counter(hits[h] for h in images))
print(layout)
print(Counter(t["slide_type"] for t in r if hits[digest(ROOT / t["slide"])] == 32))
```
