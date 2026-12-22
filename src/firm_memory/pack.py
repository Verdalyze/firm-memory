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
from .reference_firms import FIRMS, identify

BANKS = (
    "Goldman Sachs", "Goldman", "JP Morgan", "Merrill Lynch", "Merrill", "Perella", "Houlihan", "Allen & Co", "Evercore ISI", "BofA Securities", "Morgan Stanley", "J.P. Morgan", "JPMorgan", "JPM", "Centerview", "Moelis", "Lazard",
    "Evercore", "PJT", "Perella Weinberg", "Rothschild", "Citigroup", "Citi", "Bank of America", "BofA", "Barclays",
    "UBS", "Jefferies", "Guggenheim", "Houlihan Lokey", "Qatalyst", "Allen & Company", "RBC", "Wells Fargo",
    "Deutsche Bank", "Credit Suisse", "Leerink", "CIBC", "Raymond James", "Piper Sandler", "William Blair", "Truist",
    "Lincoln", "Duff & Phelps", "Kroll", "BMO", "TD Cowen", "Stifel", "KBW", "Nomura", "Mizuho", "HSBC", "Natixis",
    "BNP Paribas", "Santander",
)
BOILERPLATE = {"cover", "disclaimer", "section divider", "agenda"}
ANALYTICAL = ("football field", "trading comps", "precedent transactions", "dcf", "premia paid", "valuation summary",
              "share price performance", "transaction overview", "situation overview", "process timeline")

PACK_PROMPT = """You are writing a house standard for investment-bank board presentations, learned across many banks.
Statistics over {n_slides} slides from {n_banks} banks (JSON):
{stats}

Text samples of common slide types (JSON):
{samples}

{n_images} slide images are in the current directory, named s01, s02, ... Look at them with the Read tool.

Write a Markdown style guide with these sections: storyline (section order of a board book); slide titles; layout and density;
one recipe per common analysis (football field, trading comps, precedent transactions, DCF, premia paid, situation overview,
process timeline); numbers and units; footnotes and sources; colour roles; what to avoid; AI habits to avoid.
"AI habits to avoid" lists what AI-made slides typically do that these banks do not, and what the banks do instead:
big-number KPI callout strips, a takeaway sentence under the title, card grids with accent bars, rounded boxes,
airy whitespace, uniform type sizes, icons or emoji, gradients, rule-of-three layouts. Forbid each habit the slides do not show.
Write every rule as an instruction to a slide designer.
Rules:
- Every rule cites its evidence from the statistics, e.g. "41 of 52 football fields, 5 banks".
- Keep only conventions seen at 2 or more banks.
- Never name a bank, describe a logo, or name a brand colour. Describe colours by role (primary dark, accent, greys).
Reply with the Markdown pack only."""


def excluded_ciks(root: Path) -> set[str]:
    """Exclude all issuers connected to a benchmark through shared filings."""
    issuers, filings = defaultdict(set), defaultdict(set)
    for row in map(json.loads, (Path(root) / "edgar/manifest.jsonl").read_text().splitlines()):
        issuers[row["accession"]].add(row["cik"])
        filings[row["cik"]].add(row["accession"])
    pending = set()
    for t in tasks.load_tasks(root):
        if t["accession"] not in issuers:
            raise ValueError(f"task {t['id']}: accession {t['accession']} not in manifest; cannot exclude its company")
        pending.add(t["accession"])
    out = set()
    while pending:
        accession = pending.pop()
        for cik in issuers.pop(accession, ()):
            if cik not in out:
                out.add(cik)
                pending.update(filings[cik])
    return out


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


JUNK = {"n/a", "none", "unknown", "null", "ltd", "llc", "inc", "co", "securities", "plc"}


def _split_banks(raw: str | None) -> list[str]:
    parts = (b.strip() for b in re.split(r"[,;]|\band\b", raw or "", flags=re.I))
    return [b for b in parts if len(b) >= 3 and _norm_bank(b) not in JUNK and _norm_bank(b)]


def _norm_bank(name: str) -> str:
    name = name.lower().strip()
    while (n := re.sub(r"[\s,.]*(ltd|llc|inc|securities|& co)\.?$", "", name)) != name:
        name = n
    return name


def _banks(d: dict) -> set[str]:
    return {_norm_bank(b) for b in _split_banks(d.get("bank"))}


def _load(slides):
    for path, row in slides:
        d = json.loads(path.read_text())
        d["slide_type"] = d["slide_type"].strip().lower()
        yield path, row, d


def _design_banks(d: dict) -> set[str]:
    return identify(d.get("bank"))


def design_slides(root: Path, exclude: set[str]) -> list[tuple[Path, dict]]:
    eligible, blocked = [], set()
    for path, row, slide in _load(train_slides(root, exclude)):
        if _design_banks(slide):
            eligible.append((path, row))
        elif slide.get("bank"):
            # Joint advisers can be missing from individual page credits.
            blocked.add(path.parent)
    return [(path, row) for path, row in eligible if path.parent not in blocked]


def stats(slides: list[tuple[Path, dict]], *, curated=False) -> dict:
    credits = _design_banks if curated else _banks
    by, pos, banks, norm = defaultdict(list), defaultdict(list), set(), set()
    for path, row, d in _load(slides):
        by[d["slide_type"]].append(d)
        names = [Path(i).stem for i in row["images"]]
        pos[d["slide_type"]].append(names.index(path.stem) / len(names))
        banks.update(_split_banks(d.get("bank")))
        norm.update(credits(d))
    by_type = {}
    for typ, ds in by.items():
        charts = Counter(c for d in ds for c in d["chart_types"])
        by_type[typ] = {
            "count": len(ds), "banks": len(set().union(*map(credits, ds))),
            "action_title_share": sum(d["title_is_action_title"] for d in ds) / len(ds),
            "footnote_share": sum(d["footnotes"] for d in ds) / len(ds),
            "chart_types": dict(charts), "median_words": statistics.median(len(d["text"].split()) for d in ds)}
    story = sorted((t for t in by if len(by[t]) >= 3), key=lambda t: statistics.median(pos[t]))
    return {"slides": sum(len(v) for v in by.values()), "banks": sorted(banks), "n_banks": len(norm), "by_type": by_type, "storyline": story}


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


def sample(slides, per_type: int = 6, images: int = 12, seed: int = 0, *, curated=False) -> tuple[list[dict], list[Path]]:
    credits = _design_banks if curated else _banks
    rng = random.Random(seed)
    loaded = list(_load(slides))
    counts = Counter(d["slide_type"] for _, _, d in loaded if d["slide_type"] not in BOILERPLATE)
    top = {t for t, _ in counts.most_common(12)}
    texts, pool = [], []
    for typ in sorted(top):
        mine = [x for x in loaded if x[2]["slide_type"] == typ]
        for _, _, d in _round_robin(mine, lambda x: min(credits(x[2]), default=""), rng)[:per_type]:
            texts.append({"title": d["title"], "slide_type": typ, "layout": d["layout"], "text": d["text"][:1200]})
        if any(a in typ for a in ANALYTICAL):
            pool += mine
    pool = [(_image(p), r, d) for p, r, d in pool if _image(p)]
    return texts, [i for i, _, _ in _round_robin(pool, lambda x: min(credits(x[2]), default=""), rng)[:images]]


def _rx(banks: list[str]) -> re.Pattern:
    def pat(b):  # spaces may be absent or repeated; dots optional (J.P. / JP)
        return "".join(r"\s*" if c == " " else r"\.?" if c == "." else re.escape(c) for c in b)
    return re.compile("|".join(rf"(?<!\w){pat(b)}(?!\w)" for b in banks), re.I)


def scrub(text: str, banks: list[str]) -> tuple[str, list[str]]:
    rx = _rx(banks)
    keep, removed = [], []
    for line in text.splitlines():
        (removed if rx.search(line) else keep).append(line)
    return "\n".join(keep), removed


def build_pack(root: Path, name: str, model: str = "opus", ask: Callable | None = None, *,
               curated: bool = True) -> Path:
    root = Path(root)
    ask = ask or (lambda prompt, cwd: llm.ask(prompt, cwd, model, timeout=900))
    ex = excluded_ciks(root)
    slides = (design_slides if curated else train_slides)(root, ex)
    if not slides:
        raise ValueError('No eligible public reference slides')
    st = stats(slides, curated=curated)
    texts, images = sample(slides, curated=curated)
    with tempfile.TemporaryDirectory() as tmp:
        for i, img in enumerate(images, 1):
            shutil.copy(img, Path(tmp) / f"s{i:02d}{img.suffix}")
        prompt = PACK_PROMPT.format(n_slides=st["slides"], n_banks=st["n_banks"], n_images=len(images),
                                    stats=json.dumps(st, indent=1), samples=json.dumps(texts, indent=1))
        reply = ask(prompt, cwd=Path(tmp))
    reply = re.sub(r"\A\s*```\w*\n|\n```\s*\Z", "", reply.strip())
    names = [*BANKS, *FIRMS, *st["banks"]]
    clean, removed = scrub(reply, names)
    if _rx(names).search(re.sub(r"\s+", " ", clean)):  # a name split across lines
        raise ValueError("bank name survived scrubbing")
    if len(clean.splitlines()) < 40:
        raise ValueError(f"pack too short ({len(clean.splitlines())} lines)")
    out = root / "packs"
    out.mkdir(parents=True, exist_ok=True)
    meta = {"reference_firms": sorted(FIRMS) if curated else None, "name": name, "model": model, "date": date.today().isoformat(),
            "train_accessions": sorted({r["accession"] for _, r in slides}), "excluded_ciks": sorted(ex),
            "banks_count": st["n_banks"], "removed_lines": removed, "stats": st}
    atomic_write(out / f"{name}.md", (clean + "\n").encode())
    atomic_write(out / f"{name}.json", json.dumps(meta, indent=1).encode())
    return out / f"{name}.md"
