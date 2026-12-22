import unittest
from xml.etree import ElementTree as ET
from firm_memory.office import _slide, A, P


class ParagraphStyle(unittest.TestCase):
    def test_partial_run_overrides_and_scope(self):
        class Example:
            def rels(self, part):
                return {}

            def xml(self, part):
                return ET.fromstring(f"""
                <p:sld xmlns:p="{P[1:-1]}" xmlns:a="{A[1:-1]}">
                <p:cSld><p:spTree><p:sp><p:txBody>
                <a:p><a:pPr><a:defRPr sz="2450" b="1"><a:latin typeface="Arial"/>
                <a:solidFill><a:schemeClr val="accent2"/></a:solidFill></a:defRPr></a:pPr>
                <a:r><a:t>One</a:t></a:r>
                <a:r><a:rPr b="0"><a:solidFill><a:srgbClr val="ABCDEF"/></a:solidFill></a:rPr>
                <a:t>Two</a:t></a:r></a:p>
                <a:p><a:r><a:t>Three</a:t></a:r></a:p>
                </p:txBody></p:sp></p:spTree></p:cSld></p:sld>""")
        runs = _slide(Example(), 1, 'slide')[0]['runs']
        self.assertEqual(runs, [
            dict(text='One', font='Arial', size=24.5, bold=True, color='accent2'),
            dict(text='Two', font='Arial', size=24.5, bold=False, color='ABCDEF'),
            dict(text='Three', font=None, size=None, bold=None, color=None)])
