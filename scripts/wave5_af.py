"""Wave 5 AF: extract_pptx after the AC overfit fixes and master/layout furniture. Protocol:
docs/research/protocols/AF-native2.md. Reuses the AC harness (scripts/wave5_ac.py). No model calls.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave5_af.py CMD [--label L]

CMD:
  dev       measure on AC's 9 development decks and AC's 3 (spent) confirmatory decks, both read from AC's outputs
  genheld   the 5 new random profiles (seed in the protocol), only after the freeze
  held      decks, ablation, measure, misses and e2e on the 5 new profiles
  native    the 7 external decks: recovered profiles, sketches (furniture drawn) and Kestrel Lane pages
"""
import copy
import json
import sys
import zipfile
from pathlib import Path

import wave5_ac as ac
from firm_memory import render_pptx as rp
from firm_memory import style_extract as se
from _workspace import WORKSPACE

AC_OUT = ac.OUT
OUT = Path(str(WORKSPACE) + "/firm-memory-wave5-af")
SEED, N = 20261224, 5


def dev(label):
    for held in (False, True):
        print("== AC", "spent confirmatory" if held else "development", flush=True)
        ac.measure(AC_OUT, held, label)
        ac.misses(AC_OUT, held, label)


def genheld():
    ac.heldout_profiles(OUT, seed=SEED, n=N)


def held(label):
    ac.OUT = OUT  # profiles(held=True) reads OUT/heldout-profiles
    ac.decks(OUT, True)
    ac.ablate(OUT, True)
    ac.measure(OUT, True, label)
    ac.misses(OUT, True, label)
    ac.e2e(OUT, True, label)


def sketch(els, cx, cy, path, bg=None, W=1200):
    """AC's geometry sketch (scripts/wave5_ac.py) plus the slide background and pictures as grey boxes with a dark
    outline (their pixels are never read). Master and layout furniture is in `els` since AF."""
    H = round(W * cy / cx)
    base = bytes(int(bg[i:i + 2], 16) for i in (0, 2, 4)) if bg else b"\xff\xff\xff"
    px = [bytearray(base * W) for _ in range(H)]

    def rect(x0, y0, x1, y1, c):
        x0, x1 = max(0, int(x0 * W / cx)), min(W, max(int(x0 * W / cx) + 1, int(x1 * W / cx)))
        y0, y1 = max(0, int(y0 * H / cy)), min(H, max(int(y0 * H / cy) + 1, int(y1 * H / cy)))
        for y in range(y0, y1):
            px[y][3 * x0:3 * x1] = bytes(c) * max(x1 - x0, 0)
    for e in els:
        if e["kind"] == "pic":
            rect(e["x"], e["y"], e["x"] + e["w"], e["y"] + e["h"], (90, 90, 90))
            d = 2 * cx / W
            rect(e["x"] + d, e["y"] + d, e["x"] + e["w"] - d, e["y"] + e["h"] - d, (215, 215, 215))
    tmp = H and str(path) + ".tmp.png"
    ac.sketch([e for e in els if e["kind"] != "pic"], cx, cy, Path(tmp), W)
    # composite: AC's sketch is drawn on white; keep its non-white pixels over ours
    import zlib
    raw = zlib.decompress(b"".join(_chunks(Path(tmp).read_bytes(), b"IDAT")))
    Path(tmp).unlink()
    stride = 3 * W + 1
    for y in range(H):
        row = raw[y * stride + 1:(y + 1) * stride]
        for x in range(W):
            c = row[3 * x:3 * x + 3]
            if c != b"\xff\xff\xff":
                px[y][3 * x:3 * x + 3] = c
    ac._png(path, W, H, px)


def _chunks(b, kind):
    i = 8
    while i < len(b):
        n = int.from_bytes(b[i:i + 4], "big")
        if b[i + 4:i + 8] == kind:
            yield b[i + 8:i + 8 + n]
        i += 12 + n


def native(out=OUT):
    """Part 2 (AF): each external deck's recovered profile, sketches of three slides with master furniture and
    background, its thumbnail, and one new page in the recovered style for Kestrel Lane Advisory."""
    d = out / "native"
    d.mkdir(parents=True, exist_ok=True)
    summary = {}
    for f in sorted(ac.NATIVE.glob("*/*.pptx")):
        slug = f.parent.name
        prof = se.extract_pptx(f)
        (d / f"{slug}-profile.json").write_text(json.dumps(prof, indent=1))
        deck = se._read_pptx(f)
        n = len(deck["slides"])
        dense = max(range(n), key=lambda k: sum(1 for e in deck["slides"][k] if e["kind"] in ("sp", "tbl", "ln")))
        picks = sorted({min(2, n - 1), n // 2, dense})
        for i in picks:
            sketch(deck["slides"][i], deck["cx"], deck["cy"], d / f"{slug}-source-s{i + 1}.png", deck["bgs"][i])
        z = zipfile.ZipFile(f)
        if "docProps/thumbnail.jpeg" in z.namelist():
            (d / f"{slug}-thumbnail.jpeg").write_bytes(z.read("docProps/thumbnail.jpeg"))
        base = copy.deepcopy(se.NEUTRAL)
        base["notes"]["bottom"] = min(0.935, ((prof.get("footer") or {}).get("y") or 1) - 0.01)
        rec = se.renderable(prof, base=base)
        got = None
        for name, sl in (("summary", ac.SUMMARY), ("bridge", ac.BRIDGE)):
            try:
                ac.render_deck([sl], rec, d / f"{slug}-kestrel.pptx")
                got = name
                break
            except (ValueError, KeyError, TypeError) as e:
                summary.setdefault(slug, {})[f"fail_{name}"] = str(e)[:120]
        if got:
            rp.to_png(d / f"{slug}-kestrel.pptx", d)
        summary.setdefault(slug, {}).update({"slides": n, "sketched": [i + 1 for i in picks], "rendered": got,
                                             "sections": sorted(k for k, v in prof.items() if v and k not in ac.SKIP)})
        print(slug, summary[slug], flush=True)
    (d / "summary.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1]
    label = sys.argv[sys.argv.index("--label") + 1] if "--label" in sys.argv else "af"
    {"dev": lambda: dev(label), "genheld": genheld, "held": lambda: held(label),
     "native": lambda: native(OUT)}[cmd]()
