import math
import pytest

np = pytest.importorskip("numpy")
pdf = pytest.importorskip("pymupdf")

from scripts.design_raster import page_grid, render, select_past, compare


def test_rendered_edges_find_a_moved_exhibit_without_rewarding_blank_space():
    blank = np.full((384, 384, 3), 255, dtype=np.uint8)
    assert page_grid(blank) is None
    top = blank.copy()
    top[4:35, 20:100, :] = 0
    bottom = np.roll(top, 300, axis=0)
    a, b = page_grid(top), page_grid(bottom)
    assert compare(a, a) == pytest.approx([100, 100])
    assert compare(a, b) == pytest.approx([0, 0])
    assert compare(None, a) == [0, 0]
    # A dark background carries ink but no local edges by itself.
    assert page_grid(np.zeros_like(blank)) is None


def test_display_grid_is_invariant_to_invisible_search_text():
    with pdf.open() as doc:
        p = doc.new_page(width=500, height=320)
        p.draw_rect((100, 50, 300, 160), fill=(.2, .5, .8))
        original = render(p)
        p.insert_text((10, 180), "Searchable label", render_mode=3)
        assert "Searchable" in p.get_text()
        assert compare(original, render(p)) == pytest.approx([100, 100])
        for values in original:
            assert math.isclose(sum(values.values()), 1)


def entry(issue, size, font="A"):
    return dict(publisher="Issuer", kind="deck", series="Quarterly", issue=issue, sha256=issue,
                signals=[{font:1.0}] * 4, canvas=size)


def test_canvas_is_chosen_from_latest_preceding_issue_not_the_target():
    target = entry("2026Q1", "portrait")
    history = [entry("2023Q4", "portrait"), entry("2024Q4", "portrait"),
               entry("2025Q1", "portrait"), entry("2025Q4", "wide", "B")]
    extra = [entry("2026Q2", "portrait"), entry("2025Q4", "other") | {"series": "Other"}]
    old = select_past(history + [target] + extra, target, match_canvas=False)
    assert old["all"] == "2025Q1"
    match = select_past(history + extra + [target], target, match_canvas=True)
    assert match["all"] == match["q4"] == match["latest"] == "2025Q4"
    assert match == select_past(history, {k: target[k] for k in ("publisher","kind","series","issue","sha256")},
                                match_canvas=True)
    assert select_past(extra, target, match_canvas=True)["all"] is None
