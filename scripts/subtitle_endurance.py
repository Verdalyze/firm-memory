"""Local paired stress run. See docs/research/protocols/subtitle-endurance.md."""
import argparse
from collections import Counter, defaultdict
import copy
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import xml.etree.ElementTree as ET
import zipfile

from firm_memory import collide, render_pptx as ppt
from scripts import render_stress

ROOT = Path(__file__).resolve().parents[1]
STYLES = ("morgan-stanley", "goldman-sachs", "citi", "jp-morgan")
SIZES = ((1056, 816), (1600, 900))
SUFFIX = ("", " under the proposed transaction terms",
          " under the proposed transaction terms and alternative assumptions about operating performance",
          " based on management projections and alternative assumptions about revenue growth, operating performance and the timing of cash flows")


def fingerprint(source):
    paths = [Path(__file__), Path(render_stress.__file__), ROOT / "docs/research/protocols/subtitle-endurance.md"]
    paths += sorted((ROOT / "src/firm_memory").glob("*.py")) + sorted(ppt.STYLES.glob("*.json"))
    digest = hashlib.sha256(sys.version.encode())
    for path in paths + [source]:
        digest.update(path.name.encode())
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    for tool, flag in (("soffice", "--version"), ("pdftotext", "-v")):
        digest.update(subprocess.check_output([tool, flag], stderr=subprocess.STDOUT, timeout=30))
    return digest.hexdigest()


def bind(out, digest):
    marker = out / "fingerprint"
    if marker.exists():
        if marker.read_text().strip() != digest:
            raise ValueError("Run fingerprint changed. Use the original snapshot or a new output directory.")
    else:
        with marker.open("x") as f:
            print(digest, file=f)


def validate(row, name, digest):
    if row.get("case") != name or row.get("digest") != digest or set(row.get("arms", {})) != {"1", "2"}:
        raise ValueError(f"Invalid checkpoint for {name}")


def jobs(seeds, pages):
    inputs = [("soho", n) for n in range(pages)]
    inputs.extend((kind, seed) for seed in range(62000, 62000 + seeds) for kind in render_stress.KINDS)
    for kind, seed in inputs:
        for size in SIZES:
            for style in STYLES:
                yield kind, seed, size, style


def screen(xml_text, text, subtitle):
    def words(s):
        return Counter(re.findall(r"\w+", unicodedata.normalize("NFKC", s).lower()))
    flags = []
    if re.search(r"\d+\.\d+\.\d+", text):
        flags.append("joined")
    if words(xml_text) - words(text):
        flags.append("missing")
    if words(subtitle) - words(text):
        flags.append("subtitle")
    return flags


def atomic(path, data):
    tmp = path.with_suffix(".part")
    tmp.write_text(json.dumps(data, sort_keys=True, indent=1))
    tmp.replace(path)


def measure(spec, style, size, lines, tmp, out, name, cache):
    profile = ppt.load_style(style)
    profile["subtitle"]["max_lines"] = lines
    path = tmp / f"arm{lines}.pptx"
    try:
        ppt.render(spec, path, size=size, style=profile)
    except ValueError as e:
        return {"flags": ["fit"], "reason": str(e)[:200]}
    with zipfile.ZipFile(path) as z:
        xml = z.read("ppt/slides/slide1.xml")
    if xml in cache:
        return dict(cache[xml], reused=True)
    cmd = ["soffice", "-env:UserInstallation=" + (out / "office").as_uri(), "--headless",
           "--convert-to", "pdf", "--outdir", str(tmp), str(path)]
    subprocess.run(cmd, check=True, timeout=90, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    pdf = path.with_suffix(".pdf")
    text = subprocess.check_output(["pdftotext", str(pdf), "-"], timeout=20).decode()
    if not text.strip():
        raise RuntimeError("Empty PDF extraction")
    expected = " ".join(t.text or "" for t in ET.fromstring(xml).iterfind(".//{*}t"))
    flags = screen(expected, text, spec["slides"][0].get("subtitle", ""))
    hits = collide.collisions(xml, tables=True)
    if hits:
        flags.append("collision")
    if name.startswith("soho") or "joined" in flags or name.startswith(("football-62000-", "tables-62000-")):
        for file in (path, pdf):
            shutil.copyfile(file, out / "examples" / f"{name}-{lines}{file.suffix}")
    cache[xml] = {"flags": flags, "hits": len(hits)}
    return cache[xml]


def run(args, digest):
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    lock = (out / "lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    bind(out, digest)
    for folder in ("pairs", "examples"):
        (out / folder).mkdir(exist_ok=True)
    source = json.loads(args.source.read_text())
    if len(source["slides"]) != 5:
        raise ValueError("Expected the five-page Soho development spec")
    start = time.monotonic()
    counts = defaultdict(Counter)
    status = dict(pid=os.getpid(), digest=digest, total=8232, done=0, state="running", groups=counts)

    def save(state):
        status.update(state=state, updated=time.time())
        atomic(out / "status.json", status)

    save("running")
    try:
        for kind, seed, size, style in jobs(512, 5):
            name = f"{kind}-{seed}-{size[0]}-{style}"
            dest = out / "pairs" / (name + ".json")
            if dest.exists():
                row = json.loads(dest.read_text())
                validate(row, name, digest)
            else:
                if (out / "STOP").exists() or time.monotonic() - start >= args.seconds:
                    save("paused")
                    return
                if shutil.disk_usage(out).free < 2 * 1024**3:
                    raise RuntimeError("Insufficient free disk")
                if kind == "soho":
                    spec = dict(source, slides=[copy.deepcopy(source["slides"][seed])])
                else:
                    spec, _ = render_stress.KINDS[kind](seed)
                    spec["slides"][0]["subtitle"] += SUFFIX[seed % len(SUFFIX)]
                with tempfile.TemporaryDirectory(dir=out) as work:
                    cache = {}
                    arms = {str(i): measure(spec, style, size, i, Path(work), out, name, cache)
                            for i in ((1, 2) if seed % 2 else (2, 1))}
                row = dict(case=name, digest=digest, arms=arms)
                atomic(dest, row)
            a, b = (row["arms"][k]["flags"] for k in ("1", "2"))
            delta = "both_flagged" if a and b else "rescued" if a else "regressed" if b else "both_clear"
            for group in ("all", f"{kind}/{size[0]}/{style}", kind):
                counts[group][delta] += 1
                for arm, flags in (("one", a), ("two", b)):
                    counts[group].update(f"{arm}_{flag}" for flag in flags)
            status["done"] += 1
            if status["done"] % 10 == 0 or status["done"] == 1:
                save("running")
        save("complete")
    except BaseException:
        save("interrupted")
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--seconds", type=int, default=14400)
    parser.add_argument("--digest")
    args = parser.parse_args()
    digest = fingerprint(args.source)
    if not args.digest:
        print(digest)
    elif digest != args.digest:
        parser.error("Fingerprint differs from requested run")
    else:
        run(args, digest)
