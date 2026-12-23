import json

import pytest

from scripts.chart_regions import detect, evaluate, geometry


class Page:
    rotation = 0
    rect = type("rect", (), dict(width=900, height=450))

    def get_text(self, mode):
        assert mode == "words"
        return [[9, 45, 90, 54, "Private phrase"]]

    def get_drawings(self):
        return [dict(rect=[0, 100, 700, 199], type="f", items=[["secret"]])]

    def get_image_info(self):
        return [dict(bbox=(0, 27, 432, 150), name="private name")]


def test_remove_words_and_single_raster_ablation():
    pytest.importorskip("scipy")
    graphics, text = geometry(Page())
    data = json.dumps([graphics, text])
    assert "Private" not in data and "secret" not in data and "name" not in data
    assert text["words"] == [[.01, .1, .1, .12]]
    result = detect(Page())
    assert len(result["graphics"]) == 1
    assert not result["no_images"] and not result["text"] and not result["agreement"]


def test_presence_and_localization_are_different():
    pytest.importorskip("scipy")
    a, b = [.1, .1, .4, .4], [.5, .5, .8, .8]
    assert evaluate([a], [])["matched"] == 0
    assert evaluate([], [b])["missed_page"]
    assert evaluate([b], [])["false_page"]
    assert not evaluate([], [])["false_page"]
    assert evaluate([a], [b])["matched"] == 0
    assert evaluate([a], [b])["same_count"]
    assert evaluate([a, a], [b, a])["matched"] == 1
    assert evaluate([a, a], [b, a])["quality"] == pytest.approx(50)
    assert evaluate([a, b], [b, a])["matched"] == 2
