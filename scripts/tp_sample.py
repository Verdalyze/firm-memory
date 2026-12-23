"""TP title-position sample (docs/research/protocols/TP-title-position.md): seeded, adviser-stratified corpus pages.

usage: uv run python scripts/tp_sample.py <corpus/edgar> <out dir>
Writes <out>/sample.json and copies the images to <out>/img/.
"""
import json
import random
import shutil
import sys
from collections import defaultdict
from pathlib import Path

from firm_memory.reference_firms import identify

SEED, PER = 20261223, 9
DROP = {"cover", "section divider", "appendix divider", "disclaimer", "agenda", "unknown"}


def excluded(t: str) -> bool:
    t = (t or "unknown").lower()
    return t in DROP or "contents" in t or "divider" in t


def main(ed: Path, out: Path):
    strata = defaultdict(list)
    for row in map(json.loads, (ed / "manifest.jsonl").read_text().splitlines()):
        for i, img in enumerate(row["images"], 1):
            js = ed / row["accession"] / Path(row["exhibit"]).stem / (Path(img).stem + ".json")
            if not js.exists():
                continue
            d = json.loads(js.read_text())
            firms = identify(d.get("bank"))
            if not firms or excluded(d.get("slide_type")):
                continue
            key = next(iter(firms)) if len(firms) == 1 else "joint"
            strata[key].append({"accession": row["accession"], "exhibit": Path(row["exhibit"]).stem, "image": img,
                                "position": i, "adviser": " + ".join(sorted(firms)), "slide_type": d["slide_type"],
                                "date": row["date"], "path": str(js.with_name(img))})
    rng = random.Random(SEED)
    pages, frame = [], {}
    for key in sorted(strata):
        cand = sorted(strata[key], key=lambda r: r["path"])
        take = rng.sample(cand, min(PER, len(cand)))
        frame[key] = {"eligible": len(cand), "drawn": len(take)}
        pages += take
    (out / "img").mkdir(parents=True, exist_ok=True)
    for p in pages:
        p["id"] = f"{p['accession']}-{p['exhibit']}-{Path(p['image']).stem}"
        shutil.copy(p["path"], out / "img" / (p["id"] + Path(p["image"]).suffix))
    (out / "sample.json").write_text(json.dumps({"seed": SEED, "per_stratum": PER, "frame": frame, "pages": pages},
                                                indent=1))
    print(json.dumps(frame, indent=1), len(pages))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
