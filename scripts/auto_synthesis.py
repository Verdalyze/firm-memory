"""AUTO-synthesis: one opt-in preset wiring the AUTO arms that held up (docs/research/protocols/AUTO-synthesis.md).
No model calls. Every setting is frozen from its arm; nothing is tuned here.

    cd <repo> && env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
        uv run python scripts/auto_synthesis.py CMD
      run [--split heldout|dev]   # bench run of the preset, config "synthesis" under firm-memory-auto/synthesis/
      compare [--split heldout]   # preset vs bench/best: pooled measures and per-deck sign tests
      demo                        # 3 complete Kestrel Lane Advisory decks (deck folders, contact sheet, PDF)

Generator, per frame:
  1. repertoire candidates (AUTO-repertoire: combo, horizontal bars, scatter as extra redraws);
  2. compaction (AUTO-compaction): keep the candidates at >= 95% of house type; if none, walk the compaction ladder
     (abbreviate, qualify, columns, heading) until a rung yields a fitting, non-overflowing candidate;
  3. space (AUTO-space): every pick rendered once and given its pixel space penalty; picks that overflow or collide
     are dropped when a clean one exists; a frame with no pick gets the space-solved fallback.
Chooser, per deck: score - LAM * space penalty (AUTO-space, lam 1.0), then the exact deck planner (AUTO-alternation:
real-deck rhythm targets and the bank-practice floor on form by data shape).
AUTO-shape-to-form is left out: its mode chooser passed by deleting charts, its mix chooser failed.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import auto_bench as ab  # noqa: E402

OUT = ab.ROOT / "firm-memory-auto/synthesis"
LAM = 1.0  # AUTO-space amendment 1 (held-out setting)
GEN, CHOOSE = "auto_synthesis:generator", "auto_synthesis:chooser"


def _rep(slide, house, size):
    import auto_repertoire as ar
    try:
        return ar.generator(slide, house, size)
    except Exception:  # noqa: BLE001 - as the bench: a frame that cannot be composed has no generated page
        return []


def generator(slide, house, size):
    import auto_compaction as ac
    import auto_space as sp
    from firm_memory import compact
    from firm_memory import compose as cp
    size = tuple(size)
    c0 = _rep(slide, house, size)
    picks = [dict(c, rung="none") for c in ac._fitting(c0, size)]
    if not picks:
        prof = ab.best_profile(house)
        err = lambda s: cp.measure(s, prof, size, deck=ab.DECK).get("error")
        for rung, s2, _log in compact.ladder(slide, err):
            picks = [dict(c, rung=rung) for c in ac._fitting(_rep(s2, house, size), size, strict=True)]
            if picks:
                break
    picks = picks or c0
    if picks:
        return sp.guard([sp._scored(c, size) for c in picks])
    return sp.solve_fallback(slide, house, size)


def chooser(pages):
    import auto_alternation as alt
    for pg in pages:
        for c in pg["candidates"]:
            if "pen" in c and not c.get("fallback"):
                c["score"] = c["score"] - LAM * c["pen"]
    return alt.planner(pages)


def run(which="heldout"):
    ab.OUT = OUT
    return ab.run("synthesis", which, GEN, CHOOSE)


# --- comparison --------------------------------------------------------------------------------------------------
KEYS = ["pages", "missing pages", "fallback pages", "graph pages", "distinct forms (deck mean)",
        "distinct kinds (deck mean)", "form entropy (deck mean)", "longest run (deck mean)", "graph share (deck mean)",
        "practice share (deck mean)", "fill (median)", "cover (median)", "pages with band > 0.15",
        "pages with a mid gap", "collision pages", "overflow pages", "type sizes (mean) (deck mean)",
        "share >=95% house type", "invented numbers"]


def sign_p(wins, losses):
    """One-sided sign test, P(X >= wins) with X ~ Bin(wins + losses, 1/2)."""
    from math import comb
    n = wins + losses
    return sum(comb(n, k) for k in range(wins, n + 1)) / 2 ** n if n else 1.0


def compare(which="heldout"):
    base = json.loads((ab.OUT / "best" / "score-all.json").read_text())
    arm = json.loads((OUT / "synthesis" / f"score-{which}.json").read_text())
    rows = {k: (base[which].get(k), arm[which].get(k)) for k in KEYS}
    bd = {d["deck"]: d for d in base["per deck"] if d["split"] == which}
    tests = {}
    for key, better in (("form entropy", 1), ("distinct kinds", 1), ("fill", 1), ("mid gaps", -1),
                        ("pages per frame", 1)):
        w = l = 0
        for d in arm["per deck"]:
            if d["split"] != which or d["deck"] not in bd:
                continue
            diff = (d[key] - bd[d["deck"]][key]) * better
            w, l = w + (diff > 1e-9), l + (diff < -1e-9)
        tests[key] = {"up": w, "down": l, "tied": len(bd) - w - l, "p": round(sign_p(w, l), 4)}
    res = {"pooled": rows, "sign tests": tests}
    (OUT / f"compare-{which}.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    return res


# --- demo decks ----------------------------------------------------------------------------------------------------
DEMO = ["surgery@jp-morgan@1600", "bumble@citi@1056", "mix-1@morgan-stanley@1056"]  # complete, few fallbacks


def demo(decks=DEMO, which="heldout"):
    """Each deck's chosen pages, in order, copied to OUT/demo/<deck>/ with a contact sheet and a one-file PDF.
    Needs Pillow: `uv run --with pillow`."""
    import shutil
    from PIL import Image, ImageDraw
    plan = {d["deck"]: d for d in json.loads((OUT / "synthesis" / f"plan-{which}.json").read_text())}
    for did in decks:
        d, dst = plan[did], OUT / "demo" / did.replace("@", "-")
        dst.mkdir(parents=True, exist_ok=True)
        pngs = []
        for n, row in enumerate(d["pages"], 1):
            src = Path(row["out"])
            for ext in (".png", ".pptx"):
                shutil.copy(src.with_suffix(ext), dst / f"{n:02d}-{src.name[3:]}{ext}")
            pngs.append(dst / f"{n:02d}-{src.name[3:]}.png")
        ims = [Image.open(p).convert("RGB") for p in pngs]
        ims[0].save(dst / "deck.pdf", save_all=True, append_images=ims[1:])
        cw = 520
        th = [round(im.height * cw / im.width) for im in ims]
        cols = 3
        rows = -(-len(ims) // cols)
        sheet = Image.new("RGB", (cols * (cw + 16) + 16, rows * (max(th) + 36) + 16), "white")
        dr = ImageDraw.Draw(sheet)
        for i, (im, p) in enumerate(zip(ims, pngs)):
            x, y = 16 + (i % cols) * (cw + 16), 16 + (i // cols) * (max(th) + 36)
            sheet.paste(im.resize((cw, th[i])), (x, y + 20))
            dr.rectangle([x - 1, y + 19, x + cw, y + 20 + th[i]], outline=(160, 160, 160))
            dr.text((x, y + 2), p.stem, fill="black")
        sheet.save(dst / "contact-sheet.png")
        print(dst, len(ims), "pages; missing:", d["missing"])


if __name__ == "__main__":
    args = sys.argv[1:]
    opt = lambda k, dflt=None: args[args.index(k) + 1] if k in args else dflt
    cmd = args[0] if args else ""
    if cmd == "run":
        run(opt("--split", "heldout"))
        ab.OUT = OUT
        ab.score("synthesis", opt("--split", "heldout"))
    elif cmd == "compare":
        compare(opt("--split", "heldout"))
    elif cmd == "demo":
        demo(args[1:] or DEMO)
    else:
        print(__doc__)
