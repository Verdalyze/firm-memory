import pytest

pdf = pytest.importorskip("pymupdf", minversion="1.25.3")

from scripts.modern_type_probe import profile


@pytest.mark.parametrize("hidden", [{"fill_opacity": 0}, {"render_mode": 3}])
def test_invisible_layer_is_not_a_title(hidden):
    with pdf.open() as doc:
        page = doc.new_page(width=960, height=540)
        page.insert_text((40, 70), "Invisible heading", fontsize=42, **hidden)
        page.insert_textbox((50, 170, 900, 400), "Body text. " * 25, fontsize=10)
        assert profile(page) is None
        page.insert_text((40, 90), "Visible heading", fontsize=20)
        assert profile(page) == pytest.approx(("Helvetica", 20, 40, 10))


def test_horizontal_heading_is_measured_in_rotated_display_coordinates():
    with pdf.open() as doc:
        page = doc.new_page(width=540, height=960)
        page.insert_text((70, 920), "Visible heading", fontsize=24, rotate=90)
        page.insert_textbox((170, 60, 410, 900), "Body text. " * 25, fontsize=10, rotate=90)
        page.set_rotation(90)
        font, size, x, body = profile(page)
        assert font == "Helvetica"
        assert (size, x, body) == pytest.approx((24, 40, 10))
