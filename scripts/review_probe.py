"""Replay saved workbook edits across independent chart processes on a synthetic model."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile


def run(directory):
    model = Path("corpus/research/transfer5/Model.xlsx")
    file = directory / "workbook.xlsx"
    with ZipFile(model) as source:
        parts = {k: source.read(k) for k in source.namelist()}
    sheet = "xl/worksheets/sheet1.xml"

    def write(xml):
        with ZipFile(file, "w") as z:
            for k, content in parts.items():
                z.writestr(k, xml if k == sheet else content)

    write(parts[sheet])
    args = [str(file), "--sheet", "Estimates", "--range", "A1:D13", "--units", "fraction",
            "--timing", "effective", "--as-of", "2024-11-30", "--review", str(directory/"receipt")]
    prefix = [sys.executable, "-m"]
    subprocess.run(prefix + ["firm_memory.chart_review", "capture"] + args, check=True)
    brief = directory/"brief.json"
    brief.write_text(json.dumps(dict(title="Illustrative estimates", units="fraction", timing="effective")))

    def launch(name, allowed):
        target = directory / (name + ".pptx")
        proc = subprocess.run(prefix + ["firm_memory.chart_mcp"] + args +
                              ["--brief", str(brief), "--out", str(target)], capture_output=True)
        assert proc.returncode == (0 if allowed else 2) and target.exists() == allowed, name
        if allowed:
            with ZipFile(target) as z:
                return z.read("ppt/slides/slide1.xml")

    baseline = launch("original", True)
    for row in range(2, 14):
        for column in "BCD":
            cell = column + str(row)
            tree = ET.fromstring(parts[sheet])
            node = tree.find(f".//{{*}}c[@r='{cell}']/{{*}}v")
            node.text = str(float(node.text)+0.0001)
            write(ET.tostring(tree))
            launch(cell, False)
    assert b"OutsideSelection" in parts[sheet]
    write(parts[sheet].replace(b"OutsideSelection", b"OtherText"))
    assert launch("excluded", True) == baseline
    write(parts[sheet])
    assert launch("restored", True) == baseline
    print("36/36 stale restarts refused, three controls identical")


if __name__ == "__main__":
    directory = Path(tempfile.mkdtemp(prefix="review-probe-"))
    print(directory)
    run(directory)
