from scripts.design_heading import evidence
from scripts.heading_transfer import choose_subject, corrections, embedded_style, sample


def spans(baseline=36, x=215, color=0xCB3102):
    def unit(contents, x, end, y, color, size=19):
        return {"text": contents, "origin": (x, y), "size": size, "bbox": (x, y-size, end, y+1),
                "alpha": 255, "color": color, "flags": 0, "char_flags": 8, "font": "SubsetDisplay"}
    return evidence([unit("Subject |", 10, 214, 36, 0x121212), unit("Long title", x, 540, baseline, color),
                     unit("Old content", 24, 412, 146, 0, 10)], 720, 405)


def test_header_color_change_needs_repeated_baseline_and_neighbors():
    a = spans()
    title = a[0]
    assert choose_subject([a, spans()], 0, title) == a[1]
    assert choose_subject([a], 0, title) == title
    assert choose_subject([[*a, *a]], 0, title) == title
    for b in [spans(x=260), spans(baseline=62), spans(color=0x121212), spans(color=0x334466)]:
        assert choose_subject([a, b], 0, title) == title
    assert choose_subject([a, []], 1, None) is None


def test_embedded_face_confirmed_by_postscript_and_unambiguous_weight():
    style = spans()[0]
    rows = [("ABCDEF+Display", 800), ("ZYXWVU+Display", 800)]
    face = embedded_style(style, rows)
    assert face["face"] == "Display" and face["bold"] and face["weight"] == 800
    assert not face["pdf_bold"] and not style["bold"]
    mismatch = embedded_style(style, [("OtherFace", 600)])
    assert mismatch["face"] == "SubsetDisplay" and not mismatch["bold"]
    assert embedded_style(style, [("ABCDEF+Display", 800), ("Display", 300)])["weight"] is None
    assert embedded_style(style, [("Display", None)])["bold"] == style["bold"]
    assert embedded_style(style, [])["face"] == style["face"]
    assert embedded_style(None, []) is None


def test_fallbacks_and_duplicate_positions():
    assert sample(10) == [3, 4, 5, 8]
    assert sample(11) == [3, 4, 6, 9]
    assert sample(2) == [2]
    assert not sample(1)
    r = corrections([[], []], 0, {})
    assert not any(r.values())
    r = corrections([spans(), spans()], 0, {"SubsetDisplay": [("Display", 800)]})
    assert r["geometry"]["x"] == r["prefix"]["x"] < r["joint"]["x"]
    assert r["geometry"]["x"] == r["weight"]["x"]
    assert r["split"]["x"] == r["joint"]["x"]
    assert not r["geometry"]["bold"] and r["joint"]["bold"]
    assert all("letters" not in r[k] for k in ("split", "weight", "geometry", "joint"))
