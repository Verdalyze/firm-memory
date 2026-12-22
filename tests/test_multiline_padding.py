"""A second text line must never be counted as extra cell padding."""
import re

from firm_memory import render_pptx as rp


def test_all_wrapped_rows_keep_only_the_planned_padding(monkeypatch):
    monkeypatch.setattr(rp, 'STYLE', {'body': {'row_pitch': 1.25}})
    panel = dict(columns=['Case', '2026', '2027'],
                 rows=[{'cells': [name, '100', '120']} for name in
                       ['Operating business case', 'Alternative business case']])
    slide = rp._Slide()
    rp._table_panel(slide, panel, 0, 0, 2.35*rp.EMU_IN, 2*rp.EMU_IN, True)
    xml = ''.join(slide.parts)
    rows = re.findall(r'<a:tr h="(\d+)">(.*?)</a:tr>', xml)[1:]
    assert len(rows) == 2
    for height, body in rows:
        lines = body.split('</a:tc>')[0].count('<a:p>')
        assert lines >= 2
        margins = sum(int(v) for v in re.findall(r'mar[TB]="(\d+)"', body.split('</a:tc>')[0]))
        pt = int(re.search('sz="(\\d+)"', body)[1]) / 100
        assert lines*rp.LINE*pt*rp.PT + margins <= int(height) + 2
