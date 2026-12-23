import hashlib

import pytest

from scripts.layout_glyphs import glyph_view, pattern, run


def test_only_numeric_patterns_carry_over():
    assert pattern("Euler€3.56,071%") == "xxxxx€0.00,000%"
    assert pattern("(2.5x)") == "(0.0x)"
    assert pattern("Secret") == pattern("Bishop")
    assert pattern("3.4") != pattern("3,4")


def test_geometric_treatments_use_neither_word_nor_its_actual_length():
    pytest.importorskip("pymupdf")
    image = pytest.importorskip("PIL.Image")
    canvas = image.new("RGB", (400, 200), "white")
    def draw(token, seed):
        return glyph_view(canvas, [(22, 33, 160, 60, token)], seed).tobytes()

    assert draw("Alpha", 17) == draw("3.45%", 17) == draw(None, 17)
    assert draw("Alpha", 17) != draw("Alpha", 43)
    assert draw("Alpha", 17) != canvas.tobytes()
    assert draw("Alpha", None) != draw("3.45%", None)
    assert canvas.getbbox() == (0, 0, 400, 200)


def test_full_run_preserves_position_and_refuses_a_changed_source(tmp_path):
    pm = pytest.importorskip("pymupdf")
    pytest.importorskip("PIL")
    with pm.open() as source:
        p = source.new_page(width=240, height=120)
        p.insert_text((33, 25), "Example +4.3%")
        p.set_rotation(90)
        path = tmp_path / "page.pdf"
        source.save(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = tmp_path / "labels" / "positions.csv"
    manifest.parent.mkdir()
    manifest.write_text(f"sha256,file,page\n{digest},page.pdf,1\n")
    rows = list(run(manifest, lambda im: [im.size]))
    assert rows[0] == {"blank": [(1280, 720)]}
    assert [r["view"] for r in rows[1:]] == ["original", "erased", "bars", "seed17", "seed43", "pattern"]
    assert all(r["page"] == 1 and r["residual"] == 0 and r["detections"] == [(720, 1440)] for r in rows[1:])
    assert len({r["pixels"] for r in rows[1:]}) == 6
    assert rows == list(run(manifest, lambda im: [im.size]))
    manifest.write_text(manifest.read_text() + f"{digest},page.pdf,1\n")
    with pytest.raises(ValueError, match="duplicate"):
        list(run(manifest, lambda im: []))
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed"):
        list(run(manifest, lambda im: []))
