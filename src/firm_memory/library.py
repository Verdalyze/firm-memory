"""Visual library: one entry per common board-book slide type, built from public board books (no images, no bank names)."""
import json
import re
import statistics
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from .harvest import atomic_write
from .pack import BANKS, _banks, _load, _rx, _split_banks, excluded_ciks, scrub, train_slides

MIN_SLIDES, MIN_BANKS = 5, 2


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def recipe_for(pack_text: str, name: str) -> str | None:
    n = name.lower().strip()
    parts = re.split(r"(?m)^(?=#{2,3} )", pack_text)
    for sec in parts:
        m = re.match(r"### \d+(?:\.\d+)*\.?\s+(.+)", sec)
        if m and n and (n in (h := m.group(1).lower().strip()) or h in n):
            return sec.strip()
    return None


def build_library(root: Path, pack_md: Path | None, out: Path) -> dict:
    root = Path(root)
    slides = list(_load(train_slides(root, excluded_ciks(root))))
    pack_text = Path(pack_md).read_text() if pack_md else ""
    names = [*BANKS, *{b for _, _, d in slides for b in _split_banks(d.get("bank"))}]
    by = defaultdict(list)
    for _, _, d in slides:
        by[d["slide_type"]].append(d)
    entries = []
    for typ in sorted(by):
        ds = by[typ]
        banks = set().union(*map(_banks, ds))
        if len(ds) < MIN_SLIDES or len(banks) < MIN_BANKS:
            continue
        layouts = []
        for lay, _ in Counter(d["layout"] for d in ds).most_common():
            clean = scrub(lay, names)[0].strip()
            if clean and clean not in layouts:
                layouts.append(clean)
        recipe = recipe_for(pack_text, typ)
        entries.append({
            "id": slug(typ), "name": typ, "slides": len(ds), "banks": len(banks),
            "chart_types": [c for c, _ in Counter(c for d in ds for c in d["chart_types"]).most_common(5)],
            "footnote_share": sum(d["footnotes"] for d in ds) / len(ds),
            "action_title_share": sum(d["title_is_action_title"] for d in ds) / len(ds),
            "median_words": statistics.median(len(d["text"].split()) for d in ds),
            "layouts": layouts[:3], "recipe": scrub(recipe, names)[0] if recipe else None,
            "source": "public board books"})
    lib = {"built": date.today().isoformat(), "pack": Path(pack_md).name if pack_md else None, "entries": entries}
    blob = json.dumps(lib, indent=1)
    if _rx(names).search(re.sub(r"\s+", " ", blob)):
        raise ValueError("bank name survived scrubbing")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    atomic_write(Path(out), blob.encode())
    return lib
