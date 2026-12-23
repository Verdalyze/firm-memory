"""AUTO-repertoire arm (docs/research/protocols/AUTO-repertoire.md): census of bank chart families, the arm's
generator hook, and the availability measures M1-M3.

    census                     # bank chart families on fit/check halves, and practised families per data shape
    measure --config NAME      # M1-M3 per split from OUT/<config>/gen.jsonl (AUTO-bench output)

Generator hook for auto_bench run: --generator auto_repertoire:generator
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import auto_bench as ab  # noqa: E402

# chart_types string -> family: first matching rule wins (frozen with the protocol)
FAMILIES = [
    ("football field", r"football|range bar|floating|horizontal range|range bars"),
    ("bridge", r"waterfall|bridge"),
    ("tornado", r"tornado"),
    ("histogram", r"histogram|distribution"),
    ("scatter/dot", r"scatter|dot plot|price target markers|broker price target"),
    ("area", r"area chart|stacked area"),
    ("combo bar+line", r"combo|with (daily )?volume|volume bar|dual-axis|dual axis|line overlay|bar and line|with line"),
    ("horizontal bar", r"horizontal bar"),
    ("stacked bar", r"stacked (bar|column)|100%"),
    ("gantt/calendar", r"gantt|calendar"),
    ("process/flow", r"process|flow diagram|funnel|chevron"),
    ("org/structure", r"org|structure|organi"),
    ("harvey", r"harvey"),
    ("timeline", r"timeline|milestone"),
    ("line", r"line chart|time series|^line"),
    ("pie/donut", r"pie|donut"),
    ("bar/column", r"bar chart|bar charts|column chart|benchmarking bar|^bars|bars$"),
]
_NOT_CHART = re.compile(r"table|legend|logo|footnote|text|bullet|header|list|reference line|median line|marker", re.I)
NEW_KINDS = {"combo": "combo bar+line", "hbars": "horizontal bar", "scatter": "scatter/dot"}
MIN_SHARE, MIN_PAGES, WEAK = 0.02, 3, 20


def real_families(ann):
    """Families a real page carries, from its annotated chart types."""
    got = set()
    for t in ann.get("chart_types") or []:
        t = str(t).lower()
        if _NOT_CHART.search(t):
            continue
        for fam, rx in FAMILIES:
            if re.search(rx, t):
                got.add(fam)
                break
    return got


def families(slide):
    """Families one of our page specs draws (see the protocol's mapping)."""
    if slide.get("layout") == "football_field":
        return {"football field"}
    out = set()
    for p in ab._panels(slide):
        k = p.get("kind")
        if k == "columns":
            out.add("football field" if p.get("range") else "stacked bar" if p.get("stacked") else "bar/column")
        elif k in NEW_KINDS:
            out.add(NEW_KINDS[k])
        else:
            m = {"bridge": "bridge", "line": "line", "ring": "pie/donut", "timeline": "timeline"}.get(k)
            if m:
                out.add(m)
    return out


def practised(pages=None):
    """{shape: set of families} on fit-half real pages, and {shape: n fit pages}."""
    pages = ab.real_pages() if pages is None else pages
    by, n = {}, Counter()
    for acc, _, ann in pages:
        if ab.half(acc) != "fit":
            continue
        s = ab.data_shape(ann.get("title", ""), ann.get("text", ""))
        n[s] += 1
        for f in real_families(ann):
            by.setdefault(s, Counter())[f] += 1
    return ({s: {f for f, c in by.get(s, Counter()).items() if c >= MIN_PAGES and c / n[s] >= MIN_SHARE} for s in n},
            dict(n))


def census():
    pages = ab.real_pages()
    c, n = {"fit": Counter(), "check": Counter()}, Counter()
    for acc, _, ann in pages:
        h = ab.half(acc)
        n[h] += 1
        c[h].update(real_families(ann))
    prac, nshape = practised(pages)
    return {"pages": dict(n), "families": {h: dict(c[h].most_common()) for h in c},
            "practised": {s: sorted(v) for s, v in prac.items()}, "fit_pages_per_shape": nshape}


def generator(slide, house_name, size):
    """AUTO-bench best generator with the repertoire redraws (opt-in)."""
    from firm_memory import compose as cp
    prof = ab.best_profile(house_name)
    res = cp.distinct(slide, k=4, style=prof, size=tuple(size), bank=house_name, wide=True, balance="stretch",
                      limits=dict(cp.STRICT, tables=True), repertoire=True)
    return [{"slide": p["slide"], "score": p["score"], "sig": p["sig"], "style": p.get("style", prof),
             "opts": p["opts"]} for p in res["picked"]]


def availability(gen_rows, src, prac, which):
    """M1-M3 per deck and pooled for the decks of split `which`, from AUTO-bench gen.jsonl rows."""
    want = {d for d, *_ in ab.decks(which)}
    per = {}
    for r in gen_rows:
        if r["deck"] not in want:
            continue
        shape = ab.frame_shape(src[r["content"]])
        ok = prac.get(shape, set())
        picks = [c for c in r["cands"] if not c.get("fallback")]
        fams = set().union(*(families(c["slide"]) for c in picks)) if picks else set()
        d = per.setdefault(r["deck"], {"frames": 0, "m1": 0, "m2": 0, "m3": 0, "new": 0})
        d["frames"] += 1
        d["m1"] += bool(fams & ok)
        d["m2"] += len(fams & ok)
        d["m3"] += bool(picks)
        d["new"] += bool(fams & set(NEW_KINDS.values()))
    tot = {k: sum(d[k] for d in per.values()) for k in ("frames", "m1", "m2", "m3", "new")}
    return {"decks": per, "pooled": dict(tot, M1=tot["m1"] / max(tot["frames"], 1), M2=tot["m2"] / max(tot["frames"], 1))}


ARM = ab.ROOT / "firm-memory-auto/repertoire"


def measure(config):
    base = (ab.OUT if config == "best" else ARM) / config
    rows = [json.loads(x) for x in (base / "gen.jsonl").read_text().splitlines()]
    prac, _ = practised()
    src = ab.contents()
    return {w: availability(rows, src, prac, w) for w in ("dev", "heldout")}



def deck_side(plan_file, which):
    """Secondary measures on the chosen pages: graph share counting the new kinds, pages with a new kind, distinct
    kinds and form entropy per deck (deck means), from an AUTO-bench plan file."""
    want = {d for d, *_ in ab.decks(which)}
    decks_ = [d for d in json.loads(Path(plan_file).read_text()) if d["deck"] in want]
    g, new, kinds, ent, pages = [], 0, [], [], 0
    for d in decks_:
        ps = [r["slide"] for r in d["pages"]]
        if not ps:
            continue
        pages += len(ps)
        graph = [ab.is_graph(s) or bool({p.get("kind") for p in ab._panels(s)} & set(NEW_KINDS)) for s in ps]
        g.append(sum(graph) / len(ps))
        new += sum(bool(families(s) & set(NEW_KINDS.values())) for s in ps)
        kinds.append(len({ab.kinds(s) for s in ps}))
        ent.append(ab.entropy([ab.form(s) for s in ps]))
    mean = lambda xs: round(sum(xs) / len(xs), 3) if xs else None
    return {"decks": len(g), "pages": pages, "graph share incl. new (deck mean)": mean(g), "new-kind pages": new,
            "distinct kinds (deck mean)": mean(kinds), "form entropy (deck mean)": mean(ent)}

# --- looking: before/after sheets and renders of every new-kind pick ------------------------------------------
def _sheet(items, png, cols=4, cell=420):
    """Contact sheet: [(image path or None, caption)] tiled by Chrome (16:9 and letter both fit, not stretched)."""
    from firm_memory.generate import render
    ch = int(cell * 0.62) + 34
    divs = []
    for k, (img, cap) in enumerate(items):
        x, y = (k % cols) * (cell + 8), (k // cols) * (ch + 8)
        inner = f'<img src="file://{img}" style="width:100%;height:100%;object-fit:contain">' if img else \
            '<div style="font:14px Arial;padding:40px;color:#999">no page</div>'
        divs.append(f'<div style="position:absolute;left:{x}px;top:{y}px;width:{cell}px">'
                    f'<div style="width:{cell}px;height:{int(cell * 0.62)}px;border:1px solid #999">{inner}</div>'
                    f'<div style="font:11px Arial;height:32px;overflow:hidden">{cap}</div></div>')
    W, H = cols * (cell + 8), ((len(items) + cols - 1) // cols) * (ch + 8)
    html = Path(png).with_suffix(".html")
    html.write_text(f'<!doctype html><body style="margin:0;background:#fff">{"".join(divs)}</body>')
    try:
        render(html, Path(png), (W, H))
    except Exception:  # noqa: BLE001 - headless Chrome can exit 2 after writing the screenshot
        if not Path(png).exists():
            raise


def before_after(which, per=12):
    """Sheets pairing the baseline's chosen page with the arm's, for every deck page where the arm chose a new kind."""
    base = {(d["deck"], r["content"]): r for d in json.loads((ab.OUT / "best" / f"plan-all.json").read_text())
            for r in d["pages"]}
    plan = json.loads((ARM / "repertoire" / f"plan-{which}.json").read_text())
    pairs = []
    for d in plan:
        for r in d["pages"]:
            fams = families(r["slide"]) & set(NEW_KINDS.values())
            if fams:
                b = base.get((d["deck"], r["content"]))
                pairs += [(b and b["out"] + ".png", f"BEFORE {d['deck']} {r['content']}"),
                          (r["out"] + ".png", f"AFTER {'+'.join(sorted(fams))}")]
    out = ARM / "sheets"
    out.mkdir(parents=True, exist_ok=True)
    for i in range(0, len(pairs), 2 * per):
        _sheet(pairs[i:i + 2 * per], out / f"before-after-{which}-{i // (2 * per) + 1}.png", cols=4)
    return len(pairs) // 2


def picks(which):
    """Render every generator pick that draws a new kind (chosen or not), for looking at."""
    from firm_memory import render_pptx as rp
    rows = [json.loads(x) for x in (ARM / "repertoire" / "gen.jsonl").read_text().splitlines()]
    want = {d for d, *_ in ab.decks(which)}
    size = {d: z for d, _, z, _ in ab.decks(which)}
    out, items = ARM / "picks" / which, []
    out.mkdir(parents=True, exist_ok=True)
    for r in rows:
        if r["deck"] not in want:
            continue
        for k, c in enumerate(r["cands"]):
            fams = families(c["slide"]) & set(NEW_KINDS.values())
            if not fams:
                continue
            name = re.sub(r"[:.@]", "-", f"{r['deck']}-{r['content']}-{k}")
            png = out / f"{name}.png"
            if not png.exists():
                f = out / f"{name}.pptx"
                rp.render({"spec": 2, "deck": ab.DECK, "slides": [c["slide"]]}, f, tuple(size[r["deck"]]),
                          style=c["style"], **(c["opts"] or {}))
                rp.to_png(f, out / "tmp", width=size[r["deck"]][0])[0].rename(png)
            items.append((str(png), f"{r['deck']} {r['content']} #{k} {'+'.join(sorted(fams))}"))
    (ARM / "sheets").mkdir(parents=True, exist_ok=True)
    for i in range(0, len(items), 16):
        _sheet(items[i:i + 16], ARM / "sheets" / f"picks-{which}-{i // 16 + 1}.png", cols=4)
    return len(items)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "census"
    if cmd == "census":
        print(json.dumps(census(), indent=1))
    elif cmd == "run":  # the arm's config, written under firm-memory-auto/repertoire/ (not bench/)
        which = sys.argv[sys.argv.index("--split") + 1]
        ab.OUT = ARM
        ab.run("repertoire", which, gen_spec="auto_repertoire:generator")
    elif cmd == "look":
        which = sys.argv[sys.argv.index("--split") + 1]
        print("pairs", before_after(which), "picks", picks(which))
    elif cmd == "measure":
        cfg = sys.argv[sys.argv.index("--config") + 1]
        out = measure(cfg)
        (ARM / f"availability-{cfg}.json").write_text(json.dumps(out, indent=1))
        print(json.dumps({w: v["pooled"] for w, v in out.items()}, indent=1))
