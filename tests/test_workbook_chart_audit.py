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


def labeled(extra='', cells='', change=lambda s: s):
    source = workbook(extra=extra)
    result = BytesIO()
    with ZipFile(source) as src, ZipFile(result, 'w') as dst:
        for part in src.namelist():
            xml = src.read(part).decode()
            if part == 'xl/_rels/workbook.xml.rels':
                xml = xml.replace('</Relationships>', '<Relationship Id="strings" Type="x/sharedStrings" '
                                  'Target="sharedStrings.xml"/></Relationships>')
            elif part == 'xl/b.xml':
                xml = xml.replace('</row>', f'''<c r="A1" t="s"><v>0</v></c>
                    <c r="A2" t="inlineStr"><is><t>Mar</t></is></c>
                    <c r="A3" t="str"><f>TEXT()</f><v>June</v></c>{cells}</row>''')
            elif part == 'xl/x.xml':
                xml = xml.replace('</catAx>', '<crossAx val="12"/></catAx>')
                xml = xml.replace('</valAx>', '<crossAx val="11"/></valAx>')
                xml = xml.replace('<val>', '''<cat><strRef><f>Data!A1:A4</f><strCache>
                    <ptCount val="4"/><pt idx="2"><v>June</v></pt><pt idx="0"><v>Sep</v></pt>
                    <pt idx="1"><v>Mar</v></pt></strCache></strRef></cat><val>''', 1)
                xml = change(xml)
            dst.writestr(part, xml)
        dst.writestr('xl/sharedStrings.xml', f'<sst xmlns="{XN[1:-1]}"><si><t>Sep</t></si></sst>')
    return result


def test_opt_in_checks_category_cache_by_position_and_never_outputs_text():
    assert audit(labeled()) == audit(workbook())
    result = audit(labeled(), labels=True)
    assert result['label_matched'] == 3 and result['label_blank'] == 1
    assert result['axis_pairs'] == 1 and 'June' not in str(result)
    swap = lambda x: x.replace('Sep', 'tmp').replace('Mar', 'Sep').replace('tmp', 'Mar')
    result = audit(labeled(change=swap), labels=True)
    assert result['label_mismatch'] == 2 and result['matched'] == 2


@pytest.mark.parametrize('cell,flag', [
    ('<c r="A4" s="3"><v>46111</v></c>', 'label_unsupported'),
    ('<c r="A4" t="d"><v>2026-09-30</v></c>', 'label_unsupported'),
    ('<c r="A4" t="str"><f>TEXT()</f></c>', 'label_unsupported'),
    ('<c r="A4" t="s"><v>0</v></c>', 'label_missing_cache'),
    ('<c r="A4" t="s"><v>-1</v></c>', 'label_unsupported'),
    ('<c r="A4" t="s"><v>1</v></c>', 'label_unsupported'),
])
def test_absent_label_is_not_a_date_or_an_uncached_formula(cell, flag):
    assert audit(labeled(cells=cell), labels=True)[flag] == 1


def test_damaged_category_reference_is_not_verified():
    assert audit(labeled(change=lambda x: x.replace('A1:A4','A1:A3')), labels=True)['invalid_labels']
    assert audit(labeled(change=lambda x: x.replace('idx="1"', 'idx="2"')), labels=True)['invalid_labels']


def test_broken_or_duplicate_axes_are_ambiguous():
    assert audit(labeled(change=lambda x: x.replace('crossAx val="11"', 'crossAx val="99"')),
                 labels=True)['axis_ambiguous'] == 1
    assert audit(labeled(extra='<valAx><axId val="12"/></valAx>'), labels=True)['axis_ambiguous'] == 1


def test_inheritance_is_only_a_candidate_with_an_unambiguous_axis_and_width():
    def duplicate(x):
        values = x[x.index('<val>'):x.index('</val>')+6]
        return x.replace('</ser>', '</ser><ser>'+values+'</ser>')
    clean = '<c r="A4" t="str"><v>Dec</v></c>'
    def complete(x):
        return x.replace('</strCache>', '<pt idx="3"><v>Dec</v></pt></strCache>')
    result = audit(labeled(cells=clean, change=lambda x: duplicate(complete(x))), labels=True)
    assert result['inheritance_candidate'] == 1 and result['label_matched'] == 4
    shifted = lambda x: duplicate(complete(x)).replace('crossAx val="12"', 'crossAx val="77"')
    assert audit(labeled(cells=clean, change=shifted), labels=True)['ambiguous_group'] == 1


def test_assignment_width_does_not_change_text_verification():
    def narrower(x):
        return x.replace('C3:C4', 'C3').replace('<numCache><ptCount val="4"', '<numCache><ptCount val="3"')
    result = audit(labeled(change=narrower), labels=True)
    assert result['label_matched'] == 3 and result['label_width_mismatch'] == 1


def test_conflicting_verified_providers_on_same_axis_prevent_inference():
    def insert(x):
        x = x.replace('</strCache>', '<pt idx="3"><v>Dec</v></pt></strCache>')
        ser = x[x.index('<ser>'):x.index('</ser>')+6]
        other = ser.replace('Data!A1:A4', '(Data!A2,Data!A1,Data!A3:A4)').replace(
            'Sep', 'tmp').replace('Mar', 'Sep').replace('tmp', 'Mar')
        absent = '<ser>' + ser[ser.index('<val>'):]
        return x.replace(ser, ser + other + absent)
    result = audit(labeled(cells='<c r="A4" t="str"><v>Dec</v></c>', change=insert), labels=True)
    assert result['label_matched'] == 8
    assert result['ambiguous_group'] == 1 and not result['inheritance_candidate']


@pytest.mark.parametrize(('cached', 'flag'), [(' Dec  ', 'label_padding'), ('\tDec', 'label_mismatch'),
                                               ('D ec', 'label_mismatch'), ('Dec\u00a0', 'label_mismatch')])
def test_ascii_padding_is_separate_but_never_a_verified_provider(cached, flag):
    def insert(x):
        values = x[x.index('<val>'):x.index('</val>')+6]
        x = x.replace('</ser>', '</ser><ser>'+values+'</ser>')
        return x.replace('</strCache>', f'<pt idx="3"><v>{cached}</v></pt></strCache>')
    result = audit(labeled(cells='<c r="A4" t="str"><v>Dec</v></c>', change=insert), labels=True)
    assert result[flag] == 1 and result['label_matched'] == 3
    assert result['ambiguous_group'] == 1 and not result['inheritance_candidate']


def framed(*, frame='0', group='0', mode='Internal', cell=2, host='visible', kind='n'):
    raw = workbook(mode=mode, cell=cell)
    out = BytesIO()
    with ZipFile(raw) as src, ZipFile(out, 'w') as dst:
        for name in src.namelist():
            data = src.read(name)
            if name == 'xl/workbook.xml':
                data = data.replace(b'<sheet name=', f'<sheet state="{host}" name='.encode(), 1)
            if name == 'xl/b.xml':
                data = data.replace(b'<c r="C3"', f'<c t="{kind}" r="C3"'.encode())
            if name == 'xl/d.xml':
                data = f'''<wsDr xmlns="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
                    xmlns:r="{R[1:-1]}"><twoCellAnchor><grpSp>
                    <nvGrpSpPr><cNvPr hidden="{group}"/></nvGrpSpPr>
                    <sp><nvSpPr><cNvPr hidden="1"/></nvSpPr></sp>
                    <graphicFrame><nvGraphicFramePr><cNvPr hidden="{frame}"/></nvGraphicFramePr>
                    <chart xmlns="{C[1:-1]}" r:id="r0"/></graphicFrame>
                    </grpSp></twoCellAnchor></wsDr>'''
            dst.writestr(name, data)
    return out


@pytest.mark.parametrize(('frame', 'group'), [('true','0'), ('0','1'), ('1','1')])
def test_visibility_skips_explicitly_hidden_frames_or_groups_only_when_requested(frame, group):
    book = framed(frame=frame, group=group)
    assert audit(book) == audit(workbook())
    result = audit(book, visibility=True, labels=True)
    assert result['hidden_charts'] == 1 and not result['charts'] and not result['formula_positions']


def test_hidden_sibling_is_irrelevant_and_stale_formula_counts_as_stored_only():
    result = audit(framed(cell=3), visibility=True)
    assert result['charts'] == 1 and not result['hidden_charts']
    assert result['formula_positions'] == result['cached_formula_positions'] == 1
    assert result['mismatch'] == 1
    missing = audit(framed(cell=''), visibility=True)
    assert missing['uncached_formula'] == missing['formula_positions'] == 1
    assert not missing['cached_formula_positions']


def test_visibility_respects_external_mode_and_unverified_chart_cache():
    assert not audit(framed(frame='1', mode='External'), visibility=True)
    bad = audit(workbook(count=3), visibility=True)
    assert bad['invalid_cache'] == bad['formula_positions'] == 1
    assert 'formula_positions' not in audit(workbook())


def test_visibility_cli_aggregates_only(tmp_path, capsys):
    from scripts.workbook_chart_audit import main
    path = tmp_path / 'sensitive.xlsx'
    path.write_bytes(framed(frame='1').getvalue())
    assert main(['--visibility', str(path)]) == 0
    assert capsys.readouterr().out.strip() == '[{"hidden_charts": 1}]'


@pytest.mark.parametrize('state', ['hidden', 'veryHidden'])
def test_hidden_host_is_counted_once_even_if_chart_is_hidden(state):
    result = audit(framed(host=state, frame='true'), visibility=True)
    assert result == {'hidden_sheet_charts': 1}


@pytest.mark.parametrize(('kind', 'cell'), [('e', '#DIV/0!'), ('str', '2')])
def test_formula_cache_presence_does_not_make_it_numeric(kind, cell):
    result = audit(framed(kind=kind, cell=cell), visibility=True)
    assert result['cached_formula_positions'] == 1
    assert result['non_numeric'] == 2 and result['matched'] == 1


def anchored(*anchors):
    out = BytesIO()
    with ZipFile(workbook()) as src, ZipFile(out, 'w') as dst:
        for name in src.namelist():
            data = src.read(name)
            if name == 'xl/d.xml':
                data = f'''<wsDr xmlns="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
                    xmlns:r="{R[1:-1]}">{''.join(anchors)}</wsDr>'''
            dst.writestr(name, data)
    return out


def anchor(kind, end=10, hidden=0):
    start = '<from><col>3</col><colOff>417634</colOff><row>364</row><rowOff>0</rowOff></from>'
    size = (f'<ext cx="10" cy="{end}"/>' if kind == 'oneCellAnchor' else
            f'<to><col>5</col><colOff>0</colOff><row>400</row><rowOff>{end}</rowOff></to>')
    return f'''<{kind}>{start}{size}<graphicFrame>
       <nvGraphicFramePr><cNvPr hidden="{hidden}"/></nvGraphicFramePr>
       <chart xmlns="{C[1:-1]}" r:id="r0"/></graphicFrame></{kind}>'''


@pytest.mark.parametrize('kind', ['oneCellAnchor', 'twoCellAnchor'])
def test_exact_anchor_counts_positions_without_discarding_chart_instances(kind):
    a = anchor(kind)
    book = anchored(a, a, a, anchor(kind, end=11), anchor(kind, hidden=1))
    raw = audit(book)
    assert raw['charts'] == 5 and 'chart_positions' not in raw
    checked = audit(book, visibility=True)
    assert checked['charts'] == 4 and checked['matched'] == 8
    assert checked['chart_positions'] == 2
    assert checked['repeated_placements'] == 2
    assert checked['hidden_charts'] == 1


def test_unresolved_and_grouped_anchors_never_count_as_repeated():
    a = anchor('oneCellAnchor').replace('<col>3</col>', '')
    b = anchor('twoCellAnchor').replace('<graphicFrame>', '<grpSp><graphicFrame>').replace(
        '</graphicFrame>', '</graphicFrame></grpSp>')
    result = audit(anchored(a, a, b, b), visibility=True)
    assert result['charts'] == result['unknown_placements'] == 4
    assert not result['repeated_placements'] and not result['chart_positions']


def test_absolute_size_is_not_a_one_cell_offset():
    a = anchor('oneCellAnchor')
    b = a.replace('oneCellAnchor', 'absoluteAnchor')
    b = b[:b.index('<from>')] + '<pos x="12700" y="4726942"/>' + b[b.index('<ext'):]
    result = audit(anchored(a, b, b), visibility=True)
    assert result['chart_positions'] == 2
    assert result['repeated_placements'] == 1 and not result['unknown_placements']
