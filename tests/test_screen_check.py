import base64
from zipfile import ZipFile

import pytest

from firm_memory import landscape, screen_check


def draft(tmp_path, marks=False):
    csv=tmp_path/'rows.csv'
    csv.write_text("name,group,asset_id,Revenue,Margin,source\nAlpha,A,aa,100,13%,Source A\nBeta,B,,120,12%,Source B\nZed,Other,,,,Source C\n")
    out=tmp_path/'table.pptx'
    folder=tmp_path if marks else None
    if marks:
        (tmp_path/'aa.png').write_bytes(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII='))
    landscape.build(csv,out,"Comparison",logos=folder)
    assert screen_check.check(csv,out,folder)==[]
    return csv,out


def edit(path,target,old,new):
    output=path.with_name('edit.pptx')
    with ZipFile(path) as src,ZipFile(output,'w') as dest:
        for part in src.namelist():
            data=src.read(part)
            if part==target:
                assert old in data
                data=data.replace(old,new,1)
            dest.writestr(part,data)
    return output


@pytest.mark.parametrize("old,new,issue", [
    (b">100<",b">120<","column 1"),
    (b">Alpha<",b">Gamma<","identity"),
    (b">Zed<",b">Alpha<","identity"),
    (b">Revenue<",b">Sales<","header"),
    (b">A<",b">B<","group"),
    (b"Source A",b"Source X","source"),
])
def test_edited_cells(tmp_path,old,new,issue):
    csv,out=draft(tmp_path)
    changed=edit(out,'ppt/slides/slide1.xml',old,new)
    result=screen_check.check(csv,changed,None)
    assert issue in str(result) and 'Alpha' not in str(result)


def test_media_replacement(tmp_path):
    csv,out=draft(tmp_path,True)
    changed=edit(out,'ppt/media/mark1.png',b'IHDR',b'EEEE')
    assert "identity" in str(screen_check.check(csv,changed,tmp_path))
