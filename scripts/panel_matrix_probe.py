"""Read-only check of repeated row keys in GPT plans and hand-written v2 grids."""
import json
from collections import Counter
from hashlib import sha256
from itertools import combinations, groupby, product
from math import comb
from pathlib import Path

from panel_loss_probe import ARCHIVE, RUN
from swarm_d import RUNS


def merge(panels):
    """Combine plain sibling grids in one slide row without aggregating values."""
    if len(panels) < 2:
        raise ValueError("Need multiple grids")
    first = panels[0]
    common = {k: first[k] for k in ("kind", "row", "row_header", "col_header", "columns")}
    labels = [r["label"] for r in first["rows"]]
    titles = [p["title"] for p in panels]
    for keys in (titles, labels, common["columns"]):
        if not keys or not all(k.strip() for k in keys) or len(set(keys)) != len(keys):
            raise ValueError("Missing or ambiguous key")
    for panel in panels:
        if panel["kind"] != "grid" or panel != dict(common, title=panel["title"], rows=panel["rows"]):
            raise ValueError("Different axes, layout or extra metadata")
        if [r["label"] for r in panel["rows"]] != labels:
            raise ValueError("Different row keys or order")
        for row in panel["rows"]:
            if set(row) != {"label", "cells"} or len(row["cells"]) != len(common["columns"]):
                raise ValueError("Unexpected row metadata or length")
    rows = [{"label": label, "cells": [v for p in panels for v in p["rows"][i]["cells"]]}
            for i, label in enumerate(labels)]
    # Keep the grouped data out of the renderer's grid schema.
    return {"axes": dict(common, columns=list(common["columns"])), "titles": titles, "rows": rows}


def restore(matrix):
    width = len(matrix["axes"]["columns"])
    if any(len(r["cells"]) != width * len(matrix["titles"]) for r in matrix["rows"]):
        raise ValueError("Incomplete matrix")
    return [dict(matrix["axes"], title=title,
                 rows=[dict(r, cells=r["cells"][i*width:(i+1)*width]) for r in matrix["rows"]])
            for i, title in enumerate(matrix["titles"])]


def inventory(path, digest):
    tasks = json.loads((path / "run.json").read_text())["tasks"]
    counts = Counter()
    for i, task in enumerate(tasks, 1):
        data = (path / f"{task}.spec.json").read_bytes()
        digest.update(data)
        slide, = json.loads(data)["slides"]
        rendered = (path / f"{task}.png").exists()
        counts.update(plans=1, rendered=rendered)
        if slide["layout"] != "tables":
            continue
        panels = slide["panels"]
        counts.update(tables=1, tables_rendered=rendered, panels=len(panels), multi=len(panels) > 1)
        narrow = [p for p in panels if p["kind"] == "labelled" or len(p["columns"]) == 2]
        counts.update(two_columns=len(narrow), two_pairs=comb(len(narrow), 2))
        keys = [[r["cells"][0].strip().casefold() for r in p["rows"]] for p in panels]
        for labels in keys:
            if len(labels) > len(set(labels)):
                counts["repeated_within"] += 1
                print("duplicate first column", i)
        for a, b in combinations(keys, 2):
            counts.update(pairs=1, shared=bool((set(a) & set(b)) - {""}))
    print(path.name, counts)
    return tasks


def inspect_grids(name, number, digest):
    image, build, _ = RUNS[name]
    reference = json.loads(Path(f"corpus/research/packing/{name}.json").read_text())["pages"][number-1]
    assert reference["image"] == Path(image).name
    assert reference["sha256"] == sha256((Path("corpus") / image).read_bytes()).hexdigest()
    digest.update(reference["sha256"].encode())
    slide = build()
    digest.update(json.dumps(slide, sort_keys=True).encode())
    grids = [p for p in slide["panels"] if p["kind"] == "grid"]
    for band, group in groupby(grids, key=lambda p: p["row"]):
        panels = list(group)
        matrix = merge(panels)
        assert restore(json.loads(json.dumps(matrix))) == panels
        # Verify independently by address, including the measure and both axis labels.
        expected = {(p["title"], r["label"], c): v for p in panels for r in p["rows"]
                    for c, v in zip(p["columns"], r["cells"], strict=True)}
        columns = list(product(matrix["titles"], matrix["axes"]["columns"]))
        actual = {(title, r["label"], c): v for r in matrix["rows"]
                  for (title, c), v in zip(columns, r["cells"], strict=True)}
        assert expected == actual
        ticks = len(matrix["rows"]) + len(matrix["axes"]["columns"])
        print(name, "band", band, "grids", len(panels), "values", len(actual),
              "axis ticks before/after", ticks * len(panels), ticks)
    return grids


if __name__ == "__main__":
    digest = sha256()
    tasks = inventory(RUN, digest)
    other = RUN.parent / (ARCHIVE / "3-native/run.txt").read_text().strip()
    repeat = inventory(other, digest)
    assert repeat == tasks
    gs = inspect_grids("GS6", 6, digest)
    citi = inspect_grids("CITI14", 14, digest)
    a, b = gs[:2]
    invalid = [[a, a], citi, [a, citi[0]], [a, dict(b, columns=b["columns"][::-1])],
               [a, dict(b, rows=b["rows"][::-1])], [a, dict(b, base=[0, 1])],
               [a, dict(b, rows=[dict(b["rows"][0], cells=[])] + b["rows"][1:])]]
    for case in invalid:
        try:
            merge(case)
        except ValueError:
            continue
        raise AssertionError("Accepted ambiguous group")
    print("rejected", len(invalid), "input digest", digest.hexdigest())
