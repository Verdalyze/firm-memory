"""Exploratory V02 worksheet replay. Run python -m scripts.excel_style_position OUT from the checkout."""

import argparse
import json
import random
from collections import Counter
from pathlib import Path
from statistics import fmean
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from firm_memory.office import R, _Zip
from scripts.design_signals import XN, _column, _styles, _theme
from scripts.design_vintage import load_panel

MANIFEST = Path("docs/research/protocols/V02-sources.csv")
MAPPING = Path("corpus/research/vintage-replica/excel/paths.json")
V02_SHA256 = "9a0595ee728ae7c20c1f9600bb99eb9fbe3cdbd7425f2c97babb5dd8eb8ee79a"
PAYLOAD = {XN + key for key in ("f", "v", "is")}


def cells(sheet, styles):
    """Match V02 visible occupancy, including cached values and unevaluated formulas."""
    fmt = sheet.find(XN + "sheetFormatPr")
    default = fmt.get("defaultColWidth", "1") if fmt is not None else "1"
    ranges = [(int(c.get("min")), int(c.get("max")), c) for c in sheet.iter(XN + "col")]
    hidden, result = {}, {}
    for row in sheet.iter(XN + "row"):
        if row.get("hidden") in ("true", "1") or row.get("ht") == "0":
            continue
        for cell in row.findall(XN + "c"):
            if not any(e.tag in PAYLOAD and (e.text or len(e)) for e in cell):
                continue
            col = _column(cell.get("r"))
            if col not in hidden:
                attr = next((c for lo, hi, c in reversed(ranges) if lo <= col <= hi), {})
                hidden[col] = attr.get("hidden") in ("true", "1") or float(attr.get("width", default)) == 0
            if hidden[col]:
                continue
            result[int(row.get("r")), col] = styles[int(cell.get("s", "0"))]
    return result


def masked(sheet, styles):
    """Replace payloads with presence markers in the parsed tree, never in the source workbook."""
    for cell in sheet.iter(XN + "c"):
        if any(e.tag in PAYLOAD and (e.text or len(e)) for e in cell):
            for child in list(cell):
                if child.tag in PAYLOAD:
                    cell.remove(child)
            cell.set("t", "n")
            ET.SubElement(cell, XN + "v").text = "0"
    return cells(sheet, styles)


def _rank(grid):
    rows, cols = ({k: i for i, k in enumerate(sorted(keys))} for keys in map(set, zip(*grid)))
    return {(rows[r], cols[c]): style for (r, c), style in grid.items()}


def compare(a, b):
    """Dice on joint style tuples, with either no address, absolute address, or occupied-axis ranks."""
    n = len(a) + len(b)
    common = (Counter(a.values()) & Counter(b.values())).total()
    return dict(bag=200 * common / n, exact=200 * len(a.items() & b.items()) / n,
                rank=200 * len(_rank(a).items() & _rank(b).items()) / n)


def controls(grid, seed):
    keys = sorted(grid)
    rows, cols = (sorted(set(axis)) for axis in zip(*keys))
    values = [grid[k] for k in keys]
    random.Random(seed).shuffle(values)
    swapped = grid.copy()
    # Swap only aligned, occupied positions in first and last row bands.
    h = max(1, len(rows) // 4)
    for top, bottom in zip(rows[:h], rows[-h:]):
        for c in cols:
            if (top, c) in grid and (bottom, c) in grid:
                swapped[top, c], swapped[bottom, c] = grid[bottom, c], grid[top, c]
    out = dict(blocks=swapped, shuffle=dict(zip(keys, values)))
    for arm in ("row", "column", "both"):
        out[arm] = {
            (r + (arm != "column" and r >= rows[len(rows) // 2]),
             c + (arm != "row" and c >= cols[len(cols) // 2])): style
            for (r, c), style in grid.items()
        }
    out["sparse_row"] = {**out["row"], (rows[len(rows) // 2], cols[0]): grid[keys[0]]}
    out["sparse_column"] = {**out["column"], (rows[0], cols[len(cols) // 2]): grid[keys[0]]}
    return out


def _read(row):
    with ZipFile(row["path"]) as z:
        package = _Zip(z)
        book = package.xml("xl/workbook.xml")
        refs = package.rels("xl/workbook.xml")
        for rel in package.xml("xl/_rels/workbook.xml.rels"):
            if rel.get("TargetMode") == "External":
                refs.pop(rel.get("Id"), None)
        parts = dict(refs.values())
        theme = package.xml(parts["theme"]) if "theme" in parts else None
        styles = _styles(package.xml(parts["styles"]), _theme(theme))
        for i, sheet in enumerate(book.iter(XN + "sheet")):
            if sheet.get("state", "visible") != "visible":
                continue
            role, part = refs[sheet.get(R + "id")]
            if role != "worksheet":
                continue
            xml = package.xml(part)
            data = cells(xml, styles)
            if len(data) >= 20:
                marker = masked(xml, styles) if row["issue"].startswith("2026") else None
                yield sheet.get("name"), (i, data, marker)


def summarize(rows):
    books = {}
    for row in rows:
        books.setdefault((row["publisher"], row["issue"]), []).append(row)
    result = dict(books=len(books), sheets=len(rows))
    for metric in ("bag", "exact", "rank"):
        means = [fmean(r[metric] for r in book) for book in books.values()]
        result[metric] = dict(mean=fmean(means), below95=sum(r[metric] < 95 for r in rows),
                              below100=sum(r[metric] < 100 for r in rows))
    return result


def sensitivity(records, metric, cutoff):
    """Only nontrivial swaps and shuffles are positives. Real revisions are unlabeled."""
    trials = [r for r in records if r["arm"] in {"shuffle", "blocks", "marker", "row", "column", "both"}]
    positives = [r for r in trials if r["arm"] in {"blocks", "shuffle"} and r["changed"]]
    return dict(positive=len(positives), negative=len(trials) - len(positives),
                flagged=sum(r[metric] < cutoff for r in trials),
                detected=sum(r[metric] < cutoff for r in positives))


def run(panel, out):
    out.mkdir(parents=True, exist_ok=False)
    sources = {(r["series"], r["issue"]): r for r in panel}
    records, coverage = [], []
    for (series, issue), row in sources.items():
        if not issue.startswith("2026"):
            continue
        old = dict(_read(sources[series, "2025" + issue[4:]]))
        new = dict(_read(row))
        key = dict(publisher=row["publisher"], issue=issue)
        coverage.append(dict(key, prior=len(old), current=len(new), paired=len(old.keys() & new.keys())))
        for name, (i, data, marker) in new.items():
            variants = controls(data, row["sha256"] + str(i))
            variants["marker"] = marker
            if name in old:
                variants["year"] = old[name][1]
            for arm, modified in variants.items():
                records.append(dict(key, sheet=i, arm=arm, changed=data != modified, **compare(data, modified)))
    stats = {arm: summarize([r for r in records if r["arm"] == arm])
             for arm in ("marker", "blocks", "shuffle", "row", "column", "both",
                         "sparse_row", "sparse_column", "year")}
    stats["blocks_changed"] = summarize([r for r in records if r["arm"] == "blocks" and r["changed"]])
    cutoffs = {metric: {str(c): sensitivity(records, metric, c) for c in (90, 95, 100)}
               for metric in ("bag", "exact", "rank")}
    for tag, data in (("sheets", records), ("coverage", coverage), ("summary", stats),
                      ("sensitivity", cutoffs)):
        (out / f"{tag}.json").write_text(json.dumps(data, indent=2) + "\n")
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new output directory")
    parser.add_argument("--mapping", type=Path, default=MAPPING)
    args = parser.parse_args()
    run(load_panel(MANIFEST, args.mapping, V02_SHA256), args.out)
