"""Font-fix re-run of wave 4 X's typeface control (protocol docs/research/protocols/X-fidelity-v2.md, requirement 3).
Same pairs, same references, same frozen v1 and v2 distances as scripts/wave4_x_fidelity.py; only the renders are redone,
now that render_pptx carries installed font files into the private LibreOffice profile. No model calls.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts [FONTCONFIG_FILE=...] uv run python scripts/fontfix_rerun.py faces  OUT
    env -u VIRTUAL_ENV PYTHONPATH=src:scripts                       uv run python scripts/fontfix_rerun.py score  OUT [N_DIR]

`faces` writes OUT/faces/*.png, OUT/faces.json and OUT/pdffonts.json (the faces LibreOffice drew, per pair).
`score` scores every pair under v1 and v2 (pool features reused from wave 4 X's cache) and writes OUT/score.json.
N_DIR: a folder of wave 3 N's {key}-before.png / {key}-after.png for the four dev pairs (default: the published ones).
"""
import json
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median

import fidelity_validate as fv
import wave4_x_fidelity as fx
from firm_memory import fidelity as fd
from firm_memory import render_pptx as rp


def _pair(job):
    w, key, src = job
    stem = fx.re.sub(r"[^A-Za-z0-9-]", "_", f"{w}-{key}-" + "-".join(Path(src).relative_to(fx.WAVES[w]).parts[:-1]
                                                                    + (Path(src).stem,)).replace("/", "-"))
    res = {"wave": w, "key": key, "src": str(src), "face": fx.FACE[key.split("-")[0]], "pdffonts": {}}
    with tempfile.TemporaryDirectory() as td:
        for tag, face in (("arial", "Arial"), ("face", res["face"])):
            deck = fx.with_face(Path(src), Path(td) / f"{stem}-{tag}.pptx", face)
            try:
                png = rp.to_png(deck, Path(td) / tag)[0]
            except Exception as e:
                res["error"] = str(e)[:200]
                return res
            pdf = rp.to_pdf(deck, Path(td) / f"pdf-{tag}")
            out = subprocess.run(["pdffonts", str(pdf)], capture_output=True, text=True).stdout
            res["pdffonts"][tag] = sorted({ln.split()[0].split("+")[-1] for ln in out.splitlines()[2:] if ln.strip()})
            res[f"{tag}_png"] = str(shutil.copy(png, fx.OUT / "faces" / f"{stem}-{tag}.png"))
    return res


def faces():
    (fx.OUT / "faces").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as ex:
        rows = list(ex.map(_pair, fx.face_sources()))
    (fx.OUT / "faces.json").write_text(json.dumps(rows, indent=1))
    (fx.OUT / "pdffonts.json").write_text(json.dumps({f"{r['wave']}|{r['src']}": r.get("pdffonts") for r in rows}, indent=1))
    print(len(rows), "pairs,", sum("error" in r for r in rows), "errors")


def pairs(n_dir: Path):
    rows = []
    for key in ("CITI14", "CV-FF", "MQ-FF", "KR-PREC"):
        refs, bank, target = fx.wave_refs("N", key)
        rows.append({"wave": "N", "key": key, "arial_png": str(n_dir / f"{key}-before.png"),
                     "face_png": str(n_dir / f"{key}-after.png"), "refs": refs, "bank": bank, "target": target})
    for r in json.loads((fx.OUT / "faces.json").read_text()):
        if "error" not in r:
            refs, bank, target = fx.wave_refs(r["wave"], r["key"])
            rows.append({**r, "refs": refs, "bank": bank, "target": target})
    return rows


def score(n_dir: Path):
    E = json.loads((fx.ROOT / "firm-memory-fidelity/validation.json").read_text())["scale"]
    dists = {"v1": lambda a, b: fd.style_distance(a, b, E),
             "v2": lambda a, b: fd.style_distance(a, b, fd.SCALE_V2, version=2)}
    P = fv.pool(fx.CORPUS)
    prs = pairs(n_dir)
    F = fx.feature_cache({p for b in P for p, *_ in P[b]} | {q for r in prs for q in (r["arial_png"], r["face_png"], r["target"], *r["refs"])})
    rows, floors = [], {}
    for r in prs:
        refs = [F[q] for q in r["refs"] if F.get(q)]
        row = {k: r[k] for k in ("wave", "key", "src") if k in r}
        row["split"] = "dev" if r["wave"] in fx.DEV_WAVES else "test"
        for v, d in dists.items():
            floors.setdefault((r["bank"], v), fv.floor_set(P, F, r["bank"]))
            fc = fx.span(refs, floors[r["bank"], v], d)
            a, f = fx.pct(F[r["arial_png"]], refs, fc, d), fx.pct(F[r["face_png"]], refs, fc, d)
            row[v] = {"arial": a, "face": f, "delta": f - a}
        rows.append(row)
    summ = {}
    for split in ("test", "dev"):
        for v in dists:
            ds = [abs(x[v]["delta"]) for x in rows if x["split"] == split]
            summ[f"{split} {v}"] = {"n": len(ds), "median_abs": round(median(ds), 2), "within10": round(sum(d <= 10 for d in ds) / len(ds), 3),
                                    "max_abs": round(max(ds), 1)}
    (fx.OUT / "score.json").write_text(json.dumps({"rows": rows, "summary": summ}, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    fx.OUT = Path(sys.argv[2])
    fx.OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "faces":
        faces()
    else:
        if not (fx.OUT / "features.json").exists():  # the pool's features do not depend on the renders
            shutil.copy(fx.ROOT / "firm-memory-wave4-x/features.json", fx.OUT / "features.json")
        score(Path(sys.argv[3]) if len(sys.argv) > 3 else fx.ROOT / "firm-memory-wave3-n")
