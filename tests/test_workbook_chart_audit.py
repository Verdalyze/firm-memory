from io import BytesIO
from zipfile import ZipFile

import pytest

from firm_memory.excel import XN
from firm_memory.office import C, R, PR
from scripts.workbook_chart_audit import audit, references, extract


def workbook(ref="('A, B''s'!$A$1:$B$1,Data!C3:C4)", pts=((0, 0), (1, 1), (2, 2)),
             extra='', mode='Internal', cell=2, count=4):
    f = BytesIO()
    with ZipFile(f, 'w') as z:
        def rels(path, *items):
            z.writestr(path, f'<Relationships xmlns="{PR[1:-1]}">' + ''.join(
                f'<Relationship Type="x/{kind}" Target="{dest}" TargetMode="{m}" Id="r{i}"/>'
                for i, (kind, dest, m) in enumerate(items)) + '</Relationships>')
        z.writestr('xl/workbook.xml', f'''<workbook xmlns="{XN[1:-1]}" xmlns:r="{R[1:-1]}">
          <sheets><sheet name="A, B's" r:id="r0"/><sheet name="Data" r:id="r1"/></sheets></workbook>''')
        rels('xl/_rels/workbook.xml.rels', ('worksheet','a.xml','Internal'), ('worksheet','b.xml','Internal'))
        z.writestr('xl/a.xml', f'''<worksheet xmlns="{XN[1:-1]}" xmlns:r="{R[1:-1]}">
          <sheetData><row><c r="A1"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row></sheetData>
          <drawing r:id="r0"/></worksheet>''')
        z.writestr('xl/b.xml', f'''<worksheet xmlns="{XN[1:-1]}"><sheetData><row>
          <c r="C3"><f>1+1</f><v>{cell}</v></c></row></sheetData></worksheet>''')
        rels('xl/_rels/a.xml.rels', ('drawing','d.xml','Internal'))
        z.writestr('xl/d.xml', f'<root xmlns:r="{R[1:-1]}"><chart xmlns="{C[1:-1]}" r:id="r0"/></root>')
        rels('xl/_rels/d.xml.rels', ('chart','x.xml',mode))
        cache = ''.join(f'<pt idx="{i}"><v>{v}</v></pt>' for i,v in pts)
        z.writestr('xl/x.xml', f'''<chartSpace xmlns="{C[1:-1]}"><chart><plotArea>
          <barChart><ser><idx val="3"/><order val="1"/><val><numRef><f>{ref}</f>
          <numCache><ptCount val="{count}"/>{cache}</numCache></numRef></val></ser>
          <axId val="11"/><axId val="12"/></barChart>{extra}
          <catAx><axId val="11"/><axPos val="b"/></catAx><valAx><axId val="12"/><axPos val="l"/></valAx></plotArea></chart></chartSpace>''')
    return f


def test_sparse_cache_and_typed_cells():
    chart, = extract(workbook())
    series, = chart.plots[0].series
    assert (series.index, series.order) == (3, 1)
    assert series.points == ('matched', 'non_numeric', 'matched', 'blank')
    assert audit(workbook(cell=3))['mismatch'] == 1  # use stored value, never recalculate
    counts = audit(workbook(pts=((2,2),(3,0))))
    assert counts['missing_cache'] == counts['missing_cell'] == 1
    assert counts['matched'] == 1


def test_combo_axes_and_literals():
    line = '''<lineChart><ser><idx val="0"/><order val="0"/><val><numLit>
        <ptCount val="1"/><pt idx="0"><v>0</v></pt></numLit></val></ser>
        <axId val="21"/><axId val="22"/></lineChart><valAx><axId val="22"/><axPos val="r"/></valAx>'''
    chart, = extract(workbook(extra=line))
    assert [(p.kind,p.axes) for p in chart.plots] == [('barChart',(11,12)),('lineChart',(21,22))]
    assert chart.axes[22] == ('valAx','r')
    assert audit(workbook(extra=line))['literal_series'] == 1
    assert audit(workbook(extra=line))['combinations'] == 1


@pytest.mark.parametrize('ref', ["'[book.xlsx]Data'!A1", 'SUM(Data!A1)', 'Data!A1:B2',
                                 'Data!XFE1', 'Data!A1:A1048576', 'Data!A0', 'Data!A1,'])
def test_reject_unsupported(ref):
    assert audit(workbook(ref=ref))['unsupported'] == 1


def test_order_and_escaping():
    assert references("('A, B''s'!$B$1,Data!Z1:AA1)") == [("A, B's",'B1'),('Data','Z1'),('Data','AA1')]


@pytest.mark.parametrize('pts', [((1,1),(1,1)), ((2,'nan'),), ((0,'x'),), ((4,3),), ((-1,2),)])
def test_bad_cache_is_not_a_match(pts):
    result = audit(workbook(pts=pts))
    assert result['invalid_cache'] == 1 and not result['matched']


def test_external_target_is_never_read():
    assert not audit(workbook(mode='External'))['charts']


def test_counts_only_and_bad_width():
    result = audit(workbook(count=3))
    assert result['invalid_cache'] == 1
    assert all(isinstance(v,int) for v in result.values())
    assert "Data" not in str(result)


def test_same_kind_combo_is_multi_plot_only_and_multiple_series_are_kept():
    extra = '''<barChart><ser><idx val="1"/></ser><ser><idx val="2"/></ser>
               <axId val="22"/></barChart>'''
    counts = audit(workbook(extra=extra))
    assert counts['series'] == 3
    assert counts['multi_plot'] == 1 and counts['combinations'] == 0
    assert counts['multi_series_plots'] == 1
    assert counts['unresolved_axes'] == 1


def test_lexically_invalid_number_cannot_become_a_match():
    assert audit(workbook(pts=((2,'0_2'),)))['invalid_cache'] == 1


def test_stored_formula_tolerance():
    assert audit(workbook(cell=2.000000001))['matched'] == 2
    assert audit(workbook(cell=2.0000001))['mismatch'] == 1


def test_duplicate_external_relationship_is_ambiguous():
    original = workbook()
    clone = BytesIO()
    with ZipFile(original) as src, ZipFile(clone, 'w') as dest:
        for part in src.namelist():
            data = src.read(part)
            if part == 'xl/_rels/d.xml.rels':
                data = data.replace(b'</Relationships>', b'<Relationship Id="r0" TargetMode="External" '
                                    b'Target="x.xml" Type="x/chart"/></Relationships>')
            dest.writestr(part, data)
    assert audit(clone)['charts'] == 0


def test_cli_does_not_print_private_paths_or_xml(tmp_path, capsys):
    from scripts.workbook_chart_audit import main

    missing = tmp_path / 'confidential.xlsx'
    invalid = tmp_path / 'book.xlsx'
    invalid.write_bytes(workbook(extra='<valAx><axId val="private"/></valAx>').getvalue())
    assert main([str(missing), str(invalid)]) == 1
    captured = capsys.readouterr()
    assert captured.out.strip() == '[{"failed": 1}, {"failed": 1}]'
    assert captured.err == ''
