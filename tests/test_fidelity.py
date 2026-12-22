import struct

from firm_memory.fidelity import measure


def _bmp(path, w, h, ink_rows):
    """A white 24-bit BMP with black rows (top-down row indices) spanning columns w//4..3w//4."""
    stride = (w * 3 + 3) & ~3
    rows = []
    for y in range(h):
        row = bytearray(b"\xff" * stride)
        if y in ink_rows:
            row[(w // 4) * 3:(3 * w // 4) * 3] = b"\x00" * ((3 * w // 4 - w // 4) * 3)
        rows.append(bytes(row))
    data = b"".join(reversed(rows))  # BMP stores bottom-up
    head = struct.pack("<2sIHHI", b"BM", 54 + len(data), 0, 0, 54)
    info = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, len(data), 2835, 2835, 0, 0)
    path.write_bytes(head + info + data)
    return path


def test_measure_reads_ink_bbox_gap_bands_and_lower_share(tmp_path):
    ink = set(range(10, 20)) | set(range(30, 40))          # two text bands in the top half of a 100-row page
    m = measure(_bmp(tmp_path / "a.bmp", 80, 100, ink))
    assert abs(m["ink"] - 20 * 40 / (80 * 100)) < 1e-9
    assert m["dark"] == m["ink"]                              # black ink is also dark
    assert m["bbox"] == (0.25, 0.1, 0.75, 0.4)
    assert m["bands"] == 2
    assert abs(m["gap"] - 0.1) < 1e-9                        # rows 20..29: margins outside the inked area do not count
    assert m["lower"] == 0.0                                  # no ink below mid-page


def test_bands_count_the_busiest_third_so_side_by_side_columns_do_not_merge(tmp_path):
    w, h = 90, 60
    stride = (w * 3 + 3) & ~3
    rows = []
    for y in range(h):
        row = bytearray(b"\xff" * stride)
        if y % 6 < 2:                                        # left third: 10 short lines
            row[0:30 * 3] = b"\x00" * 90
        if 1 <= y % 12 < 8:                                  # right third: 5 lines that bridge the left gaps
            row[60 * 3:90 * 3] = b"\x00" * 90
        rows.append(bytes(row))
    data = b"".join(reversed(rows))
    head = struct.pack("<2sIHHI", b"BM", 54 + len(data), 0, 0, 54)
    info = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, len(data), 2835, 2835, 0, 0)
    (tmp_path / "b.bmp").write_bytes(head + info + data)
    assert measure(tmp_path / "b.bmp")["bands"] == 10


def _bands_bmp(path, w, h, bands):
    """White BMP; bands: [(y0, y1, (r, g, b))] filled across columns w//5..3w//4."""
    stride = (w * 3 + 3) & ~3
    rows = []
    for y in range(h):
        row = bytearray(b"\xff" * stride)
        for y0, y1, (r, g, b) in bands:
            if y0 <= y < y1:
                row[(w // 5) * 3:(3 * w // 4) * 3] = bytes([b, g, r]) * (3 * w // 4 - w // 5)
        rows.append(bytes(row))
    data = b"".join(reversed(rows))
    head = struct.pack("<2sIHHI", b"BM", 54 + len(data), 0, 0, 54)
    info = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, len(data), 2835, 2835, 0, 0)
    path.write_bytes(head + info + data)
    return path


def test_heading_finds_the_first_tall_line_near_the_top_and_its_core_colour(tmp_path):
    from firm_memory.fidelity import heading, heading_match
    page = _bands_bmp(tmp_path / "p.bmp", 100, 200, [(4, 5, (0, 0, 0)),          # a thin rule: ignored
                                                     (20, 30, (10, 40, 170)),   # title
                                                     (34, 39, (0, 0, 0)),       # subtitle: less ink
                                                     (120, 180, (0, 0, 0))])    # body: below the top 30%
    hd = heading(page)
    assert hd["top"] == 0.1 and hd["height"] == 0.05 and hd["color"] == (10, 40, 170)
    other = _bands_bmp(tmp_path / "q.bmp", 100, 200, [(24, 29, (0, 0, 0))])
    m = heading_match(page, other)
    assert abs(m["height_ratio"] - 0.5) < 1e-9 and abs(m["top_diff"] - 0.02) < 1e-9
    assert abs(m["color_dist"] - ((10 ** 2 + 40 ** 2 + 170 ** 2) ** 0.5 / 441.67)) < 1e-3


def _page(path, w, h, blocks):
    """White BMP; blocks: [(x0, y0, x1, y1, (r, g, b))] in pixels."""
    stride = (w * 3 + 3) & ~3
    rows = [bytearray(b"\xff" * stride) for _ in range(h)]
    for x0, y0, x1, y1, (r, g, b) in blocks:
        for y in range(y0, y1):
            rows[y][x0 * 3:x1 * 3] = bytes([b, g, r]) * (x1 - x0)
    data = b"".join(bytes(r) for r in reversed(rows))
    head = struct.pack("<2sIHHI", b"BM", 54 + len(data), 0, 0, 54)
    info = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, len(data), 2835, 2835, 0, 0)
    path.write_bytes(head + info + data)
    return path


def _house(path, rule_y=30, colour=(200, 30, 30), shift=0):
    w, h = 200, 150
    text = [(20 + shift, y, 120 + shift, y + 3, (0, 0, 0)) for y in range(60, 120, 8)]
    return _page(path, w, h, [(20, 10, 140, 20, (10, 40, 170)),          # title
                              (10, rule_y, 190, rule_y + 1, (0, 0, 0)),   # header rule
                              (10, 140, 190, 141, (0, 0, 0)),             # footer rule
                              (140, 60, 180, 110, colour), *text])        # brand-coloured bar, body lines


def test_features_read_rules_margins_lines_palette_and_edges(tmp_path):
    from firm_memory.fidelity import features
    f = features(_house(tmp_path / "a.bmp"))
    assert abs(f["top_rule"] - 30 / 150) < 1e-9 and abs(f["foot_rule"] - 140 / 150) < 1e-9
    assert f["rules_head"] == 1 and f["rules_foot"] == 1
    assert abs(f["margin_l"] - 0.05) < 1e-9 and abs(f["margin_r"] - 0.05) < 1e-9
    assert abs(f["line_h"] - 3 / 150) < 1e-9
    assert abs(f["title_h"] - 10 / 150) < 1e-9 and f["title_rgb"] == (10, 40, 170)
    assert abs(sum(f["palette"]) - 1) < 1e-9 and max(f["palette"]) > 0.5     # red bar dominates the chromatic ink
    assert f["left_align"] > 0.5                                             # body lines share one left edge
    assert len(f["rows"]) == 16 and abs(sum(f["rows"]) - 1) < 1e-9


def test_style_distance_sees_house_marks_and_ignores_body_layout(tmp_path):
    from firm_memory.fidelity import features, style_distance, layout_distance
    a = features(_house(tmp_path / "a.bmp"))
    moved = features(_house(tmp_path / "b.bmp", shift=30))                   # same house, body moved right
    other = features(_house(tmp_path / "c.bmp", rule_y=40, colour=(30, 160, 60)))
    assert style_distance(a, a) == 0 and layout_distance(a, a) == 0
    assert style_distance(a, moved) < style_distance(a, other)
    assert layout_distance(a, moved) > 0


def test_auc_and_floor_to_ceiling_share():
    from firm_memory.fidelity import auc, progress
    assert auc([1, 2], [3, 4]) == 1.0 and auc([3, 4], [1, 2]) == 0.0 and auc([1], [1]) == 0.5
    assert round(progress(0.2, ceiling=0.2, floor=0.6), 9) == 100 and progress(0.6, ceiling=0.2, floor=0.6) == 0
    assert round(progress(0.4, ceiling=0.2, floor=0.6), 9) == 50


def _feat(**kw):
    """A style feature dict with every v1 and v2 key; kw overrides."""
    f = {"title_top": 0.1, "title_h": 0.05, "title_rgb": (0, 0, 0), "top_rule": 0.2, "foot_rule": 0.9, "rules_head": 1,
         "rules_foot": 1, "margin_l": 0.05, "margin_r": 0.05, "line_h": 0.016, "chroma": 0.05, "left_align": 0.5,
         "palette": [1.0] + [0.0] * 23, "gap": 0.03, "row_fill": 0.9, "body_bottom": 0.877}
    return {**f, **kw}


def test_v2_ignores_line_height_and_rules_but_v1_does_not():
    from firm_memory.fidelity import style_distance
    a, b = _feat(), _feat(line_h=0.03, rules_head=3, foot_rule=None)
    assert style_distance(a, b) > 0                       # v1 (default) sees them
    assert style_distance(a, b, version=2) == 0.0


def test_v2_penalises_an_empty_band_and_a_short_body_that_v1_ignores():
    from firm_memory.fidelity import SCALE_V2, style_distance
    a, shrunk = _feat(), _feat(gap=0.25, row_fill=0.2, body_bottom=0.65)
    assert style_distance(a, shrunk) == 0.0
    assert style_distance(a, shrunk, version=2) == 3 / 11  # three terms at the 3-spread cap, of 9 + colour + palette
    assert style_distance(a, shrunk, {"gap": 1.0}, version=2) < 3 / 11 and set(SCALE_V2) >= {"gap", "body_bottom"}
