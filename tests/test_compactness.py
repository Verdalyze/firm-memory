from firm_memory import compactness as cm


def blank(w=200, h=120):
    return [bytearray(w) for _ in range(h)]


def ink(m, x0, y0, x1, y1):
    for y in range(y0, y1):
        for x in range(x0, x1):
            m[y][x] = 1
    return m


def page_two_panels():
    """Title at the top, two side-by-side blocks, a footnote line at the bottom."""
    m = blank()
    ink(m, 10, 4, 150, 10)      # title
    ink(m, 10, 30, 95, 100)     # left panel
    ink(m, 105, 30, 190, 100)   # right panel
    ink(m, 10, 112, 120, 115)   # footnote
    return m


def test_mask_of_reads_ink_rule_from_bgr_rows():
    # 2 x 1 BGR image: a white pixel and a dark one
    img = (2, 1, [bytes([255, 255, 255, 10, 10, 10])], 3)
    assert cm.mask_of(img) == [bytearray([0, 1])]


def test_content_frame_drops_title_and_footer_zones():
    f = cm.content_frame(page_two_panels())
    x0, y0, x1, y1 = f["frame"]
    assert f["title"] and f["footer"]
    assert abs(y0 - 30 / 120) < 0.02 and abs(y1 - 100 / 120) < 0.02
    assert abs(x0 - 10 / 200) < 0.01 and abs(x1 - 190 / 200) < 0.01
    assert abs(f["outer margin"] - (1 - (180 * 111) / (200 * 120))) < 0.01


def test_content_frame_falls_back_to_fixed_band_without_zones():
    m = ink(blank(), 0, 0, 200, 120)  # solid page: no gaps
    f = cm.content_frame(m)
    assert not f["title"] and not f["footer"]
    assert f["frame"][1] == cm.TOP and f["frame"][3] == cm.BOTTOM


def test_xy_cut_finds_side_by_side_panels():
    m = page_two_panels()
    boxes, first = cm.panels(m, (10, 30, 190, 100), gap=0.025)
    assert len(boxes) == 2 and first == "side by side"
    assert sorted(b[0] for b in boxes) == [10, 105]


def test_xy_cut_keeps_one_panel_when_gaps_are_small():
    m = blank()
    for y in range(30, 100, 4):        # text lines 2 px apart: one block
        ink(m, 10, y, 190, y + 2)
    boxes, first = cm.panels(m, (10, 30, 190, 100), gap=0.025)
    assert len(boxes) == 1 and first == "single"


def test_space_separates_between_and_inside_panels():
    s = cm.measure(page_two_panels(), gap=0.025)
    assert s["panels"] == 2
    assert 0.0 < s["between"] < 0.1           # only the 10 px gutter
    assert s["inside empty"] == 0.0            # solid panels
    full = blank()
    ink(full, 10, 4, 150, 10)
    ink(full, 10, 30, 190, 32)                 # one thin rule, then nothing
    ink(full, 10, 98, 190, 100)
    ink(full, 10, 112, 120, 115)
    sparse = cm.measure(full, gap=0.025)
    assert sparse["frame empty"] > 0.8


def test_detail_counts_numbers_per_area_and_type_scale():
    words = [("Revenue", 0.1, 0.30, 0.2, 0.32), ("1,234.5", 0.3, 0.30, 0.4, 0.32),
             ("12%", 0.5, 0.30, 0.6, 0.32), ("12%", 0.7, 0.30, 0.8, 0.32),
             ("Title", 0.1, 0.05, 0.3, 0.09)]  # outside the frame: ignored
    d = cm.detail(words, (0.05, 0.25, 0.95, 0.85))
    assert d["words"] == 4 and d["numbers"] == 3 and d["distinct numbers"] == 2
    assert abs(d["type scale"] - 0.02) < 1e-9
    area = 0.9 * 0.6
    assert abs(d["numbers per 10%"] - 3 / (area / 0.1)) < 1e-9
    assert abs(d["type to room"] - 0.02 / (area / 4) ** 0.5) < 1e-9


def test_check_flags_empty_and_enlarged_pages_only_beyond_thresholds():
    th = {"peer": {"frame empty": 0.30, "numbers per 10%": 8.0, "type scale": 0.025}}
    ok = {"role": "peer", "frame empty": 0.10, "numbers per 10%": 20.0, "type scale": 0.015}
    assert cm.check(ok, th) == []
    bad = {"role": "peer", "frame empty": 0.45, "numbers per 10%": 3.0, "type scale": 0.03}
    assert set(cm.check(bad, th)) == {"too empty", "too little data", "enlarged type"}
    assert cm.check({**bad, "role": "unknown"}, th) == []  # no threshold, no flag


def test_footnote_markers_must_resolve():
    body = ["Revenue (1)", "EBITDA(2)", "Margin"]
    notes = ["(1) Excludes one-off items."]
    assert cm.unresolved_footnotes(body, notes) == ["2"]
    assert cm.unresolved_footnotes(["Revenue (1)"], ["(1) Source: filings."]) == []
    # several notes run together in one footnote paragraph
    assert cm.unresolved_footnotes(["A (1)", "B (2)"], ["Note: x. (1) First. (2) Second."]) == []


def test_market_pages_need_an_as_of_date():
    assert cm.missing_as_of(["Share price $12.30", "EV / EBITDA 8.5x"])
    assert not cm.missing_as_of(["Share price $12.30", "Market data as of November 6, 2026"])
    assert not cm.missing_as_of(["Revenue 1,200", "Margin 12%"])  # no market data, nothing to date


def test_default_thresholds_have_no_judgement_check():
    assert all("frame empty" not in t for t in cm.THRESHOLDS.values())
    m = {"role": "time series", "frame empty": 0.9, "numbers per 10%": 1.0, "type scale": 0.01}
    assert cm.check(m) == ["too little data"]
