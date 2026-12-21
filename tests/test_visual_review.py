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
