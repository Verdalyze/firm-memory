"""Exploratory DCF receipt checks on saved Wave G files, not source verification.

Run python scripts/g_receipt_audit.py ../firm-memory-wave2-g
Only the observed integer-input growth and margin formula forms are supported.
"""

import json
import re
import sys
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile


def cell_text(cell):
    return " ".join("".join(t.text or "" for t in p.findall(".//{*}t"))
                    for p in cell.findall(".//{*}p")).strip()


def projection(path):
    with ZipFile(path) as ppt:
        slide = ET.fromstring(ppt.read("ppt/slides/slide1.xml"))
    tables = []
    for tbl in slide.findall(".//{*}tbl"):
        rows = [[cell_text(cell) for cell in tr.findall("{*}tc")] for tr in tbl.findall("{*}tr")]
        if any(row[0].endswith("Total Revenue") for row in rows):
            tables.append(rows)
    table, = tables
    return table


def amount(text):
    if not re.fullmatch(r"\$?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)", text):
        raise ValueError("Expected an unsigned integer amount")
    return int(text.removeprefix("$").replace(",", ""))


def audit(table, receipts):
    """One status per receipt. A repeated case-free margin cannot identify either case."""
    dates = [re.sub(r"\(\d+\)$", "", date) for date in table[0][1:]]
    if len(set(dates)) != len(dates):
        raise ValueError("Duplicate forecast date")
    cases = {}
    name = None
    for label, *cells in table[1:]:
        label = re.sub(r"\s*\(\d+\)$", "", label.strip())
        if label.endswith("Total Revenue"):
            name = label.removesuffix("Total Revenue").rstrip(": ")
            if name in cases:
                raise ValueError("Repeated case")
            cases[name] = {}
            label = "Total Revenue"
        if label in ("Total Revenue", "Adjusted EBITDA", "EBITDA", "% growth", "% margin"):
            if name is None:
                raise ValueError("Metric before revenue row")
            if label in cases[name]:
                raise ValueError("Repeated metric")
            cases[name][label] = dict(zip(dates, cells, strict=True))

    seen = set()

    def check(receipt):
        note = re.fullmatch(r"(?:(Company Case|SC) )?((?:2H )?\d{4}E)(?: (revenue growth|(?:(?:Adjusted )?EBITDA )?margin))?",
                            receipt["note"])
        formula = re.sub(r"\s*([()/*-])\s*", r"\1", receipt["formula"].strip())
        growth = re.fullmatch(r"\(([0-9,]+)/([0-9,]+)-1\)\*100", formula)
        operands = growth or re.fullmatch(r"([0-9,]+)/([0-9,]+)\*100", formula)
        if not note or not operands:
            return "unsupported"
        try:
            inputs = tuple(map(amount, operands.groups()))
        except ValueError:
            return "unsupported"
        case, date, role = note.groups()
        if role and (role == "revenue growth") != bool(growth):
            return "mismatch"
        if not case and len(cases) > 1:
            return "ambiguous"
        case = "Special Committee Case" if case == "SC" else case or ""
        rows = cases.get(case)
        if not rows or date not in dates:
            return "mismatch"
        metric = "% growth" if growth else "% margin"
        if growth and date.startswith("2H "):
            return "unsupported"
        base = f"{int(date[:4]) - 1}E" if growth else date
        if growth:
            numerator = "Total Revenue"
        elif role and role.endswith("EBITDA margin"):
            numerator = role.removesuffix(" margin")
        else:
            candidates = {"Adjusted EBITDA", "EBITDA"}.intersection(rows)
            if len(candidates) > 1:
                return "ambiguous"
            if not candidates:
                return "mismatch"
            numerator, = candidates
        try:
            a = amount(rows[numerator][date])
            b = amount(rows["Total Revenue"][base])
            cell = rows[metric][date]
        except (KeyError, ValueError):
            return "mismatch"
        if not b or (a, b) != inputs:
            return "mismatch"
        pct = ((Decimal(a) / b - bool(growth)) * 100).quantize(Decimal(".1"), rounding=ROUND_HALF_UP)
        expected = f"({-pct}%)" if pct < 0 else f"{pct}%"
        if cell != expected or cell != receipt["value"]:
            return "mismatch"
        key = (case, date, metric)
        if key in seen:
            return "duplicate"
        seen.add(key)
        return "explicit" if role else "formula"

    return [check(r) for r in receipts]


if __name__ == "__main__":
    for task in ("EV-DCF", "LE-DCF"):
        root = Path(sys.argv[1]) / task
        receipts = json.loads((root / "spec.json").read_text())["receipts"]
        for deck in sorted(root.glob("*.pptx")):
            results = audit(projection(deck), receipts)
            print(task, deck.name, dict(Counter(results)))
            for r, status in zip(receipts, results):
                if status not in ("explicit", "formula"):
                    print(" ", status, r["note"])
