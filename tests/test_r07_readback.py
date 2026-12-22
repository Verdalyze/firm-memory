from zipfile import ZipFile

import pytest

from scripts.r07_readback import cells, ledger, assign


def schedule(tmp_path, lines):
    path = tmp_path / 'sample'
    body = ''.join('<tr h="20">' + ''.join(f'<tc><t>{v}</t></tc>' for v in line)
                   + '</tr>' for line in lines)
    with ZipFile(path.with_suffix('.pptx'), 'w') as z:
        z.writestr('ppt/presentation.xml', '<deck><sldSz cx="100" cy="100"/></deck>')
        z.writestr('ppt/slides/slide1.xml',
                   '<slide><graphicFrame><xfrm><off x="0" y="10"/></xfrm><tbl>'
                   '<tblGrid><gridCol w="50"/><gridCol w="25"/><gridCol w="25"/></tblGrid>'
                   + body + '</tbl></graphicFrame></slide>')
    return list(cells(path, 1))


ROWS = [('Year', '2027E', '2028E'), ('Tax', '(1)', '(2)'), ('Sales', '15', '16')]


@pytest.mark.parametrize('mutation', [
    [('Year','2028E','2027E'), *ROWS[1:]],
    [ROWS[0], ROWS[2]],
    [ROWS[0], ('Tax','1','(2)'), ROWS[2]],
    [*ROWS, ROWS[2]],
])
def test_source_drift(tmp_path, mutation):
    assert ledger(schedule(tmp_path, ROWS)) != ledger(schedule(tmp_path, mutation))


def test_reordered_rows_and_shifted_render(tmp_path):
    entries = schedule(tmp_path, ROWS)
    assert ledger(entries) == ledger(schedule(tmp_path, [ROWS[0], ROWS[2], ROWS[1]]))
    words = [((a+c)/2, (b+d)/2, v) for _, _, _, v, (a,b,c,d) in entries]
    assert all(expected == seen for *_, expected, seen in assign(entries, words))
    words[-1] = (.875, .45, '16')
    assert sum(expected != seen for *_, expected, seen in assign(entries, words)) == 2
