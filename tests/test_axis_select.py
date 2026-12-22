import unittest
from scripts.axis_select import read_ranges, project


class TestSelect(unittest.TestCase):
    def test_linear_scale(self):
        self.assertAlmostEqual(project(15), (project(10)+project(20))/2)

    def test_ignore_invisible_editor_comments(self):
        text = '\n'.join(['$ 1.00']*6+['$ 3.00']*6+['Summary of Illustrative', 'Offer: $ 2.00','Draft $ 1.55'])
        self.assertEqual(read_ranges(text), ([(1., 3.)]*6, 2.))
        with self.assertRaises(ValueError):
            read_ranges(text.replace('$ 1.00', '$ 5.00', 1))
