import pytest
from scripts.coverage_transfer import segments


def test_only_ordered_intervals():
    assert segments([0,0,None,1,1,2]) == [(0,0,3),(1,3,5),(2,5,6)]
    assert segments([2,2]) == [(2,0,2)]
    with pytest.raises(ValueError):
        segments([0,1,0,2])
