import hashlib
import pytest
from scripts.reference_marks import regions


def test_marks_bind_to_exact_local_page(tmp_path):
    (tmp_path/'sheet.jpg').write_bytes(b'original')
    page = {'image':'sheet.jpg', 'sha256':hashlib.sha256(b'original').hexdigest()}
    mark = {'id':'buyer-1', 'name':'Company', 'box':[10, 20, 42, 45]}
    assert regions(tmp_path, page, [mark], (100, 50))[0]['size'] == [32, 25]
    for box in [[10,20,101,30],[8,9,7,10],[0,-1,10,5]]:
        with pytest.raises(ValueError):
            regions(tmp_path, page, [dict(mark, box=box)], (100,50))
    for bad in [[mark,mark], [dict(mark,id='../asset')], [dict(mark,name='')]]:
        with pytest.raises(ValueError):
            regions(tmp_path, page, bad, (100,50))
    (tmp_path/'sheet.jpg').write_bytes(b'replacement')
    with pytest.raises(ValueError):
        regions(tmp_path, page, [mark], (100,50))
