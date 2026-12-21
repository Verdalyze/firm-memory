import pytest
from scripts.visual_asset_fleet import entries


def test_parenthetical_loss():
    assert entries(['A B (2.5%) 8.0%']) == [('A B',-.025,.08)]
    with pytest.raises(ValueError):
        entries(['A B 2.5 8.0%'])


def test_positive_render_of_loss():
    from scripts.visual_asset_verify import signed_bars
    bars = [dict(top=2,bottom=3),dict(top=1,bottom=3),dict(top=0,bottom=3)]
    with pytest.raises(ValueError):
        signed_bars(bars, [-1,2,3])
    signed_bars([dict(top=3,bottom=4),*bars[1:]], [-1,2,3])
