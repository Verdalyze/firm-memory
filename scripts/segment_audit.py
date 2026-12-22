"""Check Barclays Priority segment output against an independent reading of c2 images 26 and 27."""

import io
import json
import math
import posixpath
import re
import sys
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path("corpus/research/segment-transfer")
IMAGES = Path("corpus/edgar/0001213900-26-114469/ea030984401ex99-c2")
IDS = ["Merchant Solutions", "Treasury Solutions", "Payables"]
PERIODS = ["2023A", "2024A", "2025E", "PF 2025E", "2026E", "2027E"]
# Metric-major, each in printed left-to-right order. Denominators omit corporate allocations.
KEY = [
    (756, (583, 133, 41), (77, 18, 5)),
    (880, (614, 180, 89), (70, 20, 10)),
    (954, (644, 215, 101), (67, 22, 11)),
    (970, (659, 216, 101), (68, 22, 10)),
    (1034, (691, 242, 111), (66, 23, 11)),
    (1116, (733, 272, 120), (65, 24, 11)),
    (275, (137, 124, 15), (50, 45, 5)),
    (328, (135, 169, 24), (41, 51, 8)),
    (374, (145, 201, 28), (39, 54, 7)),
    (396, (167, 201, 28), (42, 51, 7)),
    (420, (168, 222, 31), (40, 53, 7)),
    (456, (177, 247, 33), (39, 54, 7)),
    (168, (109, 111, 2), (49, 50, 1)),
    (204, (109, 155, 8), (40, 57, 3)),
    (224, (112, 182, 14), (37, 59, 4)),
    (238, (129, 178, 14), (40, 56, 4)),
    (245, (127, 196, 15), (38, 58, 4)),
    (267, (133, 217, 16), (36, 59, 5)),
]
HASHES = [
    "2d3101471a3cdc16211f453969dc4a6bbce4b21ea2e6b46a32ee903464841fdb",
    "673a9e37981b42b9f651be6ccbc69886f1c8e04991b69974101fe97b04ed68fc",
]


def check(ok, context):
    if not ok:
        raise ValueError(context)


def rel(z, path, node):
    base, filename = posixpath.split(path)
    rs = ET.fromstring(z.read(f"{base}/_rels/{filename}.rels"))
    rid = node.get(
        "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    )
    target = next(r for r in rs if r.get("Id") == rid)
    check(target.get("TargetMode") != "External", path)
    return posixpath.normpath(posixpath.join(base, target.get("Target"))).lstrip("/")


def book(data):
    with ZipFile(io.BytesIO(data)) as w:
        shared = []
        if "xl/sharedStrings.xml" in w.namelist():
            shared = [
                "".join(t.text or "" for t in item.findall(".//{*}t"))
                for item in ET.fromstring(w.read("xl/sharedStrings.xml"))
            ]
        sheet = ET.fromstring(w.read("xl/workbook.xml")).find(".//{*}sheet")
        xml = ET.fromstring(w.read(rel(w, "xl/workbook.xml", sheet)))
        cells = {}
        for c in xml.findall(".//{*}c"):
            value = c.findtext("{*}v")
            if c.get("t") == "s":
                value = shared[int(value)]
            if c.get("t") == "inlineStr":
                value = c.findtext(".//{*}t")
            cells[c.get("r")] = value
        return sheet.get("name"), cells


def compare(series, tab, cells, role, expected):
    ref = series.find("{*}" + role)
    cached = {int(p.get("idx")): p.findtext("{*}v") for p in ref.findall(".//{*}pt")}
    check(
        len(cached)
        == len(expected)
        == len(ref.findall(".//{*}pt"))
        == int(ref.find(".//{*}ptCount").get("val")),
        (role, cached),
    )
    formula = ref.findtext(".//{*}f").replace("$", "")
    name, area = formula.rsplit("!", 1)
    check(name.strip("'") == tab, formula)
    if role == "tx":
        area += ":" + area
    match = re.fullmatch(r"([A-Z]+)(\d+):\1(\d+)", area)
    check(match, formula)
    col, start, end = match.groups()
    source = [cells[f"{col}{i}"] for i in range(int(start), int(end) + 1)]
    for i, (a, b) in enumerate(zip(expected, source, strict=True)):
        for v in (b, cached[i]):
            check(
                v == a
                if role in ("cat", "tx")
                else math.isclose(float(v), a, abs_tol=1e-8, rel_tol=0),
                (formula, i, v, a),
            )


def check_source():
    allocations = [-1, -3, -5, -5, -9, -10] + [0] * 6 + [-54, -67, -83, -83, -93, -100]
    for (net, amounts, shares), cost in zip(KEY, allocations, strict=True):
        check(abs(net - sum(amounts) - cost) <= 1, net)
        check(sum(shares) == 100, shares)
        for amount, percent in zip(amounts, shares, strict=True):
            check(abs(100 * amount / sum(amounts) - percent) < 1, (amount, percent))
    packet = json.loads((ROOT / "book2.json").read_text())
    for page, h in zip(packet["pages"][25:27], HASHES, strict=True):
        check(
            page["sha256"]
            == h
            == sha256((IMAGES / page["image"]).read_bytes()).hexdigest(),
            page["image"],
        )


METRICS = ["Revenue", "Gross Profit", "Adjusted EBITDA"]


def labels(texts):
    texts = [(y, x, t.removesuffix(" (1)")) for y, x, t in texts]
    rows = [t for y, x, t in sorted(texts)]
    columns = [t for y, x, t in sorted(texts, key=lambda item: item[1]) if t in PERIODS]
    check(columns == PERIODS, columns)
    metrics = METRICS
    check([t for t in rows if t in metrics] == metrics, rows)
    for label in [
        *IDS,
        "Management forecasts",
        "Barclays",
        "Project Prism",
        "corporate allocations",
        "Boom, DMS and Sila Money",
    ]:
        check(any(label in t for t in rows), label)
    totals = [
        int(t[1:].replace(",", "")) for t in rows if re.fullmatch(r"\$[0-9,]+", t)
    ]
    check(totals == [row[0] for row in KEY], totals)
    print("18 net totals, legend, row and column labels and attribution verified")


def audit(path):
    check_source()
    with ZipFile(path) as z:
        frames = []
        texts = []
        for file in sorted(
            p for p in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+.xml", p)
        ):
            slide = ET.fromstring(z.read(file))
            for frame in slide.findall(".//{*}graphicFrame"):
                node = frame.find(".//{*}chart")
                if node is None:
                    continue
                name = rel(z, file, node)
                chart = ET.fromstring(z.read(name))
                if chart.find(".//{*}doughnutChart") is None:
                    continue
                off = frame.find(".//{*}off")
                frames.append((file, int(off.get("y")), int(off.get("x")), name, chart))
            for shape in slide.findall(".//{*}sp"):
                off = shape.find(".//{*}off")
                if off is not None:
                    texts.append(
                        (
                            file,
                            int(off.get("y")),
                            int(off.get("x")),
                            " ".join(t.text or "" for t in shape.findall(".//{*}t")),
                        )
                    )
        check(len(frames) == 18, len(frames))
        books = set()
        for i, (frame, (_, _, shares)) in enumerate(
            zip(sorted(frames), KEY, strict=True)
        ):
            _, _, _, name, chart = frame
            (ser,) = chart.findall(".//{*}doughnutChart/{*}ser")
            workbook = rel(z, name, chart.find(".//{*}externalData"))
            books.add(workbook)
            sheet, cells = book(z.read(workbook))
            compare(ser, sheet, cells, "tx", [METRICS[i // 6] + " " + PERIODS[i % 6]])
            compare(ser, sheet, cells, "cat", IDS)
            compare(ser, sheet, cells, "val", [v / 100 for v in shares])
        check(len(books) == 18, books)
        print("18 distinct workbooks and 54 cache values and categories verified")
        (ring_slide,) = {f[0] for f in frames}
        labels([(y, x, t) for f, y, x, t in texts if f == ring_slide])


if __name__ == "__main__":
    audit(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "Priority.pptx")
