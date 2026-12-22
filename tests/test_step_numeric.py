"""The host financial model may use a different decimal context."""
from decimal import Inexact, localcontext
from fractions import Fraction
from io import BytesIO
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pytest

from firm_memory.step_series import render_series


@pytest.mark.parametrize("units,a,b", [
    ("fraction", "0.05005", "-0.03007"),
    ("fraction", "-0.03007", "-0.03007"),
    ("fraction", "-0.05005", "-0.03007"),
    ("usd_m", "-1234.50", "-1234.51"),
    ("number", "1234.5", "1234.51"),
])
def test_host_precision_cannot_change_labels_ticks_or_basis_points(units, a, b):
    buf = BytesIO()
    rows = [["Date", "A", "B"], ["2024-01-01", a, b], ["2024-02-02", b, b]]
    with localcontext() as ctx:
        ctx.prec = 4
        ctx.traps[Inexact] = True
        render_series(rows, units, "Synthetic estimates", buf)
        assert ctx.prec == 4 and ctx.traps[Inexact]

    with ZipFile(buf) as z:
        root = ET.fromstring(z.read("ppt/slides/slide1.xml"))

    def value(text):
        return Fraction(text.replace("$", "").replace(",", "").rstrip("%")) / (100 if "%" in text else 1)

    labels = [node.text for node in root.findall(".//{*}t")]
    assert [value(t[3:]) for t in labels if t.startswith("A  ")] == [Fraction(a), Fraction(b)]
    ticks = [value(s.find(".//{*}t").text) for s in root.findall(".//{*}sp")
             if s.find(".//{*}cNvPr").get("name") == "Tick"]
    assert ticks[0] <= min(Fraction(a), Fraction(b)) <= max(Fraction(a), Fraction(b)) <= ticks[-1]
    assert all(x < y for x, y in zip(ticks, ticks[1:]))
    if units == "fraction":
        nets = [value(r.findall("{*}tc")[-1].find(".//{*}t").text) for r in root.findall(".//{*}tr")[1:]]
        assert nets == [(Fraction(b) - Fraction(a)) * 10000, 0]
