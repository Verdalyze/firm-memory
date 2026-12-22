"""Offline tracing for the first H25-GPT native run. Requires the ignored archive."""
from collections import Counter
from hashlib import sha256
import json
from copy import deepcopy
from pathlib import Path
import re
from statistics import mean
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from firm_memory import proxy, spec, tasks

ROOT = Path("corpus")
ARCHIVE = ROOT / "bench/h25-chatgpt"
CACHE = ARCHIVE / "1-native"
RUN = ARCHIVE / "bench/runs/gpt-6.1-sol-xbank-v3b-native-20261221180321"


def contains(text, values):
    """Test a contiguous sequence in numeric order, preserving full number boundaries."""
    tokens = re.findall(r"-?\d+(?:,\d{3})*(?:\.\d+)?", text)
    numbers = [t.replace(",", "") for t in tokens]
    return any(numbers[i:i+len(values)] == values for i in range(len(numbers)))


def cash_flow(n, task, slide):
    # Locate the visually checked $m row in the local transcription. Exclude terminal
    # values, Dec-25 for IHS, and use the Class A allocation for Utz.
    ref = json.loads((ROOT / task["slide"]).with_suffix(".json").read_text())["text"]
    label = {5: "UFCF", 11: "Unlevered FCF", 28: "Unlevered FCF",
             31: "Unlevered Free Cash Flow to C-Corp (Class A)"}.get(n, "Unlevered Free Cash Flow")
    row = re.search(re.escape(label) + r"[:| ,$\d]+", ref)[0]
    values = re.findall(r"\$(\d+)", row)[int(n == 5):None if n == 16 else -1]
    assert len(values) == {2: 10, 5: 5, 11: 4, 16: 6, 22: 5, 28: 5, 31: 6}[n]
    full = (ROOT / "edgar" / task["accession"] / "proxy.txt").read_text()
    block = proxy.projections(full)
    cells, = [r["cells"][1:] for r in slide["panels"][0]["rows"]
              if r["cells"][0].startswith("Unlevered")]
    print("DCF", n, len(values), "facts/full/extract", *(int(contains(s, values))
          for s in (task["facts"], full, block)), "all n.a.", set(cells) == {"n.a."})


def compact(text):
    return "".join(text.split())


def table_cells(table):
    return [[compact("".join(t.text or "" for t in c.findall(".//{*}t")))
             for c in r.findall("{*}tc")] for r in table.findall("{*}tr")]


def check_objects(slide, xml, totals):
    if slide["layout"] == "tables":
        for panel, tbl in zip(slide["panels"], xml.findall(".//{*}tbl"), strict=True):
            expected = [[compact(v) for v in r["cells"]] for r in panel["rows"]]
            assert table_cells(tbl)[-len(expected):] == expected
            totals.update(panels=1, rows=len(expected), cells=sum(map(len, expected)))
    else:
        assert slide["layout"] == "football_field"
        shown = []
        for shape in xml.findall(".//{*}sp"):
            name = shape.find(".//{*}cNvPr").get("name")
            if name.startswith("Value: "):
                shown.append(float(shape.find(".//{*}t").text))
        ends = [float(r[k]) for g in slide["groups"] for r in g["rows"] for k in ("low", "high")]
        assert shown == ends
        totals.update(endpoints=len(ends))


def main():
    meta = json.loads((RUN / "run.json").read_text())
    assert (CACHE / "run.txt").read_text() == RUN.name
    pack = Path(meta["pack"]).read_text()
    selected = [t for t in tasks.load_tasks(ROOT) if t["id"] in meta["tasks"]]
    assert [t["id"] for t in selected] == meta["tasks"] and len(selected) == 35
    fingerprint = sha256((meta["model"] + pack + json.dumps(selected)).encode()).hexdigest()
    assert fingerprint == (ARCHIVE / "inputs.sha256").read_text()
    failures = {json.loads(line)["task"] for line in (RUN / "failures.jsonl").read_text().splitlines()}
    coding = ROOT / "research/anatomy/coding.jsonl"
    counts = {(r["id"], r["source"]): r["panels"] for r in map(json.loads, coding.read_text().splitlines())
              if r["source"] in ("real", "gpt_native")}
    digest = sha256()
    totals = Counter()

    def cached(prompt):
        return (CACHE / sha256(prompt.encode()).hexdigest()).read_text()

    for n, task in enumerate(selected, 1):
        tid = task["id"]
        history = []
        result, errors = spec.make_spec(task, pack, cached, history=history)
        assert result == json.loads((RUN / f"{tid}.spec.json").read_text())
        totals.update(replayed=1, repairs=len(history)-1, rejected=int(bool(errors)))
        assert (RUN / f"{tid}.png").exists() == (tid not in failures)
        if tid in failures:
            continue
        assert not errors
        slide, = result["slides"]
        totals[slide["layout"]] += 1
        original = counts[tid, "real"]
        planned = len(slide["panels"]) if slide["layout"] == "tables" else 1
        assert planned == counts[tid, "gpt_native"]
        if planned < original:
            totals["loss_" + slide["layout"]] += 1
            totals["missing_blocks"] += original - planned
            totals["above_table_cap"] += int(slide["layout"] == "tables" and original > 3)
        digest.update(bytes([original, planned]))
        with ZipFile(RUN / f"{tid}.pptx") as book:
            xml = book.read("ppt/slides/slide1.xml")
        check_objects(slide, ET.fromstring(xml), totals)
        digest.update(xml)
        digest.update(json.dumps(result, sort_keys=True).encode())
        if task["slide_type"] == "DCF" or n in (8, 24, 29):
            image = ROOT / task["slide"]
            for path in (image, image.with_suffix(".json"), RUN / f"{tid}.png"):
                digest.update(path.read_bytes())
        if task["slide_type"] == "DCF":
            cash_flow(n, task, slide)
            digest.update((ROOT / "edgar" / task["accession"] / "proxy.txt").read_bytes())
        if n == 8:
            targets = re.findall(r"Analyst [A-F]\s+\w+ \d+, \d{4}\s+\$([\d.]+)", task["facts"])
            assert len(targets) == 6
            average = f"{mean(map(float, targets)):.2f}"
            ref = json.loads((ROOT / task["slide"]).with_suffix(".json").read_text())["text"]
            trial = deepcopy(result)
            row, = [r for g in trial["slides"][0]["groups"] for r in g["rows"]
                    if "price targets" in r["label"]]
            row["markers"] = [{"label": "Average", "value": average}]
            trial["receipts"].append({"value": average, "formula": "(" + "+".join(targets) + ")/6"})
            print("Soho average in reference, spec, accepted as trial", "Average: $" + average in ref,
                  average in json.dumps(slide), not spec.check(trial, task["facts"]))
        if n == 29:
            ref = json.loads((ROOT / task["slide"]).with_suffix(".json").read_text())["text"]
            amounts = re.findall(r"\b\d+\.\d+x", ref)[:7]
            shown = [r["cells"][-1] for r in slide["panels"][0]["rows"][1:8]]
            print("Car wash multiples in facts, spec", all(v in task["facts"] for v in amounts),
                  sorted(amounts) == sorted(shown))
    print(totals, "missing", len(failures))
    print(digest.hexdigest())


if __name__ == "__main__":
    main()
