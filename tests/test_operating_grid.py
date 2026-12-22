import unittest
from scripts.operating_grid import extract, validate


class TestGrid(unittest.TestCase):
    def test_validate(self):
        row = dict(amounts=[[1,2,3],[1,2,3]], rates=[[1,2,3],[2,3,4]])
        validate(['25E','26E','27E'], [row]*4)
        for years, panels in [(['25E','25E','26E'], [row]*4),
                              (['25E','26E','27E'], [row]*3),
                              (['25E','26E','27E'], [dict(row, rates=[[1,2],[1,2]])]*4),
                              (['25E','26E','27E'], [dict(row, amounts=[[1,2,3],[1,-1,2]])]*4)]:
            with self.assertRaises(ValueError):
                validate(years, panels)

    def test_missing_rate_is_not_zero(self):
        with self.assertRaises(ValueError):
            extract('2025E 2026E 2027E\nMgmt 3.0%')

    def test_order_and_denominator(self):
        fixture = '\n'.join(['Conversion calculated on EBITDA (post-IFRS, pre-SBC)'] +
                            ['2025E 2026E\nMgmt 3.0% 4.0%\nConsensus 3.0% 4.0%']*4 +
                            [f'${i}.0' for i in range(16)])
        years,panels = extract(fixture)
        self.assertEqual(years,['2025E','2026E'])
        self.assertEqual(panels[0]['amounts'],[[12,13],[14,15]])
        for bad in [fixture.replace('post-IFRS','pre-IFRS'),fixture.replace('Mgmt','Consensus',1),
                    fixture.replace('3.0%','',1),fixture.replace('2026E','2027E',1)]:
            with self.assertRaises(ValueError):
                extract(bad)
