from zipfile import ZipFile

import pytest

from firm_memory.render_pptx import render


def test_short_group_keeps_full_method_name(tmp_path):
    name = "Selected Precedent Transactions"
    row = {"label": "Enterprise value", "low": 1, "high": 2}
    spec = {"spec": 1, "slides": [{"layout": "football_field", "title": "Valuation",
                                  "axis": {"min": 0, "max": 4, "step": 1},
                                  "lines": [{"label": "Offer", "value": 2.1}],
                                  "groups": [{"name": name, "rows": [row]}] * 8}]}
    path = tmp_path / "chart.pptx"
    with pytest.raises(ValueError, match="Selected Precedent"):
        render(spec, path)
    render(spec, path, horizontal_bands=True)
    with ZipFile(path) as deck:
        xml = deck.read("ppt/slides/slide1.xml").decode()
    assert xml.index("Line: Offer") < xml.index("Value: Enterprise")
    assert "vert270" not in xml
    assert xml.count("Transactions</a:t>") == 8
