from importlib.util import find_spec
from pathlib import Path
import unittest


@unittest.skipUnless(find_spec("PIL") and find_spec("numpy"), "Requires Pillow and NumPy")
class ChartAudit(unittest.TestCase):
    def chart(self, shift=0, grow=0, widen=0, drop=False, swap=False, green=(53,129,90)):
        from PIL import Image, ImageDraw
        image = Image.new("RGB", (1333,749), "white")
        draw = ImageDraw.Draw(image)
        for y in (310,576):
            for origin in (155,777):
                for i in range(6):
                    colors = [green, (127,127,127)]
                    if swap:
                        colors.reverse()
                    for j, color in enumerate(colors):
                        if drop and (y,origin,i,j) == (310,155,2,0):
                            continue
                        x = origin+83*i+28*j+shift
                        draw.rectangle((x,y-60-4*i-grow,x+21+widen,y-1),fill=color)
        return image

    def test_position_and_color(self):
        from scripts.ihs_geometry import compare
        result = compare(self.chart(), self.chart(shift=4,grow=7,widen=2,green=(63,129,90)))
        self.assertTrue(result["complete"])
        self.assertEqual(result["mae"], dict(x=5,width=2,baseline=0,height=7,rgb=5,gap=2))

    def test_missing_and_swapped(self):
        from scripts.ihs_geometry import compare
        for candidate in [self.chart(drop=True), self.chart(swap=True)]:
            result = compare(self.chart(), candidate)
            self.assertFalse(result["complete"])
            self.assertIsNone(result["mae"])

    def test_real_source_and_resize(self):
        from scripts.ihs_geometry import compare
        from PIL import Image
        source = Path("corpus/edgar/0001104659-26-063825/tm2611054d2_ex99-c3/tm2611054d2_ex99-c3img004.jpg")
        if not source.exists():
            self.skipTest("Local IHS archive unavailable")
        with Image.open(source) as img:
            result = compare(img, img.resize((2666,1498), Image.Resampling.NEAREST))
            self.assertEqual(result["bars"],48)
            self.assertTrue(result["complete"])
            self.assertEqual(max(result["mae"].values()),0)
            shifted = img.transform(img.size, Image.Transform.AFFINE, (1,0,-9,0,1,4), fillcolor="white")
            errors = compare(img, shifted)["mae"]
            self.assertEqual(errors, dict(x=9,width=0,baseline=4,height=0,rgb=0,gap=0))
            resized = compare(img, img.resize((2000,1124)))
            self.assertLess(max(resized["mae"].values()),1)
