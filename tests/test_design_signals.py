import json
import math
import zipfile
from xml.etree import ElementTree as ET

from firm_memory.excel import XN
from firm_memory.office import A, PR, R
from scripts.design_signals import book_profile, pdf_unit, sheet_unit, xlsx_units


def spans():
    return [
        dict(text="Private content", bbox=(i * 5, 1 + 15 * i, i * 5 + 20, 7 + 15 * i),
             size=10.12, font="ABCDEF+TestSans", color=0x123456, flags=16)
        for i in range(7)
    ]


def test_character_weighted_pdf_tracks_styling_without_storing_words():
    original = spans()
    original[0].update(size=21.4, flags=2, font="Heading")
    unit = pdf_unit(original, 100, 100)
    face, size, ink, grid = unit
    assert face["top|Heading|2"] == face["top|TestSans|16"] == 14
    assert size["top|21.5"] == 14
    assert ink["bottom|135"] == 14
    assert grid and max(grid.values()) == 1
    assert "Private" not in json.dumps(unit)
    masked = [dict(s, text="X" * 14) for s in original]
    assert pdf_unit(masked, 100, 100) == unit
    # White space, padding, bad coordinates and empty runs do not admit a cover.
    assert pdf_unit(original[:4] + [dict(original[0], text="   "), dict(original[1], bbox=(210, 220, 230, 240))],
                    100, 100) is None


def test_normalize_per_page_before_averaging_and_no_blank_votes():
    p1 = pdf_unit(spans(), 100, 100)
    p2 = pdf_unit([dict(s, text="a" * 1000, font="Other") for s in spans()], 100, 100)
    signal, n, used = book_profile(iter([p1, None, p2]))
    assert n == 3 and used == 2
    assert all(math.isclose(sum(c.values()), 1) for c in signal)
    assert math.isclose(sum(v for k, v in signal[0].items() if "Other" in k), .5)
    assert book_profile(iter([None])) == (None, 1, 0)


def sheet_xml(width=9):
    root = ET.Element(XN+"worksheet")
    ET.SubElement(root, XN+"sheetFormatPr", defaultRowHeight="15")
    cols = ET.SubElement(root, XN+"cols")
    ET.SubElement(cols, XN+"col", min="1", max="1", width=str(width))
    ET.SubElement(cols, XN+"col", min="2", max="3", width="80", hidden="1")
    data = ET.SubElement(root, XN+"sheetData")
    for i in range(21):
        row = ET.SubElement(data, XN+"row", r=str(i+1), hidden="true" if i == 20 else "0")
        for col in "ABCD":
            cell = ET.SubElement(row, XN+"c", r=f"{col}{i+1}", s="0" if col == "A" and i < 20 else "1")
            if col != "D":
                ET.SubElement(cell, XN+"v").text = "91.5"
    return root


def test_sheet_skips_hidden_and_style_only_cells():
    xml = sheet_xml()
    styles = [("Body", "11", "red"), ("Hidden", "40", "blue")]
    face, size, ink, dim = sheet_unit(xml, styles)
    assert face == {"Body": 20} and size == {"11": 20} and ink == {"red": 20}
    assert dim == {"15|9": 20}
    xml.find(XN+"sheetData")[0].set("hidden", "1")
    assert sheet_unit(xml, styles) is None


def test_xlsx_theme_is_scoped_and_hidden_sheets_are_never_opened(tmp_path):
    def make(name, rgb):
        path = tmp_path / name
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("xl/workbook.xml", f'<workbook xmlns="{XN[1:-1]}" xmlns:r="{R[1:-1]}"><sheets>'
                       '<sheet name="Sensitive" r:id="s"/><sheet r:id="h" state="veryHidden"/></sheets></workbook>')
            z.writestr("xl/_rels/workbook.xml.rels", f'<Relationships xmlns="{PR[1:-1]}">'
                       '<Relationship Id="s" Type="a/worksheet" Target="worksheets/s.xml"/>'
                       '<Relationship Id="h" Type="a/worksheet" Target="worksheets/secret.xml"/>'
                       '<Relationship Id="f" Type="a/styles" Target="styles.xml"/>'
                       '<Relationship Id="t" Type="a/theme" Target="theme/theme1.xml"/></Relationships>')
            z.writestr("xl/worksheets/s.xml", ET.tostring(sheet_xml()))
            z.writestr("xl/theme/theme1.xml", f'<theme xmlns="{A[1:-1]}"><clrScheme>'
                       f'<accent1><srgbClr val="{rgb}"/></accent1></clrScheme></theme>')
            z.writestr("xl/styles.xml", f'<styleSheet xmlns="{XN[1:-1]}"><fonts><font><name val="Unit"/>'
                       '<b val="0"/><sz val="10"/><color theme="4"/></font></fonts>'
                       '<fills><fill><patternFill patternType="none"/></fill></fills>'
                       '<cellXfs><xf fontId="0" fillId="0"/></cellXfs></styleSheet>')
        return book_profile(xlsx_units(path))
    red, n, used = make("r.xlsx", "AA0000")
    blue, _, _ = make("b.xlsx", "0000AA")
    assert n == used == 1 and red[2] != blue[2]
    assert red[0] == {"Unit|0": 1}
    assert "Sensitive" not in json.dumps(red) and "91.5" not in json.dumps(red)
