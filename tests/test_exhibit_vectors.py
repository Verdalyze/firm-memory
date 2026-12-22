from scripts.exhibit_vectors import compare


def marks(fills, dx=0):
    return [((i * 20 + dx, 20, i * 20 + 10 + dx, 40), color) for i, color in enumerate(fills)]


def test_palette_substitution_and_translation_keep_series():
    assert compare(marks("abbac"), marks("xyyxz", 3)[::-1]) == "same groups"


def test_local_swap_and_palette_collapse_break_series():
    assert compare(marks("abbac"), marks("babac")) == "fill groups changed"
    assert compare(marks("abbac"), marks("aaaac")) == "fill groups changed"


def test_singleton_color_swap_is_ambiguous():
    assert compare(marks("abc"), marks("bac")) == "same groups"


def test_missing_or_resized_mark_breaks_geometry():
    baseline = marks("abb")
    assert compare(baseline, marks("ab")) == "geometry changed"
    assert compare(baseline, [*baseline[:2], ((40, 19, 50, 40), "b")]) == "geometry changed"


def test_empty_extraction_cannot_pass():
    assert compare([], []) == "no marks"
    assert compare(marks("ab"), []) == "no marks"


def test_office_split_edge_and_browser_rectangles_are_equivalent():
    from types import SimpleNamespace
    from scripts.exhibit_vectors import marks as extract

    box = (5, 10, 25, 40)
    corners = [(15, 10), (25, 10), (25, 40), (5, 40), (5, 10), (15, 10)]
    edges = [("l", a, b) for a, b in zip(corners, corners[1:])]
    page = SimpleNamespace(rect=(0, 0, 100, 100))
    for items in (edges, [("re", box, 1)]):
        page.get_drawings = lambda: [{"fill": (1, 0, 0), "items": items, "rect": box}]
        assert list(extract(page)) == [(box, (1, 0, 0))]
    for bad in (edges[:-1], edges[::-1], [*edges, *edges], [("l", (5, 10), (25, 40))]):
        page.get_drawings = lambda: [{"fill": (1, 0, 0), "items": bad, "rect": box}]
        assert not list(extract(page))


def test_background_and_unfilled_shapes_do_not_count():
    from types import SimpleNamespace
    from scripts.exhibit_vectors import marks as extract

    page = SimpleNamespace(rect=(0, 0, 960, 540))
    page.get_drawings = lambda: [
        {"fill": (1, 1, 1), "items": [("re", (0, 0.001, 960.01, 539.98), 1)]},
        {"fill": None, "items": [("re", (2, 2, 8, 9), 1)]},
    ]
    assert compare(extract(page), extract(page)) == "no marks"


def test_rendered_pdf_round_trip():
    import pytest
    from scripts.exhibit_vectors import marks as extract

    pdf = pytest.importorskip("pymupdf")
    colors = {"r": (1, 0, 0), "b": (0, 0, 1)}

    def export(fills):
        with pdf.open() as doc:
            page = doc.new_page()
            for box, key in marks(fills):
                page.draw_rect(box, color=None, fill=colors[key])
            data = doc.tobytes()
        with pdf.open(stream=data, filetype="pdf") as doc:
            return list(extract(doc[0]))

    original = export("rbbr")
    assert compare(original, export("brrb")) == "same groups"
    assert compare(original, export("brbr")) == "fill groups changed"
