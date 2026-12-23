"""Stress controls for the optional V01–V04 display checks."""

import zipfile
from xml.etree import ElementTree as ET

import pytest

from firm_memory.excel import XN
from firm_memory.office import PR, R
from scripts.design_signals import pdf_units, xlsx_units


def test_zero_opacity_and_unpainted_spans_do_not_vote_in_visible_mode(tmp_path):
    pdf = pytest.importorskip("pymupdf")
    path = tmp_path / "layered.pdf"
    with pdf.open() as doc:
        page = doc.new_page(width=380, height=280)
        for i in range(6):
            page.insert_text((16, 24 + 25*i), "Visible label", fontname="cour")
        page.insert_text((16, 205), "Transparent label", fontname="helv", fill_opacity=0)
        page.insert_text((16, 230), "Searchable label", fontname="tiro", render_mode=3)
        doc.save(path)
    old, = pdf_units(path, "report")
    visible, = pdf_units(path, "report", painted=True)
    assert old[0].total() > visible[0].total() == 72
    assert all("Courier" in key for key in visible[0])


@pytest.mark.parametrize("angle,band", [(0, "middle"), (90, "top"), (180, "middle"), (270, "bottom")])
def test_rotation_uses_visible_axes_while_preserving_frozen_control(tmp_path, angle, band):
    pdf = pytest.importorskip("pymupdf")
    path = tmp_path / "rotated.pdf"
    with pdf.open() as doc:
        page = doc.new_page(width=500, height=290)
        for i in range(6):
            page.insert_text((5, 85 + 18*i), "Visible label", fontsize=7)
        page.set_rotation(angle)
        doc.save(path)
    native, = pdf_units(path, "report")
    view, = pdf_units(path, "report", orient=True)
    assert {k.split("|")[0] for k in native[0]} == {"middle"}
    assert {k.split("|")[0] for k in view[0]} == {band}
    assert (native[3] == view[3]) == (angle == 0)


def workbook(tmp_path):
    path = tmp_path / "display.xlsx"
    sheet = ET.Element(XN + "worksheet")
    ET.SubElement(sheet, XN + "sheetFormatPr", zeroHeight="1")
    data = ET.SubElement(sheet, XN + "sheetData")
    for i in range(25):
        row = ET.SubElement(data, XN + "row", r=str(i+1))
        if i != 21:
            row.set("hidden", "0")
        if i == 20:
            row.set("ht", "0.00")
        cell = ET.SubElement(row, XN + "c", r=f"A{i+1}", s=str(i % 3))
        if i == 22:
            cell.set("t", "inlineStr")
            ET.SubElement(ET.SubElement(cell, XN + "is"), XN + "t").text = "  "
        else:
            cell.set("t", "s")
            ET.SubElement(cell, XN+"v").text = "1" if i >= 23 else "0"
    ns = XN[1:-1]
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook xmlns="{ns}" xmlns:r="{R[1:-1]}">'
                   '<sheets><sheet r:id="s"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", f'<Relationships xmlns="{PR[1:-1]}">'
                   '<Relationship Id="s" Type="a/worksheet" Target="worksheets/s.xml"/>'
                   '<Relationship Id="f" Type="a/styles" Target="styles.xml"/>'
                   '<Relationship Id="t" Type="a/sharedStrings" Target="sharedStrings.xml"/></Relationships>')
        z.writestr("xl/worksheets/s.xml", ET.tostring(sheet))
        z.writestr("xl/sharedStrings.xml", f'<sst xmlns="{ns}"><si><t>visible</t></si>'
                   '<si><r><t> </t></r><rPh><t>phonetic</t></rPh></si></sst>')
        z.writestr("xl/styles.xml", f'<styleSheet xmlns="{ns}"><fonts>'
                   '<font><color rgb="0066aa99"/></font><font><color rgb="FF66AA99"/></font>'
                   '<font><color indexed="0"/></font></fonts>'
                   '<fills><fill><patternFill patternType="none"/></fill></fills>'
                   '<cellXfs><xf fontId="0"/><xf fontId="1"/><xf fontId="2"/></cellXfs>'
                   '<colors><indexedColors><rgbColor rgb="FF66AA99"/></indexedColors></colors></styleSheet>')
    return path


def test_excel_no_votes_for_whitespace_or_zero_height_rows(tmp_path):
    path = workbook(tmp_path)
    old, = xlsx_units(path)
    visible, = xlsx_units(path, content=True)
    assert old[0].total() == 25
    assert visible[0].total() == 20
    assert len(visible[2]) == 3


def test_excel_palette_and_rgb_encoding_match_for_same_ink(tmp_path):
    path = workbook(tmp_path)
    resolved, = xlsx_units(path, palette=True)
    assert len(resolved[2]) == 1
    assert resolved[2].total() == 25
    assert "66AA99" in next(iter(resolved[2]))
