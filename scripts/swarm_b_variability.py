"""Within-deck layout variability from page-by-page codes (docs/research/swarm-b/*.jsonl), and the same statistics
for compose.py variants (a summary.json from scripts/swarm_b_compose.py).

    python scripts/swarm_b_variability.py [SUMMARY_JSON]
"""
import json
import math
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path
from statistics import median

DIR = Path(__file__).resolve().parent.parent / "docs/research/swarm-b"


def entropy(counts):
    n = sum(counts.values())
    return -sum(c / n * math.log2(c / n) for c in counts.values()) if n else 0.0


def deck(path):
    rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    content = [r for r in rows if r["kind"] == "content"]
    comp = Counter(r["composition"] for r in content)
    arr = Counter(r["arrangement"] for r in content)
    sig = [(r["arrangement"], round((r["split"] or 0) * 20) / 20) for r in content]
    dups = sum(1 for a, b in combinations(sig, 2) if a == b)
    fixed = {}
    for key in ("title_colour", "logo_pos", "title_pos", "font"):
        vals = Counter(str(r["fixed"].get(key)).lower() for r in content)
        fixed[key] = round(vals.most_common(1)[0][1] / len(content), 2)
    return {"pages": len(rows), "content": len(content), "compositions": dict(comp.most_common()),
            "composition_entropy_bits": round(entropy(comp), 2), "distinct_arrangements": len(arr),
            "panels": dict(sorted(Counter(r["panels"] for r in content).items())),
            "splits": sorted(r["split"] for r in content if r["split"] is not None),
            "median_empty": median(r["empty_frac"] for r in content),
            "median_numbers": median(r["numbers"] for r in content),
            "signature_duplicate_pairs": dups, "pairs": len(sig) * (len(sig) - 1) // 2,
            "fixed_share_modal": fixed}


def iou(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    ix = max(0, min(ax + aw, bx + bw) - max(ax, bx))
    iy = max(0, min(ay + ah, by + bh) - max(ay, by))
    inter = ix * iy
    return inter / (aw * ah + bw * bh - inter) if inter else 0.0


def variants(summary):
    out = {}
    for key, v in summary.items():
        leads = [p["lead"] for p in v["picked"]]
        fams = [p["family"] for p in v["picked"]]
        out[key] = {"variants": len(leads), "families": len(set(fams)),
                    "lead_iou_ge_0.8_pairs": sum(1 for a, b in combinations(leads, 2) if iou(a, b) >= 0.8),
                    "pairs": len(leads) * (len(leads) - 1) // 2, "strict_pass": sum(p["strict"] == "pass" for p in v["picked"])}
    return out


if __name__ == "__main__":
    res = {p.stem: deck(p) for p in sorted(DIR.glob("*.jsonl"))}
    if len(sys.argv) > 1:
        res["compose_variants"] = variants(json.loads(Path(sys.argv[1]).read_text()))
    print(json.dumps(res, indent=1))
