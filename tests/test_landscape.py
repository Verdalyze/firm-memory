import base64
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import pytest
from firm_memory import cli

HEADER = "name,asset_id,group,Sales,source\n"
ROW = 'A & Co,aa,Partners,$4,Annual report 2025\n'
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')


def make(tmp_path, data, *options):
    source, output = tmp_path/'list.csv', tmp_path/'deck.pptx'
    source.write_text(data)
    cli.main(['landscape',str(source),'--out',str(output),'--title','Potential partners',*options])
    return output


def test_names_without_assets_and_no_overwrite(tmp_path):
    out=make(tmp_path, HEADER+ROW)
    with ZipFile(out) as z:
        slide=ET.fromstring(z.read('ppt/slides/slide1.xml'))
        assert len(slide.findall('.//{*}tbl'))==1
        assert 'A & Co' in ''.join(slide.itertext())
        assert 'Annual report 2025' in ''.join(slide.itertext())
    with pytest.raises(SystemExit):
        make(tmp_path,HEADER+ROW)


def test_approved_png_and_other_group(tmp_path):
    (tmp_path/'aa.png').write_bytes(PNG)
    out=make(tmp_path, HEADER+ROW+'Example,,Other,,Investor report\n','--logos',str(tmp_path))
    with ZipFile(out) as z:
        assert z.read('ppt/media/mark1.png')==PNG
        slide=ET.fromstring(z.read('ppt/slides/slide1.xml'))
        assert len(slide.findall('.//{*}pic'))==1 and 'Example' in ''.join(slide.itertext())
        assert b'External' not in z.read('ppt/slides/_rels/slide1.xml.rels')


@pytest.mark.parametrize('data', [HEADER,HEADER+ROW+ROW, HEADER+ROW.replace('Annual report 2025',''),
                                  HEADER+ROW.replace('$4','x'*1500), HEADER+ROW.replace('A & Co','\x01')])
def test_reject_invalid_inputs(tmp_path,data):
    with pytest.raises(SystemExit):
        make(tmp_path,data)
    assert not (tmp_path/'deck.pptx').exists()


def test_private_style_transfer_round_trip(tmp_path):
    from firm_memory.pptx_write import make_pptx
    from firm_memory.house_ink import primary
    inp=tmp_path/'original.pptx'
    make_pptx(inp,[{'title':{'text':'SECRET','color':'28395a'}}])
    out=make(tmp_path,HEADER+ROW,'--style-from',str(inp))
    with ZipFile(out) as z:
        assert all(b'SECRET' not in z.read(n) for n in z.namelist())
    assert primary(out)=='28395A'


def test_light_heading_refused(tmp_path):
    from firm_memory.pptx_write import make_pptx
    inp=tmp_path/'original.pptx'
    make_pptx(inp,[{'title':{'text':'Light','color':'ffffff'}}])
    with pytest.raises(SystemExit):
        make(tmp_path,HEADER+ROW,'--style-from',str(inp))
