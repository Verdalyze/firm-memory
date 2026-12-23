from io import BytesIO
from zipfile import ZipFile

import pytest

from firm_memory.chart_integrity import check_charts
from firm_memory.excel import XN
from firm_memory.office import PR, C, P, R


def pack(parts):
    stream = BytesIO()
    with ZipFile(stream, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)
    return stream.getvalue()


def deck(tmp_path, *, scatter=False, external=False, edits=None):
    def link(kind, target, mode="Internal"):
        return (
            f'<Relationships xmlns="{PR[1:-1]}"><Relationship Id="r" Type="o/{kind}" '
            f'Target="{target}" TargetMode="{mode}"/></Relationships>'
        )

    def field(name, col, values, kind="num", start=2):
        addr = f"${col}${start}" + (f":${col}${start + len(values) - 1}" if len(values) > 1 else "")
        pts = "".join(f'<pt idx="{i}"><v>{v}</v></pt>' for i, v in enumerate(values))
        return (
            f'<{name}><{kind}Ref><f>Data!{addr}</f><{kind}Cache><ptCount val="{len(values)}"/>'
            f"{pts}</{kind}Cache></{kind}Ref></{name}>"
        )

    plot = "scatterChart" if scatter else "barChart"
    x = field("xVal", "A", [-1, 2]) if scatter else field("cat", "A", ["Q1", "Q2"], "str")
    y = field("yVal" if scatter else "val", "B", [-2, 0])
    name = field("tx", "B", ["Secret"], "str", 1)
    categories = (
        '<c r="A2"><v>-1</v></c><c r="A3"><v>2</v></c>'
        if scatter
        else '<c r="A2" t="inlineStr"><is><t>Q1</t></is></c><c r="A3" t="s"><v>0</v></c>'
    )
    sheet = f'''<worksheet xmlns="{XN[1:-1]}"><sheetData><row>{categories}
      <c r="B1" t="str"><v>Secret</v></c><c r="B2"><v>-2</v></c><c r="B3"><v>0</v></c>
      </row></sheetData></worksheet>'''
    chart = f'''<chartSpace xmlns="{C[1:-1]}" xmlns:r="{R[1:-1]}"><chart><plotArea>
      <{plot}><ser><idx val="0"/><order val="0"/>{name}{x}{y}</ser></{plot}>
      </plotArea></chart><externalData r:id="r"/></chartSpace>'''
    for before, after in (edits or {}).items():
        assert before in sheet or before in chart
        if before in sheet:
            sheet = sheet.replace(before, after)
        else:
            chart = chart.replace(before, after)
    book = pack(
        {
            "xl/workbook.xml": f'<workbook xmlns="{XN[1:-1]}" xmlns:r="{R[1:-1]}"><sheets><sheet name="Data" r:id="r"/></sheets></workbook>',
            "xl/_rels/workbook.xml.rels": link("worksheet", "s.xml").replace(
                "</Relationships>",
                '<Relationship Id="ss" Type="o/sharedStrings" Target="ss.xml"/></Relationships>',
            ),
            "xl/ss.xml": f'<sst xmlns="{XN[1:-1]}"><si><t>Q2</t></si></sst>',
            "xl/s.xml": sheet,
        }
    )
    root = f'xmlns="{P[1:-1]}" xmlns:r="{R[1:-1]}"'
    frame = f'<graphicFrame><chart xmlns="{C[1:-1]}" r:id="r"/></graphicFrame>'
    p = tmp_path / "Secret.pptx"
    p.write_bytes(
        pack(
            {
                "ppt/presentation.xml": f'<presentation {root}><sldIdLst><sldId r:id="r"/></sldIdLst></presentation>',
                "ppt/_rels/presentation.xml.rels": link("slide", "s9.xml"),
                "ppt/s9.xml": f"<sld {root}><cSld><spTree>{frame}</spTree></cSld></sld>",
                "ppt/_rels/s9.xml.rels": link("chart", "c8.xml"),
                "ppt/c8.xml": chart,
                "ppt/book.xlsx": book,
                "ppt/_rels/c8.xml.rels": link("package", "book.xlsx", "External" if external else "Internal"),
            }
        )
    )
    return p


@pytest.mark.parametrize("scatter", [True, False])
def test_clean(tmp_path, scatter):
    assert check_charts(deck(tmp_path, scatter=scatter)) == {"charts": 1, "checked": 1, "issues": []}


@pytest.mark.parametrize(
    "scatter,edits,code",
    [
        (False, {"<t>Q1": "<t>Q3"}, "category_mismatch"),
        (False, {"<v>Secret": "<v>Changed"}, "series_mismatch"),
        (False, {"<v>-2": "<v>2"}, "value_mismatch"),
        (True, {"<v>-1": "<v>1"}, "x_mismatch"),
        (True, {"<v>-2": "<v>2"}, "y_mismatch"),
    ],
)
def test_shift(tmp_path, scatter, edits, code):
    report = check_charts(deck(tmp_path, scatter=scatter, edits=edits))
    assert report["issues"] == [
        {"page": 1, "chart": 1, "series": 1, "point": 1, "severity": "error", "code": code}
    ]


@pytest.mark.parametrize(
    "opts",
    [
        {"external": True},
        {"edits": {"<v>-2": "<f>1-3</f><v>-2"}},
        {"edits": {"<t>Q1</t>": ""}},
        {"edits": {"$A$3": "$A$4"}},
        {"edits": {'idx="1"': 'idx="0"'}},
        {"edits": {"Data!": "[external]Data!"}},
    ],
)
def test_review(tmp_path, opts):
    report = check_charts(deck(tmp_path, **opts))
    assert report["issues"] and report["issues"][0]["severity"] == "review"
    assert "Secret" not in str(report)


def test_unlinked_series_does_not_suppress_scatter_checks(tmp_path):
    old = '<tx><strRef><f>Data!$B$1</f><strCache><ptCount val="1"/><pt idx="0"><v>Secret</v></pt></strCache></strRef></tx>'
    r = check_charts(deck(tmp_path, scatter=True, edits={old: "<tx><v>Literal</v></tx>", "<v>-1": "<v>1"}))
    assert [i["code"] for i in r["issues"]] == ["series_unverified", "x_mismatch"]


@pytest.mark.parametrize("scatter", [False, True])
@pytest.mark.parametrize("defaults, implicit", [
    ("", True),
    ('<showVal val="0"/>', True),
    ('<showVal val="1"/><showCatName val="0"/><showSerName val="0"/>', False),
    ('<showVal val="0"/><showCatName val="0"/><showSerName val="0"/>', False),
])
def test_point_labels_need_series_defaults_even_with_plot_defaults(tmp_path, scatter, defaults, implicit):
    labels = '<dLbls><dLbl><idx val="0"/><showVal val="1"/></dLbl>' + defaults + '</dLbls>'
    plot = '<dLbls><showVal val="0"/><showCatName val="0"/><showSerName val="0"/></dLbls>'
    path = deck(tmp_path, scatter=scatter, edits={"</ser>": labels + "</ser>" + plot})
    result = check_charts(path)
    assert result["issues"] == ([
        {"page": 1, "chart": 1, "series": 1, "severity": "review", "code": "implicit_label_defaults"}
    ] if implicit else [])
    assert result["checked"] == 1


def test_series_format_without_point_overrides(tmp_path):
    path = deck(tmp_path, edits={"</ser>": '<dLbls><showVal val="1"/></dLbls></ser>'})
    assert check_charts(path)["issues"] == []


def test_invalid_and_unlinked_labels(tmp_path):
    labels = '<dLbls><dLbl><idx val="2"/></dLbl><dLbl><idx val="0"/><tx><rich/></tx></dLbl></dLbls>'
    r = check_charts(deck(tmp_path, edits={"</ser>": labels + "</ser>"}))
    assert [i["code"] for i in r["issues"]] == ["implicit_label_defaults", "label_out_of_range", "custom_label"]


def test_label_reference(tmp_path):
    labels = '<dLbls><dLbl><idx val="0"/><tx><strRef><f>Data!$A$2</f><strCache><ptCount val="1"/><pt idx="0"><v>Q9</v></pt></strCache></strRef></tx></dLbl></dLbls>'
    r = check_charts(deck(tmp_path, edits={"</ser>": labels + "</ser>"}))
    assert r["issues"] == [
        {"page": 1, "chart": 1, "series": 1, "severity": "review", "code": "implicit_label_defaults"},
        {"page": 1, "chart": 1, "series": 1, "point": 1, "severity": "error", "code": "label_mismatch"}
    ]


def test_missing_point_does_not_hide_other_negative_mismatch(tmp_path):
    r = check_charts(deck(tmp_path, edits={"<v>-2": "<v>2", '<pt idx="1"><v>0</v></pt>': ""}))
    assert {i["code"] for i in r["issues"]} == {"value_unverified", "value_mismatch"}


def test_hidden_frames_slides_and_document_order(tmp_path):
    p = deck(tmp_path, edits={"<v>-2": "<v>2"})
    with ZipFile(p) as z:
        parts = {k: z.read(k) for k in z.namelist()}
    parts["ppt/hidden.xml"] = parts["ppt/s9.xml"].replace(b"<sld ", b'<sld show="0" ')
    parts["ppt/presentation.xml"] = parts["ppt/presentation.xml"].replace(
        b"<sldIdLst>", b'<sldIdLst><sldId r:id="h"/>'
    )
    parts["ppt/_rels/presentation.xml.rels"] = parts["ppt/_rels/presentation.xml.rels"].replace(
        b"</Relationships>", b'<Relationship Id="h" Type="o/slide" Target="hidden.xml"/></Relationships>'
    )
    parts["ppt/s9.xml"] = parts["ppt/s9.xml"].replace(
        b"<spTree>",
        b'<spTree><graphicFrame><nvGraphicFramePr><cNvPr hidden="1"/></nvGraphicFramePr><chart xmlns="'
        + C[1:-1].encode()
        + b'" r:id="r"/></graphicFrame>',
    )
    p.write_bytes(pack(parts))
    r = check_charts(p)
    assert r["charts"] == 1 and r["issues"][0]["page"] == 2


def test_invalid_file_no_path_disclosure(tmp_path):
    assert check_charts(tmp_path / "private.pptx") == {
        "charts": 0,
        "checked": 0,
        "issues": [{"chart": 0, "page": None, "code": "deck_unverified", "severity": "review"}],
    }


def test_same_cache_shifted_sources(tmp_path):
    r = check_charts(deck(tmp_path, edits={"$B$2:$B$3": "$B$3:$B$4", 'r="B3"': 'r="B4"', 'r="B2"': 'r="B3"'}))
    assert [i["code"] for i in r["issues"]] == ["shifted_ranges"]


def test_multiple_cell_values(tmp_path):
    r = check_charts(deck(tmp_path, edits={"<v>-2</v>": "<v>-2</v><v>2</v>"}))
    assert r["checked"] == 0 and r["issues"][0]["code"] == "value_unverified"


def test_unknown_chart_and_non_native_review(tmp_path):
    p = deck(tmp_path)
    with ZipFile(p) as z:
        parts = {k: z.read(k) for k in z.namelist()}
    parts["ppt/s9.xml"] = parts["ppt/s9.xml"].replace(C[1:-1].encode(), b"http://example/chartEx")
    p.write_bytes(pack(parts))
    assert check_charts(p)["issues"][0]["code"] == "unsupported_chart"
    p = p.rename(p.with_suffix(".docx"))
    assert check_charts(p) == {
        "charts": 0, "checked": 0, "issues": [{"page": None, "chart": 0, "code": "deck_unverified", "severity": "review"}]
    }


@pytest.mark.parametrize("raw", ["1e-9000", "NaN", "-Infinity", "1e9999999999", "0_0"])
def test_invalid_number_never_matches_zero(tmp_path, raw):
    r = check_charts(deck(tmp_path, edits={'<c r="B3"><v>0</v>': f'<c r="B3"><v>{raw}</v>'}))
    assert r["checked"] == 0 and r["issues"][0]["code"] == "value_unverified"


@pytest.mark.parametrize("raw", ["NaN", "-INF", "+Infinity", "1e9999999999"])
@pytest.mark.parametrize("literal", [True, False])
def test_nonfinite_chart_point_blocks_even_without_a_workbook(tmp_path, raw, literal):
    edits = {'<pt idx="1"><v>0</v>': f'<pt idx="1"><v>{raw}</v>'}
    if literal:
        edits.update({
            "<numRef><f>Data!$B$2:$B$3</f><numCache>": "<numLit>",
            "</numCache></numRef>": "</numLit>",
            '<externalData r:id="r"/>': '',
        })
    report = check_charts(deck(tmp_path, edits=edits))
    assert report["checked"] == 0
    assert [i for i in report["issues"] if i["severity"] == "error"] == [
        {"page": 1, "chart": 1, "series": 1, "point": 2, "code": "nonfinite_chart_point", "severity": "error"}
    ]


def test_blank_point_and_text_category_are_not_nonfinite_numbers(tmp_path):
    report = check_charts(deck(tmp_path, edits={
        '<pt idx="1"><v>0</v></pt>': '',
        '<pt idx="0"><v>Q1</v></pt>': '<pt idx="0"><v>NaN</v></pt>',
        '<t>Q1</t>': '<t>NaN</t>',
    }))
    assert [i["code"] for i in report["issues"]] == ["value_unverified"]


@pytest.mark.parametrize("long_first,blank_mode,warning", [
    (True, "", True), (True, "zero", True), (True, "gap", False),
    (False, "", True), (False, "gap", True), (False, "span", True),
])
def test_ragged_scatter_export_depends_on_series_order_and_blank_mode(tmp_path, long_first, blank_mode, warning):
    p = deck(tmp_path, scatter=True)
    with ZipFile(p) as z:
        parts = {k: z.read(k) for k in z.namelist()}
    chart = parts["ppt/c8.xml"].decode()
    full = chart[chart.index("<ser>"):chart.index("</ser>") + 6]
    short = full.replace('<ptCount val="2"/>', '<ptCount val="1"/>')
    for col, value in [("A", "2"), ("B", "0")]:
        short = short.replace(f"${col}$2:${col}$3", f"${col}$2")
        short = short.replace(f'<pt idx="1"><v>{value}</v></pt>', '')
    first, second = (full, short) if long_first else (short, full)
    second = second.replace('<idx val="0"/><order val="0"/>', '<idx val="1"/><order val="1"/>')
    chart = chart.replace(full, first + second)
    if blank_mode:
        chart = chart.replace("</chart>", f'<dispBlanksAs val="{blank_mode}"/></chart>')
    parts["ppt/c8.xml"] = chart.encode()
    p.write_bytes(pack(parts))
    result = check_charts(p)
    assert [x["code"] for x in result["issues"]] == (["scatter_series_lengths"] if warning else [])
    assert result["checked"] == 1


@pytest.mark.parametrize("present,deleted", [(True, False), (False, True), (False, False)])
def test_preflight_reconciles_custom_chart_text_without_leaking_it(tmp_path, monkeypatch, present, deleted):
    from firm_memory import render_check
    from firm_memory.preflight import preflight
    from firm_memory.office import A

    label = (
        f'<dLbls><dLbl><idx val="0"/><delete val="{int(deleted)}"/>'
        f'<tx><rich xmlns:a="{A[1:-1]}"><a:p><a:r><a:t>Secr</a:t></a:r>'
        '<a:r><a:t>et 13.3x</a:t></a:r></a:p></rich></tx></dLbl>'
        '<showVal val="0"/><showSerName val="0"/><showCatName val="0"/></dLbls>'
    )
    p = deck(tmp_path, edits={"</ser>": label + "</ser>"})
    pdf = p.with_suffix(".pdf")
    pdf.write_bytes(b"%PDF-1.6\n")
    value = "Secret 13.3x" if present else "Other"
    xml = f'<doc><page width="100" height="70"><word xMin="0" xMax="30" yMin="4" yMax="12">{value}</word></page></doc>'
    monkeypatch.setattr(render_check, "_run", lambda tool, *args: {
        "pdftotext": xml.encode(), "pdftoppm": b"P5\n2 1\n255\n\x00\xff",
        "pdffonts": b"name  type\n----  ----\nArial  TrueType",
    }[tool])
    result = preflight(pdf, p)
    found = [r for r in result["issues"] if r["code"] == "chart_label_difference"]
    assert found == ([] if present or deleted else [
        {"page": 1, "code": "chart_label_difference", "severity": "review", "count": 3}])
    assert "Secret" not in str(result) and "13.3" not in str(result)


@pytest.mark.parametrize("extension", [False, True])
def test_chart_choice_and_fallback_count_once(tmp_path, extension):
    p = deck(tmp_path, edits={"<v>-2": "<v>2"})
    with ZipFile(p) as z:
        parts = {k: z.read(k) for k in z.namelist()}
    slide = parts["ppt/s9.xml"]
    frame = slide.split(b"<spTree>")[1].split(b"</spTree>")[0]
    choice = frame.replace(b"<chart ", b"<chartEx ") if extension else frame
    wrapped = (
        b'<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
        b'<mc:Choice Requires="r">'
        + choice
        + b"</mc:Choice><mc:Fallback>"
        + frame
        + b"</mc:Fallback></mc:AlternateContent>"
    )
    parts["ppt/s9.xml"] = slide.replace(frame, wrapped)
    p.write_bytes(pack(parts))
    assert check_charts(p) == {
        "charts": 1,
        "checked": 0,
        "issues": [{"page": 1, "chart": 1, "severity": "review", "code": "unsupported_chart"}],
    }


def test_unverified_range_labels(tmp_path):
    ext = """<extLst><ext uri="range"><c15:datalabelsRange
       xmlns:c15="http://schemas.microsoft.com/office/drawing/2012/chart">
       <c15:f>Data!A2:A3</c15:f><c15:dlblRangeCache><ptCount val="2"/>
       <pt idx="0"><v>Q9</v></pt><pt idx="1"><v>Q2</v></pt></c15:dlblRangeCache>
       </c15:datalabelsRange></ext></extLst>"""
    r = check_charts(deck(tmp_path, edits={"</ser>": ext + "</ser>"}))
    assert r["checked"] == 0 and r["issues"] == [
        {"page": 1, "chart": 1, "series": 1, "severity": "review", "code": "label_unverified"}
    ]
