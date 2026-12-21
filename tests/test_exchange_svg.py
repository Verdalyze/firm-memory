from importlib.util import find_spec
from pathlib import Path
import unittest


@unittest.skipUnless(find_spec("PIL"), "Pillow required for archived slides")
class SvgAuditTests(unittest.TestCase):
    def test_static_svg_screens(self):
        from scripts import layout_audit
        from scripts.exchange_svg import inspect
        if not Path(layout_audit.CHROME).is_file():
            self.skipTest("local Chrome unavailable")
        label = '<text x="10" y="30">Sample</text>'
        split = '<text x="10" y="30">Top<tspan x="10" y="90">Bottom</tspan></text>'
        vertical = '<text transform="translate(50 130) rotate(-90)">Vertical</text>'
        cases = [
            (label + '<text x="15" y="31">Different</text>', 2, 1),
            (label + '<text x="100" y="30">Different</text>', 2, 0),
            (label + label, 2, 0),
            (split + '<text x="10" y="60">Middle</text>', 2, 0),
            (split + '<text x="10" y="91">Collision</text>', 2, 1),
            (vertical + '<text x="35" y="95">Crash</text>', 2, 1),
            (vertical + '<text x="75" y="95">Clear</text>', 2, 0),
            (label + '<g opacity="0"><text x="10" y="30">Hidden</text></g>', 1, 0),
            ('<text transform="rotate(35)">Slant</text>', 0, 0),
        ]
        slides = [(f'<svg width="220" height="160" font-size="18">{svg}</svg>', 240, 180)
                  for svg, _, _ in cases]
        for (_, lines, hits), result in zip(cases, inspect(slides), strict=True):
            self.assertEqual(result["labels"], lines)
            self.assertEqual(len(result["hits"]), hits, result)
