import hashlib

import pytest

from scripts.layout_screen import render_views, select, verify_model


def test_dedicated_label_is_not_a_picture_or_table():
    candidates = [{"label": kind, "score": value, "box": [0, 0, .8, .9]} for kind, value in
                  (("chart", .51), ("chart", .3), ("picture", .8), ("table", .81), ("image", .7))]
    assert len(select(candidates, "chart")) == 1
    assert len(select(candidates, "chart", .25)) == 2
    assert select([], "chart") == []


def test_weight_check_does_not_load_another_model(tmp_path):
    (tmp_path / "model.safetensors").write_bytes(b"weights")
    with pytest.raises(ValueError):
        verify_model(tmp_path, {"model.safetensors": "a" * 64})
    verify_model(tmp_path, {"model.safetensors": hashlib.sha256(b"weights").hexdigest()})
    with pytest.raises(ValueError):
        verify_model(tmp_path, {"config.json": "a" * 64})


def test_mask_removes_native_letters_preserves_graphic_and_does_not_edit_source():
    pm = pytest.importorskip("pymupdf")
    pytest.importorskip("PIL")
    with pm.open() as src:
        p = src.new_page(width=360, height=180)
        p.insert_text((30, 40), "Sample label")
        p.draw_rect((90, 89, 230, 160), fill=(1, 0, 0))
        result, before, after = render_views(p)
        assert before == 2 and after == 0 and "Sample" in p.get_text()
        assert set(result) == {"original", "erased", "bars"}
        assert len({image.tobytes() for image in result.values()}) == 3
        for image in result.values():
            assert image.size == (1440, 720)
            assert image.getpixel((600, 420)) == (255, 0, 0)
        assert result["erased"].crop((20, 40, 670, 250)).getextrema() == ((255, 255),) * 3


def test_render_only_page_can_remain_identical():
    pm = pytest.importorskip("pymupdf")
    pytest.importorskip("PIL")
    with pm.open() as src:
        p = src.new_page(width=240, height=300)
        p.draw_rect((0, 0, 80, 30), fill=(.2, .3, .6))
        variants, start, end = render_views(p)
        assert start == end == 0
        assert len({image.tobytes() for image in variants.values()}) == 1
