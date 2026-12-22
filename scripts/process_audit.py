"""Compare a native process table's date and bidder columns with an analyst ledger."""


from xml.etree import ElementTree as ET
from zipfile import ZipFile


def extract_process_table(path, slide_number: int) -> list[list[str]]:
    """Read a single native table in slideN.xml, omitting phases and trailing notes."""
    with ZipFile(path) as deck:
        slide = ET.fromstring(deck.read(f"ppt/slides/slide{slide_number}.xml"))
    tables = slide.findall(".//{*}tbl")
    if len(tables) != 1:
        raise ValueError(f"Expected one process table, found {len(tables)}")

    rows = []
    for tr in tables[0].findall("{*}tr"):
        cells = tr.findall("{*}tc")
        if len(cells) < 3:
            raise ValueError("Expected date, bidder and commentary columns")
        row = []
        for cell in cells[:-1]:
            parts = []
            for node in cell.iter():
                if node.tag.endswith(("}p", "}br")):
                    parts.append("\n")
                elif node.tag.endswith("}t"):
                    parts.append(node.text or "")
            row.append("".join(parts).strip())
        row[0] = row[0].partition("\n")[0]
        rows.append(row)
    return rows


def _compact(text: str) -> str:
    return "".join(text.split())


def audit_process_table(
    rows: list[list[str]], ledger: dict[str, dict[str, str]]
) -> list[str]:
    """Expect a header row, then dates in column zero and bidder cells to the right.

    Ledger keys are dates, each mapping bidder headers to prices or statuses.
    Order is immaterial. Only whitespace may differ in labels or cell values.
    """
    if not ledger or not all(ledger.values()):
        return ["Missing ledger dates or bids"]
    if len(rows) < 2 or len(rows[0]) < 2 or any(len(r) != len(rows[0]) for r in rows):
        return ["Expected a rectangular table with dates and bidder headers"]

    dates = {_compact(row[0]): row for row in rows[1:]}
    columns = {_compact(name): i for i, name in enumerate(rows[0][1:], 1)}
    if "" in dates or len(dates) != len(rows) - 1:
        return ["Blank or duplicate date"]
    if "" in columns or len(columns) != len(rows[0]) - 1:
        return ["Blank or duplicate bidder"]
    if len(dates) != len(ledger) or dates.keys() != set(map(_compact, ledger)):
        return ["Table dates differ from ledger"]

    errors = []
    for date, bids in ledger.items():
        if len(columns) != len(bids) or columns.keys() != set(map(_compact, bids)):
            errors.append(f"{date}: bidder headers differ from ledger")
            continue
        row = dates[_compact(date)]
        for bidder, expected in bids.items():
            actual = row[columns[_compact(bidder)]]
            if _compact(actual) != _compact(expected):
                errors.append(f"{date} / {bidder}: expected {expected!r}, got {actual!r}")
    return errors
