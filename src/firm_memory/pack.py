"""Learn a cross-bank house standard (Markdown) from read board-book slides, excluding benchmark deals."""
import json
import random
import re
import shutil
import statistics
import tempfile
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Callable

from . import llm, tasks
from .harvest import atomic_write

BANKS = (
    "Goldman Sachs", "Goldman", "Morgan Stanley", "J.P. Morgan", "JPMorgan", "JPM", "Centerview", "Moelis", "Lazard",
    "Evercore", "PJT", "Perella Weinberg", "Rothschild", "Citigroup", "Citi", "Bank of America", "BofA", "Barclays",
    "UBS", "Jefferies", "Guggenheim", "Houlihan Lokey", "Qatalyst", "Allen & Company", "RBC", "Wells Fargo",
    "Deutsche Bank", "Credit Suisse", "Leerink", "CIBC", "Raymond James", "Piper Sandler", "William Blair", "Truist",
    "Lincoln", "Duff & Phelps", "Kroll", "BMO", "TD Cowen", "Stifel", "KBW", "Nomura", "Mizuho", "HSBC", "Natixis",
    "BNP Paribas", "Santander",
)
BOILERPLATE = {"cover", "disclaimer", "section divider", "agenda"}

PACK_PROMPT = """You are writing a house standard for investment-bank board presentations, learned across many banks.
Statistics over {n_slides} slides from {n_banks} banks (JSON):
{stats}

Text samples of common slide types (JSON):
{samples}

{n_images} slide images are in the current directory, named s01, s02, ... Look at them with the Read tool.

Write a Markdown style guide with these sections: storyline (section order of a board book); slide titles; layout and density;
one recipe per common analysis (football field, trading comps, precedent transactions, DCF, premia paid, situation overview,
process timeline); numbers and units; footnotes and sources; colour roles; what to avoid.
Rules:
- Every rule cites its evidence from the statistics, e.g. "41 of 52 football fields, 5 banks".
- Keep only conventions seen at 2 or more banks.
- Never name a bank, describe a logo, or name a brand colour. Describe colours by role (primary dark, accent, greys).
Reply with the Markdown pack only."""


def excluded_ciks(root: Path) -> set[str]:
    rows = {r["accession"]: r["cik"] for r in map(json.loads, (Path(root) / "edgar/manifest.jsonl").read_text().splitlines())}
    return {rows[t["accession"]] for t in tasks.load_tasks(root) if t["accession"] in rows}


def train_slides(root: Path, exclude: set[str]) -> list[tuple[Path, dict]]:
    ed = Path(root) / "edgar"
    out = []
    for row in map(json.loads, (ed / "manifest.jsonl").read_text().splitlines()):
        if row["cik"] in exclude:
            continue
        for img in row["images"]:
            p = ed / row["accession"] / Path(row["exhibit"]).stem / (Path(img).stem + ".json")
            if p.exists():
                out.append((p, row))
    return sorted(out, key=lambda s: str(s[0]))


def _load(slides):
    for path, row in slides:
        d = json.loads(path.read_text())
        d["slide_type"] = d["slide_type"].strip().lower()
        yield path, row, d


def stats(slides: list[tuple[Path, dict]]) -> dict:
    by, pos, banks = defaultdict(list), defaultdict(list), set()
    for path, row, d in _load(slides):
        by[d["slide_type"]].append(d)
        names = [Path(i).stem for i in row["images"]]
        pos[d["slide_type"]].append(names.index(path.stem) / len(names))
        if d["bank"]:
            banks.add(d["bank"])
    by_type = {}
    for typ, ds in by.items():
        charts = Counter(c for d in ds for c in d["chart_types"])
        by_type[typ] = {
            "count": len(ds), "banks": len({d["bank"] for d in ds if d["bank"]}),
            "action_title_share": sum(d["title_is_action_title"] for d in ds) / len(ds),
            "footnote_share": sum(d["footnotes"] for d in ds) / len(ds),
            "chart_types": dict(charts), "median_words": statistics.median(len(d["text"].split()) for d in ds)}
    story = sorted((t for t in by if len(by[t]) >= 3), key=lambda t: statistics.median(pos[t]))
    return {"slides": sum(len(v) for v in by.values()), "banks": sorted(banks), "by_type": by_type, "storyline": story}


def _round_robin(items: list, key: Callable, rng: random.Random) -> list:
    groups = defaultdict(list)
    for it in items:
        groups[key(it)].append(it)
    for g in groups.values():
        rng.shuffle(g)
    order = sorted(groups, key=str)
    return [g.pop() for _ in range(max(map(len, groups.values()), default=0)) for k in order if (g := groups[k])]


def _image(slide_json: Path) -> Path | None:
    return next((slide_json.with_suffix(e) for e in (".jpg", ".png", ".gif") if slide_json.with_suffix(e).exists()), None)


def sample(slides, per_type: int = 6, images: int = 12, seed: int = 0) -> tuple[list[dict], list[Path]]:
    rng = random.Random(seed)
    loaded = list(_load(slides))
    counts = Counter(d["slide_type"] for _, _, d in loaded if d["slide_type"] not in BOILERPLATE)
    top = {t for t, _ in counts.most_common(12)}
    texts, pool = [], []
    for typ in sorted(top):
        mine = [x for x in loaded if x[2]["slide_type"] == typ]
        for _, _, d in _round_robin(mine, lambda x: x[2]["bank"], rng)[:per_type]:
            texts.append({"title": d["title"], "slide_type": typ, "layout": d["layout"], "text": d["text"][:1200]})
        pool += mine
    pool = [(_image(p), r, d) for p, r, d in pool if _image(p)]
    return texts, [i for i, _, _ in _round_robin(pool, lambda x: x[2]["bank"], rng)[:images]]


def scrub(text: str, banks: list[str]) -> tuple[str, list[str]]:
    rx = re.compile("|".join(rf"(?<!\w){re.escape(b)}(?!\w)" for b in banks), re.I)
    keep, removed = [], []
    for line in text.splitlines():
        (removed if rx.search(line) else keep).append(line)
    return "\n".join(keep), removed


def build_pack(root: Path, name: str, model: str = "opus", ask: Callable | None = None) -> Path:
    root = Path(root)
    ask = ask or (lambda prompt, cwd: llm.ask(prompt, cwd, model, timeout=900))
    ex = excluded_ciks(root)
    slides = train_slides(root, ex)
    st = stats(slides)
    texts, images = sample(slides)
    with tempfile.TemporaryDirectory() as tmp:
        for i, img in enumerate(images, 1):
            shutil.copy(img, Path(tmp) / f"s{i:02d}{img.suffix}")
        prompt = PACK_PROMPT.format(n_slides=st["slides"], n_banks=len(st["banks"]), n_images=len(images),
                                    stats=json.dumps(st, indent=1), samples=json.dumps(texts, indent=1))
        reply = ask(prompt, cwd=Path(tmp))
    reply = re.sub(r"\A\s*```\w*\n|\n```\s*\Z", "", reply.strip())
    clean, removed = scrub(reply, [*BANKS, *st["banks"]])
    if len(clean.splitlines()) < 40:
        raise ValueError(f"pack too short ({len(clean.splitlines())} lines)")
    out = root / "packs"
    out.mkdir(parents=True, exist_ok=True)
    meta = {"name": name, "model": model, "date": date.today().isoformat(),
            "train_accessions": sorted({r["accession"] for _, r in slides}), "excluded_ciks": sorted(ex),
            "banks_count": len(st["banks"]), "removed_lines": removed, "stats": st}
    atomic_write(out / f"{name}.json", json.dumps(meta, indent=1).encode())
    atomic_write(out / f"{name}.md", (clean + "\n").encode())
    return out / f"{name}.md"
