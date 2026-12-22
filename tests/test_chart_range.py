from zipfile import ZipFile

import pytest

from firm_memory.chart_range import read_range
from firm_memory.excel import R, XN


def _book(tmp_path, *, state="visible", extra="", row="", value='<c r="C3"><v>0.75</v></c>', prior=""):
    path = tmp_path / "data.xlsx"
    with ZipFile(path, "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook xmlns="{XN[1:-1]}" xmlns:r="{R[1:-1]}"><sheets>'
                   f'<sheet name="Inputs" state="{state}" r:id="one"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<Relationships>'
                   '<Relationship Id="one" Type="worksheet" Target="/xl/sheet.xml"/>'
                   '<Relationship Id="two" Type="sharedStrings" Target="strings.xml"/></Relationships>')
        z.writestr("xl/strings.xml", f'<sst xmlns="{XN[1:-1]}"><si><t>Unused</t></si>'
                   '<si><r><t>Sa</t></r><r><t>les</t></r></si></sst>')
        z.writestr("xl/sheet.xml", f'<worksheet xmlns="{XN[1:-1]}">{extra}<sheetData>{prior}'
                   '<row r="2"><c r="A2"><f>4</f><v>4</v></c><c r="C2" t="s"><v>1</v></c>'
                   '<c r="B2" t="inlineStr"><is><t>Year</t></is></c></row>'
                   f'<row r="3" {row}><c r="B3"><v>2025</v></c>{value}</row></sheetData></worksheet>')
    return path


def test_reads_only_selected_literals_in_cell_order(tmp_path):
    path = _book(tmp_path, extra='<cols><col min="1" max="1" hidden="1"/></cols>')
    assert read_range(path, "Inputs", "B2:C3") == [["Year", "Sales"], ["2025", "0.75"]]


@pytest.mark.parametrize("address", ["B2", "$B$2:C3", "B2:C3,D4", "Inputs!B2:C3", "C3:B2", "B0:C3",
                                     "B2:XFE2", "A1048577:B1048577", "A1:K10000", "B2:C4", None])
def test_rejects_invalid_or_incomplete_range(tmp_path, address):
    with pytest.raises(ValueError):
        read_range(_book(tmp_path), "Inputs", address)


@pytest.mark.parametrize("kwargs", [
    {"state": "hidden"}, {"state": "veryHidden"}, {"row": 'hidden="true"'}, {"row": 'ht="0"'},
    {"extra": '<cols><col min="3" max="8" hidden="1"/></cols>'},
    {"extra": '<cols><col min="2" max="3" width="0"/></cols>'},
    {"value": '<c r="C3"><f>B3/2</f><v>100</v></c>'},
    {"prior": '<row r="1"><c r="C1"><f t="array" ref="C1:C3">A1:A3</f></c></row>'},
    {"value": '<c r="C3" t="e"><v>#REF!</v></c>'}, {"value": '<c r="C3"><v>NaN</v></c>'},
    {"value": '<c r="C3" t="s"><v>-1</v></c>'}, {"value": '<c r="C3"/>'},
    {"value": '<c r="C3"><v>1</v></c><c r="C3"><v>2</v></c>'},
])
def test_refuses_hidden_computed_and_invalid_cells(tmp_path, kwargs):
    with pytest.raises(ValueError):
        read_range(_book(tmp_path, **kwargs), "Inputs", "B2:C3")


def test_preserves_raw_values_and_does_not_evaluate_string_content(tmp_path):
    value = '<c r="C3" t="inlineStr"><is><t>=A1</t></is></c>'
    assert read_range(_book(tmp_path, value=value), "Inputs", "C3:C3") == [["=A1"]]
    assert read_range(_book(tmp_path), "Inputs", "C3:C3") == [["0.75"]]


def test_enforces_existing_member_size_cap(tmp_path, monkeypatch):
    monkeypatch.setattr("firm_memory.office.MAX_MEMBER", 10)
    with pytest.raises(ValueError, match="member too large"):
        read_range(_book(tmp_path), "Inputs", "B2:C3")


def test_expansion_cap(tmp_path, monkeypatch):
    monkeypatch.setattr("firm_memory.chart_range.MAX_CHARS", 4)
    with pytest.raises(ValueError, match="oversized"):
        read_range(_book(tmp_path), "Inputs", "B2:C3")


@pytest.mark.parametrize("ref", ["B3:C3", "C3:D3", "A1:D4", "D4:A1"])
def test_rejects_merged_selection_even_when_covered_cells_store_values(tmp_path, ref):
    path = _book(tmp_path, extra=f'<mergeCells><mergeCell ref="{ref}"/></mergeCells>')
    with pytest.raises(ValueError):
        read_range(path, "Inputs", "B2:C3")


def test_accepts_neighboring_merges_and_formulas(tmp_path):
    path = _book(tmp_path, extra='<mergeCells><mergeCell ref="D2:F4"/></mergeCells>',
                 prior='<row r="1"><c r="A1"><f t="array" ref="A1:A5">1</f></c></row>')
    assert read_range(path, "Inputs", "B2:C3")[1][1] == "0.75"


@pytest.mark.parametrize("value", [
    '<c r="C3"><v>0.75</v><v>0.25</v></c>',
    '<c r="C3" t="inlineStr"><is><t>0.75</t></is><is><t>0.25</t></is></c>',
    '<c r="C3" t="inlineStr"><is><t>0.75</t></is><v>0.25</v></c>',
])
def test_rejects_multiple_payloads_in_one_cell(tmp_path, value):
    with pytest.raises(ValueError):
        read_range(_book(tmp_path, value=value), "Inputs", "B2:C3")
