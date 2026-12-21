from zipfile import ZipFile

import pytest

from firm_memory.house_ink import primary
from firm_memory.pptx_write import make_pptx, NS


def theme(path, value='112233', number=1):
    with ZipFile(path,'a') as z:
        z.writestr(f'ppt/theme/theme{number}.xml',
                   f'<a:theme {NS}><a:themeElements><a:clrScheme><a:accent1><a:srgbClr val="{value}"/>'
                   '</a:accent1></a:clrScheme></a:themeElements></a:theme>')


def test_prefer_explicit_title_and_ignore_unrelated_content(tmp_path):
    p=tmp_path/'input.pptx'
    make_pptx(p,[{'title':{'text':'PRIVATE','color':'aBcDef'},'body':[{'text':'x','color':'FF0000'}]}])
    theme(p)
    with ZipFile(p,'a') as z:
        z.writestr('ppt/notesSlides/notesSlide1.xml','PRIVATE')
        z.writestr('ppt/slides/_rels/slide99.xml.rels','<invalid>')
    assert primary(p)=='ABCDEF'


@pytest.mark.parametrize('title',['PRIVATE',{'text':'PRIVATE','color':'accent1'}])
def test_unique_theme_fallback(tmp_path,title):
    p=tmp_path/'input.pptx'
    make_pptx(p,[{'title':title}])
    theme(p)
    assert primary(p)=='112233'
    theme(p,'F0F0F0',2)
    with pytest.raises(ValueError):
        primary(p)


def test_ambiguous_titles_no_raw_error(tmp_path):
    p=tmp_path/'PRIVATE.pptx'
    make_pptx(p,[{'title':{'text':'PRIVATE','color':c}} for c in ['ADF130','675689']])
    theme(p)
    with pytest.raises(ValueError) as exc:
        primary(p)
    assert 'PRIVATE' not in str(exc.value)


@pytest.mark.parametrize('content',[b'PRIVATE',b'<!DOCTYPE sld><sld/>',b'X'*(2**22+1)])
def test_refuse_corrupt_or_oversize_slide(tmp_path,content):
    p=tmp_path/'PRIVATE.pptx'
    theme(p)
    with ZipFile(p,'a') as z:
        z.writestr('ppt/slides/slide1.xml',content)
    with pytest.raises(ValueError) as exc:
        primary(p)
    assert 'PRIVATE' not in str(exc.value)


def test_missing_and_invalid_input(tmp_path):
    p=tmp_path/'PRIVATE.pptx'
    for _ in range(2):
        with pytest.raises(ValueError) as exc:
            primary(p)
        assert 'PRIVATE' not in str(exc.value)
        p.write_bytes(b'PRIVATE')
    make_pptx(p,[{'title':'PRIVATE'}])
    with pytest.raises(ValueError):
        primary(p)
