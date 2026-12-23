"""Isolated synthetic export replay. See docs/research/protocols/subtitle-recovery.md."""
import argparse
from collections import Counter, defaultdict
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

from scripts import subtitle_endurance as e

DIGEST = "7b172af7a147a06e9129bab34a7e953076a85a698db2a56e965f083361af18f5"
ARMS = {"repeat": (2, False), "third": (3, False), "layout": (2, True), "both": (3, True)}


def normalize_tracking(text, style, width):
    if style == "jp-morgan" and width == 1600:
        return re.sub(r"(?m)^[ \t]*C O N F I D E N T I A L[ \t]*$", "CONFIDENTIAL", text, count=1)
    return text


def lost_word(text, subtitle):
    words = re.findall(r"\w+", subtitle)
    if words:
        match = re.search(r"\b" + r"\W+".join(words) + r"\b", text, re.I)
        if match:
            return text[:match.start()] + text[match.start() + len(words[0]):]
    return None


def diagnostic(expected, text, subtitle, style, width):
    fixed = normalize_tracking(text, style, width)
    flags = e.screen(expected, fixed, subtitle)
    altered = lost_word(fixed, subtitle)
    control = "unavailable"
    if altered is not None:
        lost = e.screen(expected, altered, subtitle)
        control = "caught" if {"missing", "subtitle"} & (set(lost) - set(flags)) else "unconfirmed"
    return dict(raw=e.screen(expected, text, subtitle), normalized=flags, control=control)


def choose(outcomes):
    if (set(outcomes) != set(ARMS) or outcomes["repeat"] != "fit"
            or set(outcomes.values()) - {"fit", "collision", "clear"}):
        raise ValueError("Incomplete geometry or changed baseline")
    return next((arm for arm in ("layout", "third", "both") if outcomes[arm] == "clear"), None)


def read(path):
    return json.loads(path.read_text())


def check_arm(arm):
    flags = arm["flags"]
    if flags == ["fit"] and isinstance(arm.get("reason"), str) and arm["reason"] and "hits" not in arm:
        return
    if (type(arm.get("hits")) is not int or arm["hits"] < 0
            or flags != [k for k in ("joined", "missing", "subtitle", "collision") if k in flags]
            or bool(arm["hits"]) != ("collision" in flags)):
        raise ValueError("Invalid original arm")


def cohort(base):
    if ((base / "digest").read_text().strip() != DIGEST
            or e.fingerprint(base / "input.json") != DIGEST):
        raise ValueError("Use the frozen snapshot, inputs and toolchain")
    for folder, total in (("results", 8232), ("geometry", 8192), ("confirmed", 113)):
        status = read(base / folder / "status.json")
        if (status["state"] != "complete" or status["digest"] != DIGEST
                or {"results": status.get("done"), "geometry": status.get("processed"),
                    "confirmed": status["groups"].get("all", {}).get("exported")}[folder] != total):
            raise ValueError(f"Incomplete {folder}")
    rows = []
    for kind, seed, size, style in e.jobs(512, 5):
        name = f"{kind}-{seed}-{size[0]}-{style}"
        path = name + ".json"
        pair = read(base / "results/pairs" / path)
        e.validate(pair, name, DIGEST)
        for arm in pair["arms"].values():
            check_arm(arm)
        if kind == "soho" or pair["arms"]["2"]["flags"] != ["fit"]:
            continue
        prior = read(base / "geometry" / path)
        if prior["case"] != name or prior["digest"] != DIGEST:
            raise ValueError(f"Invalid geometry for {name}")
        choice = choose(prior["outcomes"])
        rows.append(dict(case=name, kind=kind, seed=seed, style=style, size=size, length=seed % 4,
                         sample="pilot" if seed < 62028 else "later", choice=choice,
                         outcomes=prior["outcomes"], reason=pair["arms"]["2"]["reason"]))
    for folder, keys in (("geometry", rows), ("confirmed", [r for r in rows if r["sample"] == "pilot" and r["choice"]])):
        if {p.stem for p in (base / folder).glob("*.json")} != {"status", *(r["case"] for r in keys)}:
            raise ValueError(f"Unexpected {folder} records")
    return rows


def replay(row, folder):
    kind, seed = row["kind"], row["seed"]
    spec, _ = e.render_stress.KINDS[kind](seed)
    spec["slides"][0]["subtitle"] += e.SUFFIX[row["length"]]
    key = "horizontal_bands" if kind == "football" else "column_fallback"
    observed = {}
    with tempfile.TemporaryDirectory(dir=folder) as scratch:
        for arm, (lines, layout) in ARMS.items():
            profile = e.ppt.load_style(row["style"])
            profile["subtitle"]["max_lines"] = lines
            file = Path(scratch) / (arm + ".pptx")
            try:
                e.ppt.render(spec, file, size=row["size"], style=profile, **{key: layout})
            except ValueError as err:
                if arm == "repeat" and str(err)[:200] != row["reason"]:
                    raise ValueError("Changed fit reason " + row["case"]) from err
                observed[arm] = "fit"
            else:
                with zipfile.ZipFile(file) as z:
                    xml = z.read("ppt/slides/slide1.xml")
                observed[arm] = "collision" if e.collide.collisions(xml, tables=True) else "clear"
        if observed != row["outcomes"] or choose(observed) != row["choice"]:
            raise ValueError("Changed geometry " + row["case"])
        if row["choice"]:
            (Path(scratch) / (row["choice"] + ".pptx")).replace(folder / (row["case"] + ".pptx"))


def export(batch, base, out):
    paths = [out / "exports" / (r["case"] + ".pptx") for r in batch]
    if any(p.with_suffix(".pdf").exists() for p in paths):
        raise ValueError("Stale exports")
    subprocess.run(["soffice", "-env:UserInstallation=" + (out / "office").as_uri(),
                    "--headless", "--convert-to", "pdf", "--outdir", paths[0].parent, *paths],
                   check=True, timeout=240)
    for row, path in zip(batch, paths):
        pdf = path.with_suffix(".pdf")
        info = subprocess.check_output(["pdfinfo", pdf], timeout=20).decode()
        if not re.search(r"(?m)^Pages:\s+1$", info):
            raise ValueError(f"Expected a single PDF page: {pdf}")
        text = subprocess.check_output(["pdftotext", pdf, "-"], timeout=20).decode()
        if not text.strip():
            raise ValueError(f"Empty PDF: {pdf}")
        with zipfile.ZipFile(path) as z:
            xml = z.read("ppt/slides/slide1.xml")
        expected = " ".join(t.text or "" for t in ET.fromstring(xml).iterfind(".//{*}t"))
        spec, _ = e.render_stress.KINDS[row["kind"]](row["seed"])
        subtitle = spec["slides"][0]["subtitle"] + e.SUFFIX[row["length"]]
        row.update(diagnostic(expected, text, subtitle, row["style"], row["size"][0]))
        row["pdf_sha256"] = hashlib.sha256(pdf.read_bytes()).hexdigest()
        if row["sample"] == "pilot":
            prior = read(base / "confirmed" / (row["case"] + ".json"))
            if prior != dict(digest=DIGEST, **{k: row[k] for k in ("case", "choice", "raw", "normalized")}):
                raise ValueError("Pilot drift " + row["case"])


def summarize(rows):
    groups = defaultdict(Counter)
    for row in rows:
        for key in ("all", row["sample"], row["kind"], row["style"], str(row["size"][0]),
                    f"length/{row['length']}", "repair/" + (row["choice"] or "none")):
            group = groups[key]
            group["eligible"] += 1
            if "raw" in row:
                group["exported"] += 1
                group["raw_clear"] += not row["raw"]
                group["normalized_clear"] += not row["normalized"]
                group[row["control"]] += 1
                group.update(row["raw"])
    return groups


def run(base, out):
    original = cohort(base)
    rows = [row.copy() for row in original]
    out.mkdir()
    (out / "exports").mkdir()
    status = dict(digest=DIGEST, state="running", eligible=len(rows), processed=0, pid=os.getpid())
    e.atomic(out / "status.json", status)
    try:
        pending = []
        for n, row in enumerate(rows, 1):
            if any((d / "STOP").exists() for d in (base / "results", base / "geometry", out)):
                raise InterruptedError("Stop requested")
            if shutil.disk_usage(out).free < 2 * 1024**3:
                raise RuntimeError("Insufficient free disk")
            replay(row, out / "exports")
            if row["choice"]:
                pending.append(row)
            if len(pending) == 32 or n == len(rows):
                if pending:
                    export(pending, base, out)
                    pending.clear()
                with (out / "cases.jsonl").open("a") as file:
                    for item in rows[status["processed"]:n]:
                        print(json.dumps(item, sort_keys=True), file=file)
                status["processed"] = n
                e.atomic(out / "status.json", status)
        if cohort(base) != original:
            raise ValueError("Changed cohort")
        status.update(state="complete", groups=summarize(rows),
                      sha256=hashlib.sha256((out / "cases.jsonl").read_bytes()).hexdigest())
    except BaseException as exc:
        status.update(state="interrupted", error=str(exc))
        raise
    finally:
        e.atomic(out / "status.json", status)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    base = args.base.resolve()
    with (base / "recovery-export.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(base, args.out.resolve())
