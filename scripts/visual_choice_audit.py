"""Describe chart alternatives in one archived Wave 5 sweep, without rendering."""

import argparse
import json
from collections import Counter
from pathlib import Path

from firm_memory import compose

GRAPH = {"columns", "bridge"}
OTHER = {"cards", "labelled", "bullets", "grid", "table"}


def signature(slide):
    """Count chart kinds once, regardless of placement, multiplicity or styling."""
    layout = slide["layout"]
    if layout not in {"football_field", "tables"}:
        raise ValueError(f"Unclassified layout {layout}")
    kinds = {p["kind"] for p in compose._all_panels(slide)}
    unknown = kinds - GRAPH - OTHER
    if unknown:
        raise ValueError(f"Unclassified panels {sorted(unknown)}")
    result = kinds & GRAPH
    if layout == "football_field":
        result.add("range")
    return frozenset(result)


def summarize(rows):
    seen = set()
    counts = Counter()
    for r in rows:
        key = (r["content"], r["frame"])
        if key in seen:
            raise ValueError(f"Repeated frame {key}")
        seen.add(key)
        seq = [signature(p["slide"]) for p in r["picks"]]
        counts["frames"] += 1
        counts["picks"] += len(seq)
        if not seq:
            counts["no_valid"] += 1
            continue
        graphs = {s for s in seq if s}
        counts["no_graph"] += not graphs
        counts["graph_first"] += bool(seq[0])
        counts["graph_lower_only"] += bool(graphs and not seq[0])
        counts["graph_vs_none"] += bool(graphs and not all(seq))
        counts["different_graph_signatures"] += len(graphs) >= 2
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sweeps", type=Path, nargs="+")
    for path in parser.parse_args().sweeps:
        with path.open() as stream:
            print(path.name, json.dumps(summarize(json.loads(line) for line in stream if line.strip())))
