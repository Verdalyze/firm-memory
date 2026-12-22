"""The chart renderer groups shapes using slide coordinates."""
import pytest

from firm_memory.collide import collisions
from test_collide import _label, _strike, _xml
from test_render_charts import _deck, RING
from firm_memory import render_pptx as rp
from test_render_pptx import _slide
from firm_memory.render_pptx import render


def _group(*draw, attrs="", x="900000", width="3000000"):
    def grouped(s):
        child = s.trial()
        for part in draw:
            part(child)
        s.add(f'<p:grpSp><p:grpSpPr><a:xfrm {attrs}>'
              '<a:off x="900000" y="800000"/><a:ext cx="3000000" cy="2000000"/>'
              f'<a:chOff x="{x}" y="800000"/><a:chExt cx="{width}" cy="2000000"/>'
              f'</a:xfrm></p:grpSpPr>{"".join(child.parts)}</p:grpSp>')
    return grouped


def test_nested_identity_group_preserves_paint_order():
    def knockout(s):
        _label(s, "FFFFFF")
    group = _group(_group(knockout))
    assert collisions(_xml(_strike, group)) == []
    assert collisions(_xml(group, _strike)) == [("line", "Label", "Median")]
    assert collisions(_xml(_group(_label, _strike))) == [("line", "Label", "Median")]


def test_text_collision_across_sibling_groups():
    def other(s):
        rp.text(s, "Other", 1_000_000, 1_000_000, 1_000_000, 200_000, ["7.7 x"], 10, anchor="ctr")
    assert collisions(_xml(_group(_label), _group(other))) == [("text", "Label", "Other")]


@pytest.mark.parametrize("kwargs", [{"attrs": 'rot="60000"'}, {"attrs": 'flipV="1"'},
                                    {"attrs": 'flipH="true"'}, {"x": "1"}, {"width": "2"}])
def test_non_identity_group_does_not_leak_local_coordinates(kwargs):
    assert collisions(_xml(_group(_group(_label), **kwargs), _strike)) == []


def test_ring_hole_is_not_a_solid_fill(tmp_path):
    out = tmp_path / "chart.pptx"
    render(_deck(RING), out)
    assert not collisions(_slide(out, 1))
