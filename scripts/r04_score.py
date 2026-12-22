"""Read exported DrawingML independently of the chart renderer."""
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from datetime import date
from decimal import Decimal
from zipfile import ZipFile

from r04 import ROOT, cases, manifest


def number(label, unit):
    if unit == "fraction":
        assert label.endswith("%")
    elif unit == "usd_m":
        assert "$" in label
    return Decimal(label.replace(",", "").replace("$", "").rstrip("%")) / (100 if unit == "fraction" else 1)


def text(node):
    return "".join(n.text or "" for n in node.findall(".//{*}t"))


def check(root, case):
    unit = case["unit"]
    shapes = {}
    for sp in root.findall(".//{*}sp"):
        shapes.setdefault(sp.find(".//{*}cNvPr").get("name"), []).append(sp)
    ticks = []
    for tick in shapes["Tick"]:
        y = int(tick.find(".//{*}off").get("y")) + int(tick.find(".//{*}ext").get("cy")) / 2
        ticks.append((float(number(text(tick), unit)), y))
    lo, bottom = min(ticks)
    hi, top = max(ticks)
    def y_of(v):
        return bottom + (float(v)-lo)*(top-bottom)/(hi-lo)
    assert all(abs(y_of(v)-y) <= 4 for v, y in ticks), "tick"
    header, *rows = case["rows"]
    days = [date.fromisoformat(r[0]).toordinal() for r in rows]
    grid = next(n for n in root.findall(".//{*}cxnSp") if n.find(".//{*}cNvPr").get("name") == "Grid")
    left = int(grid.find(".//{*}off").get("x"))
    width = int(grid.find(".//{*}ext").get("cx"))
    for j, name in enumerate(header[1:], 1):
        sp, = shapes["Series: " + name]
        off = sp.find(".//{*}off")
        path = sp.find(".//{*}path")
        ext = sp.find(".//{*}ext")
        points = [tuple(int(off.get(a)) + int(p.get(a))*int(ext.get("c"+a))/int(path.get(b))
                        for a, b in [("x","w"), ("y","h")]) for p in path.findall(".//{*}pt")]
        assert len(points) == 2*len(rows)-1, "vertices"
        for i, (x,y) in enumerate(points):
            day = days[(i+1)//2]
            assert abs(x-left-width*(day-days[0])/(days[-1]-days[0])) <= 4, "date"
            assert abs(y-y_of(rows[i//2][j])) <= 4, "value"
        labels = shapes["Endpoint: " + name]
        assert len(labels) == 2
        for label, row in zip(labels, (rows[0], rows[-1])):
            word, amount = text(label).split()
            assert word == name and number(amount, unit) == Decimal(row[j]), "endpoint"
        if unit == "fraction":
            cells = root.findall(".//{*}tr")[j].findall("{*}tc")
            assert text(cells[0]) == name
            assert number(text(cells[-1]), "number") == (Decimal(rows[-1][j])-Decimal(rows[0][j]))*10000, "bp"


def run(folder):
    from firm_memory.step_series import render_series
    if not __debug__ or manifest() != "cb0f886dc20f4eeb3c7ac9db8cbbe6ec67672ecebe7d1c8c6946235cacb59eee":
        raise RuntimeError("Enable assertions and check R04 inputs")
    folder.mkdir()
    results = []
    for case in cases():
        out = folder / (case["name"] + ".pptx")
        shared = sum(len(set(r[1:])) < len(r)-1 for r in case["rows"][1:-1])
        record = dict(name=case["name"], shared=shared)
        results.append(record)
        try:
            render_series(case["rows"], case["unit"], "Illustrative forecast revisions", out)
            with ZipFile(out) as z:
                xml = z.read("ppt/slides/slide1.xml")
            record["sha"] = hashlib.sha256(xml).hexdigest()
            root = ET.fromstring(xml)
            check(root, case)
            endpoint = next(s for s in root.findall(".//{*}sp") if s.find(".//{*}cNvPr").get("name").startswith("Endpoint: "))
            label = endpoint.find(".//{*}t")
            label.text = "2099E  " + label.text.split()[1]
            try:
                check(root, case)
            except AssertionError as e:
                assert str(e) == "endpoint"
                record["ok"] = True
            else:
                raise RuntimeError("undetected corruption")
        except Exception as e:
            record["error"] = repr(e)
    (folder/"results.json").write_text(json.dumps(results, indent=2))
    print(sum(bool(r.get("ok")) for r in results), "passed,", sum(r["shared"] > 0 for r in results), "with overlap")
    print([r for r in results if "error" in r][:2])


if __name__ == "__main__":
    run(ROOT/sys.argv[1])
