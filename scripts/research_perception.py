"""In-memory slide regression benchmark. Needs NumPy, Pillow, Node and pixelmatch."""
import hashlib
import io
import json
import os
import subprocess
from pathlib import Path
from statistics import mean

import numpy as np
from PIL import Image

BASE = Path("corpus/bench")
OUT = Path("corpus/research/perception")
NODE = Path(os.environ.get("SLIDE_NODE_ROOT", "~/.cache/codex-runtimes/codex-primary-runtime/dependencies/node")).expanduser()
# Compare RGBA arrays directly with the installed pixelmatch. Return scalar measurements only.
COMPARE = """
import fs from 'node:fs';
const [path, w, h] = process.argv.slice(1);
const pm = (await import(path)).default;
const data = fs.readFileSync(0), n = w*h*4;
const ref = data.subarray(0,n), scores = [];
for (let i=n; i<data.length; i+=n) {
  const actual=data.subarray(i,i+n), mask=Buffer.alloc(n);
  const a=pm(ref,actual,null,+w,+h,{threshold:0.1});
  const b=pm(ref,actual,mask,+w,+h,{threshold:0.2,diffMask:true});
  const tiles=new Uint16Array(w*h/256);
  for (let k=0;k<w*h;k++) if (mask[4*k+3]) tiles[Math.floor(k/w/16)*w/16+Math.floor(k%w/16)]++;
  scores.push({pm10:a/(w*h), pm20:b/(w*h), tile_pm:Math.max(...tiles)});
}
console.log(JSON.stringify(scores));
"""
LOCAL = ["tile_pm", "tile_ssim", "tile_rms"]
METRICS = ["mae", "pm10", "pm20", "mean_ssim", *LOCAL]
CASES = ["jpeg", "shift", "overlay", "small"]


def tiles(x, n):
    h, w = x.shape
    return x.reshape(h//n, n, w//n, n).transpose(0, 2, 1, 3)


def patch(ref):
    h, w = ref.shape
    contrast = abs(np.diff(ref, axis=0, prepend=ref[:1])) + abs(np.diff(ref, axis=1, prepend=ref[:, :1]))
    choices = [(float(contrast[y:y+16, x:x+64].mean()), y, x)
               for y in range(h//6, 5*h//6-16, 16) for x in range(48, w-112, 64)]
    active = sorted(c for c in choices if c[0] > 5)
    _, y, x = active[len(active)//2]
    return y, x


def variants(rgb, y, x):
    yield rgb
    shift = rgb.copy()
    shift[y:y+16, x:x+64] = rgb[y:y+16, x-1:x+63]
    yield shift
    overlap = rgb.copy()
    overlap[y:y+16, x:x+64] = np.minimum(rgb[y:y+16, x:x+64], rgb[y-3:y+13, x:x+64])
    yield overlap
    small = rgb.copy()
    small[y:y+16, x+24:x+40] = rgb[y-1:y+15, x+24:x+40]
    yield small


def luma(im):
    return np.asarray(im.convert("L"), dtype=np.float32)


def metrics(ref, actual):
    diff = ref - actual
    rms = np.sqrt(tiles(diff**2, 16).mean((2, 3)))
    y, x = np.unravel_index(rms.argmax(), rms.shape)
    a, b = tiles(ref, 8), tiles(actual, 8)
    ma, mb = [v.mean((2, 3), keepdims=True) for v in (a, b)]
    u, v = a-ma, b-mb
    lum = (2*ma*mb + 2.55**2)/(ma**2 + mb**2 + 2.55**2)
    sim = (2*(u*v).mean((2, 3)) + 7.65**2)/((u*u+v*v).mean((2, 3)) + 7.65**2)
    loss = 1 - lum[:, :, 0, 0]*sim
    return dict(mae=float(abs(diff).mean()), tile_rms=float(rms.max()),
                mean_ssim=float(loss.mean()), tile_ssim=float(loss.max())), int(y)*16, int(x)*16


def evaluate(task):
    path = Path("corpus") / task["slide"]
    im = Image.open(path).convert("RGB")
    im = im.resize((960, 16*round(60*im.height/im.width)), Image.Resampling.LANCZOS)
    ref = luma(im)
    y, x = patch(ref)
    inputs = [im.convert("RGBA").tobytes()]
    rows = []
    for quality in (75, 90, 97):
        for case, rgb in zip(CASES, variants(np.asarray(im), y, x), strict=True):
            buffer = io.BytesIO()
            changed = Image.fromarray(rgb)
            pixels = int((abs(luma(changed) - ref) > 15).sum())
            changed.save(buffer, format="JPEG", quality=quality, subsampling=2)
            actual = Image.open(buffer).convert("RGB")
            inputs.append(actual.convert("RGBA").tobytes())
            scores, ty, tx = metrics(ref, luma(actual))
            left, right = (x+24, x+40) if case == "small" else (x, x+64)
            hit = ty < y+16 and ty+16 > y and tx < right and tx+16 > left
            rows.append(dict(deal=task["accession"], id=task["id"], quality=quality, case=case, changed_pixels=pixels,
                             rect=[left, y, right, y+16], peak=[tx, ty], localized=hit, **scores))
    cmd = [NODE/"bin/node", "--input-type=module", "-e", COMPARE,
           NODE/"node_modules/pixelmatch/index.js", str(im.width), str(im.height)]
    scores = json.loads(subprocess.check_output(cmd, input=b"".join(inputs)))
    for row, score in zip(rows, scores, strict=True):
        row.update(score)
    return rows


def rate(rows, metric):
    return round(mean(mean(r["flags"][metric] for r in rows if r["deal"] == d)
                      for d in sorted({r["deal"] for r in rows})), 4)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    seen, deals = set(), set()
    for split in "ra":
        tasks = [json.loads((BASE/"tasks"/(tid+".json")).read_text())
                 for tid in (BASE/f"set-{split}.txt").read_text().splitlines()]
        hashes = {hashlib.sha256((Path("corpus")/t["slide"]).read_bytes()).hexdigest() for t in tasks}
        names = {t["accession"] for t in tasks}
        assert not (seen & hashes or deals & names)
        seen.update(hashes)
        deals.update(names)
        rows = [r for task in tasks for r in evaluate(task)]
        if split == "r":
            cuts = {k: max(r[k] for r in rows if r["case"] == "jpeg") for k in METRICS}
        for r in rows:
            flags = {k: r[k] > cuts[k] for k in METRICS}
            flags["majority"] = sum(flags[k] for k in LOCAL) >= 2
            flags["zero_pm20"] = r["pm20"] > 0
            flags["rms_hit"] = flags["tile_rms"] and r["localized"]
            r["flags"] = flags
        stats = {}
        for key in ["jpeg", "any", *CASES[1:]]:
            group = [r for r in rows if r["case"] == key or (key == "any" and r["case"] != "jpeg")]
            for q in (None, 75, 90, 97):
                subset = [r for r in group if q is None or r["quality"] == q]
                stats[f"{key}_{q or 'all'}"] = {k: rate(subset, k) for k in rows[0]["flags"]}
        # Post hoc check for shifts that leave uniform regions almost unchanged.
        subset = [r for r in rows if r["changed_pixels"] > 0]
        stats["observable"] = {k: rate(subset, k) for k in rows[0]["flags"]}
        (OUT/f"{split}.json").write_text(json.dumps(dict(cuts=cuts, stats=stats, rows=rows), indent=2))
        print(split, cuts, stats["any_all"], stats["jpeg_all"], flush=True)


if __name__ == "__main__":
    main()
