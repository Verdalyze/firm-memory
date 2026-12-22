"""Every number a sweep pick (or continuation page) shows is a number its source page shows: spec-level token check."""
import json, re, sys
from collections import Counter
sys.path[:0] = ["src", "scripts"]
import wave3_k as k3
NUM = re.compile(r"\(?-?[$€£]?\d[\d,.]*%?x?\)?")
def toks(o):
    out = []
    if isinstance(o, str):
        out += [t.strip("()$") for t in NUM.findall(o)]
    elif isinstance(o, dict):
        for k, v in o.items():
            if k not in ("row", "col", "span", "from", "to", "per_row", "rows_n", "w", "h", "size", "pt", "format"):
                out += toks(v)
    elif isinstance(o, list):
        for v in o:
            out += toks(v)
    return out
src = {sid: set(toks(sl)) for sid, fam, frames, sl in k3.contents()}
rows = [json.loads(l) for l in open(sys.argv[1])]
bad, n = Counter(), 0
for r in rows:
    pages = [p["slide"] for p in r["picks"]]
    for c in r.get("continuation") or []:
        pages += [c["a"][0]["slide"], c["b"][0]["slide"]]
    for sl in pages:
        n += 1
        extra = set(toks(sl)) - src[r["content"]] - {"1", "2", "3"}  # (cont'd) and footnote markers aside
        for t in extra:
            bad[(r["content"], t)] += 1
print(n, "pages checked;", len(bad), "foreign tokens")
for k, v in bad.most_common(20):
    print(k, v)
