import unittest
from scripts.exchange_axis import scale, verify


class TestAxis(unittest.TestCase):
    def test_markers(self):
        axis = [(8, 470), (12, 616.7), (32, 1350)]
        self.assertAlmostEqual(scale(axis, 14.01), 690.3666667, places=5)
        verify(axis, [(14.01, 690.4)])
        with self.assertRaises(ValueError):
            verify(axis, [(14.01, 692)])
        with self.assertRaises(ValueError):
            verify(axis, [(1401, 690.4)])
        with self.assertRaises(ValueError):
            verify([(8, 470), (12, 621), (32, 1350)], [(14.01, 690.4)])

    def test_drift_and_units(self):
        from scripts.exchange_axis import ranges
        chart = '<svg xmlns="http://www.w3.org/2000/svg"><rect x="10" y="20" width="20" height="25"/>' \
                '<text x="3" y="31">$11.00</text><text x="32" y="31">$13.00</text></svg>'
        axis = [(10, 0), (15, 50)]
        self.assertEqual(ranges(chart, axis, [(11,13)]), 0)
        for wrong in [chart.replace('width="20"', 'width="23"'), chart.replace('$11.00','11%')]:
            with self.assertRaises(ValueError):
                ranges(wrong, axis, [(11,13)])
