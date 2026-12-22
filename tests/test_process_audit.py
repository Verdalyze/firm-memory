import pytest

from scripts.process_audit import audit_process_table


LEDGER = {
    "June 2": {"Bidder A": "$41–$42", "B": "$39"},
    "June 8": {"Bidder A": "$43", "B": "Withdrew"},
}


@pytest.fixture
def rows():
    return [
        ["Date", "Bidder\nA", "B"],
        ["June 2", "$41 – $42", "$39"],
        ["June\u00a08", "$43", " Withdrew "],
    ]


def test_matches_by_label_ignoring_whitespace(rows):
    assert audit_process_table(rows, LEDGER) == []
    reordered = [[date, b, a] for date, a, b in rows]
    assert audit_process_table(reordered, LEDGER) == []


def test_swapped_headers(rows):
    rows[0][1:] = ["B", "Bidder A"]
    assert len(audit_process_table(rows, LEDGER)) == 4


def test_shifted_withdrawal(rows):
    rows[1][2], rows[2][2] = rows[2][2], rows[1][2]
    assert len(audit_process_table(rows, LEDGER)) == 2


def test_wrong_range_endpoint(rows):
    rows[1][1] = "$41–$44"
    error, = audit_process_table(rows, LEDGER)
    assert all(s in error for s in ("June 2", "Bidder A", "$41–$42", "$41–$44"))


def test_incomplete_or_ambiguous_table(rows):
    assert audit_process_table([], LEDGER)
    assert audit_process_table(rows[:-1], LEDGER)
    assert audit_process_table(rows + [rows[-1]], LEDGER)
    assert audit_process_table([row[:-1] for row in rows], LEDGER)
    rows[1].pop()
    assert audit_process_table(rows, LEDGER)


def test_extract_native_table(tmp_path):
    from zipfile import ZipFile
    from scripts.process_audit import extract_process_table

    path = tmp_path / "sample.pptx"
    with ZipFile(path, "w") as z:
        z.writestr("ppt/slides/slide2.xml", """<root><a:tbl xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
          <a:tr>
            <a:tc><a:p><a:t>Date</a:t></a:p></a:tc>
            <a:tc><a:p><a:t>Bid</a:t><a:t>der</a:t></a:p></a:tc>
            <a:tc><a:p><a:t>Notes</a:t></a:p></a:tc>
          </a:tr>
          <a:tr>
            <a:tc><a:p><a:t>June 2</a:t></a:p><a:p><a:t>Start</a:t></a:p></a:tc>
            <a:tc><a:p><a:t>$41</a:t></a:p></a:tc>
            <a:tc/>
          </a:tr>
          <a:tr>
            <a:tc><a:p><a:t>June 8</a:t><a:br/><a:t>End</a:t></a:p></a:tc>
            <a:tc><a:p><a:t>$43</a:t></a:p></a:tc>
            <a:tc/>
          </a:tr>
        </a:tbl></root>""")
    assert extract_process_table(path, 2) == [
        ["Date", "Bidder"], ["June 2", "$41"], ["June 8", "$43"]
    ]
