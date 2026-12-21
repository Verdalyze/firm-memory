"""The two vintages cannot be joined as a single growth series."""
from crosscheck import growth_interval, compatible


def test_flash_growth():
    low,high=growth_interval(1052,1124)
    assert 6.74<low<6.75 and 6.94<high<6.95
    assert not compatible(1052,1124,6.4)
    assert compatible(1052,1124,6.8)
    assert compatible(1472,1620,10.1)
