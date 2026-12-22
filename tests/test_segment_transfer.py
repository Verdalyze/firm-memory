import pytest

from scripts.segment_transfer import bridge, reconcile


def test_preserve_allocation_basis_and_rounding():
    assert reconcile((133, 217, 16), -100, 267) == (366, 1)
    assert reconcile((109, 155, 8), -67, 204) == (272, -1)
    assert bridge((109, 111, 2, -54), (133, 217, 16, -100), 168, 267) == [24, 106, 14, -46, 1]


def test_missing_or_reversed_corporate_cost_blocks_output():
    for cost in (None, 100, 0):
        with pytest.raises(ValueError):
            reconcile((133, 217, 16), cost, 267)
