from collections import Counter
from xml.etree import ElementTree as ET
import pytest
from firm_memory import visual_review as review
from firm_memory.office import A


@pytest.mark.parametrize("points,expected",[
    ([(0,0),(200,0),(180,30),(20,30)],True),
    ([(20,30),(180,30),(200,0),(0,0)],True),
    ([(0,0),(200,0),(200,30),(0,30)],False),
    ([(0,0),(200,0),(200,30),(20,30)],False),
    ([(0,0),(200,0),(180,20),(20,30)],False),
])
def test_taper(points,expected):
    path=ET.Element(A+'path')
    for x,y in points:
        ET.SubElement(path,A+'pt',x=str(x),y=str(y))
    assert review.taper(path) is expected


def test_no_counting_tapered_connectors_as_funnels():
    assert review.stages([(10,y,3,20) for y in range(0,80,20)])==0
    assert review.stages([(0,0,200,30),(20,34,160,30),(40,68,120,30),(60,102,80,30)])==4
    assert review.stages([(0,0,200,30),(20,34,160,30),(240,68,120,30)])==0


def test_coverage_distinguishes_absent_from_fewer():
    assert review.missing(Counter(doughnutChart=2, pictures=7),{'doughnutChart':3,'pictures':6})=={'doughnutChart':1}
    assert review.missing(Counter(),{'funnel_steps':4})=={'funnel_steps':4}


def test_public_cli_inventory(tmp_path,capsys):
    from firm_memory import cli, landscape
    source=tmp_path/"data.csv"
    source.write_text("name,group,source,amount\nPrivate,Group,Company report,3\n")
    path=tmp_path/"deck.pptx"
    landscape.build(source,path,"Private")
    cli.main(["check-visuals",str(path),"--slide","1","--require","tables=1"])
    assert '"tables": 1' in capsys.readouterr().out
    with pytest.raises(SystemExit) as failure:
        cli.main(["check-visuals",str(path),"--slide","1","--require","doughnutChart=3"])
    assert failure.value.code==1
    report=capsys.readouterr().out
    assert '"shortfall": {"doughnutChart": 3}' in report and 'Private' not in report


def test_diamond_counts_are_geometry_only():
    from firm_memory.office import P
    class MockPackage:
        def rels(self,path):
            return {}
        def xml(self,path):
            return ET.fromstring(f'<p:sld xmlns:p="{P[1:-1]}" xmlns:a="{A[1:-1]}"><p:sp><p:spPr><a:prstGeom prst="diamond"/></p:spPr></p:sp></p:sld>')
    assert review._page(MockPackage(),"slide")["diamonds"]==1


@pytest.mark.parametrize("setting,expected", [("",2),('<c:invertIfNegative val="0"/>',1),
                                              ('<c:invertIfNegative val="false"/>',1),
                                              ('<c:invertIfNegative val="1"/>',2)])
def test_clustered_loss_warning(setting,expected):
    from firm_memory.office import C
    plot=ET.fromstring(f'''<c:barChart xmlns:c="{C[1:-1]}">
      <c:grouping val="clustered"/>
      <c:ser>{setting}<c:val><c:numRef><c:numCache>
        <c:pt idx="0"><c:v>-0.4</c:v></c:pt><c:pt idx="1"><c:v>0.2</c:v></c:pt>
      </c:numCache></c:numRef></c:val></c:ser>
      <c:ser><c:val><c:numLit><c:pt idx="0"><c:v>-0.1</c:v></c:pt></c:numLit></c:val></c:ser>
      <c:ser><c:val><c:numLit><c:pt idx="0"><c:v>0.3</c:v></c:pt></c:numLit></c:val></c:ser>
    </c:barChart>''')
    assert review.losses_at_risk(plot)==expected


def test_local_mark_resolution(tmp_path):
    from tests.test_landscape import make, HEADER, ROW, PNG
    (tmp_path/'aa.png').write_bytes(PNG)
    path=make(tmp_path,HEADER+ROW,'--logos',str(tmp_path))
    assert review.mark_resolution(path)==[
        dict(slide=1,picture=1,native_width=1,native_height=1,display_width=46,upscaled=True)]
    assert review.mark_resolution(path,960)[0]['display_width']==23
    assert review.mark_resolution(path,40)[0]['upscaled'] is False
    assert review.inspect(path)==[Counter(pictures=1,tables=1)]


@pytest.mark.parametrize('width',[0,-1,True,1920.5,65537])
def test_bad_mark_resolution_width(width):
    with pytest.raises(ValueError,match='positive'):
        review.mark_resolution('unopened',width)


@pytest.mark.parametrize('target', ['../media/mark1.png','https://example.org/private.png'])
def test_invalid_mark_does_not_leak_names(tmp_path,target):
    from zipfile import ZipFile
    from tests.test_landscape import make, HEADER, ROW, PNG
    (tmp_path/'aa.png').write_bytes(PNG)
    path=make(tmp_path,HEADER+ROW,'--logos',str(tmp_path))
    broken=tmp_path/'private.pptx'
    with ZipFile(path) as src, ZipFile(broken,'w') as dest:
        for name in src.namelist():
            data=src.read(name)
            if name.endswith('slide1.xml.rels'):
                data=data.replace(b'../media/mark1.png',target.encode())
            if name.endswith('mark1.png'):
                data=b'private'
            dest.writestr(name,data)
    with pytest.raises(ValueError,match='^Cannot inspect the local presentation$'):
        review.mark_resolution(broken)


def test_equal_width_and_fractional_upscaling(tmp_path):
    import struct
    import zlib
    from tests.test_landscape import make, HEADER, ROW, PNG
    from tests.test_marks import chunk
    header=chunk(b'IHDR',struct.pack('>IIBBBBB',92,46,8,0,0,0,0))
    body=chunk(b'IDAT',zlib.compress(bytes(93*46)))
    (tmp_path/'aa.png').write_bytes(PNG[:8]+header+body+PNG[-12:])
    path=make(tmp_path,HEADER+ROW,'--logos',str(tmp_path))
    assert review.mark_resolution(path)==[
        dict(slide=1,picture=1,native_width=92,native_height=46,display_width=92,upscaled=False)]
    assert review.mark_resolution(path,1921)[0]['upscaled'] is True


def test_no_mark_resolution_without_marks(tmp_path):
    from tests.test_landscape import make, HEADER, ROW
    assert review.mark_resolution(make(tmp_path,HEADER+ROW))==[]


def test_funnel_shorter_tapers_on_evenly_spaced_rows():
    boxes=[(-w/2,97*i-h/2,w,h)
           for i,(w,h) in enumerate([(164,70),(145,65),(125,60),(99,55),(72,50)])]
    assert review.stages(boxes)==5
    assert review.stages(boxes[2:])==0  # No established run
    assert review.stages(boxes[:3]+[(-49.5,281,99,55)])==3  # Detached graphic
    assert review.stages(boxes[:3]+[(100,263.5,99,55)])==3  # Separate column
    assert review.stages(boxes[:3]+[(-49.5,261,99,62)])==3  # Height increases


def test_unrelated_groups_do_not_share_local_coordinates():
    from firm_memory.office import P
    # Three unrelated groups happen to position individual wedges along one local axis.
    def wedge(x,y,w):
        return (f'<p:sp><p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="30"/></a:xfrm>'
                '<a:custGeom><a:pathLst><a:path><a:pt x="0" y="0"/><a:pt x="200" y="0"/>'
                '<a:pt x="180" y="30"/><a:pt x="20" y="30"/></a:path></a:pathLst></a:custGeom>'
                '</p:spPr></p:sp>')
    class Package:
        def rels(self,path):
            return {}
        def xml(self,path):
            wedges=[wedge(20*i,34*i,200-40*i) for i in range(3)]
            groups=('</p:grpSp><p:grpSp>' if path=='separate' else '').join(wedges)
            return ET.fromstring(f'<p:sld xmlns:p="{P[1:-1]}" xmlns:a="{A[1:-1]}"><p:spTree><p:grpSp>{groups}</p:grpSp></p:spTree></p:sld>')
    assert review._page(Package(),'separate')['funnel_steps']==0
    assert review._page(Package(),'same')['funnel_steps']==3


def test_numbered_office_png_resolution(tmp_path):
    from zipfile import ZipFile
    from tests.test_landscape import make, HEADER, ROW, PNG

    (tmp_path / "aa.png").write_bytes(PNG)
    path = make(tmp_path, HEADER + ROW, "--logos", str(tmp_path))
    numbered = tmp_path / "office.pptx"
    with ZipFile(path) as src, ZipFile(numbered, "w") as dest:
        for name in src.namelist():
            data = src.read(name)
            if name.endswith("slide1.xml.rels"):
                data = data.replace(b"mark1.png", b"image1.png")
            dest.writestr(name.replace("mark1.png", "image1.png"), data)
    assert review.mark_resolution(numbered) == review.mark_resolution(path)
