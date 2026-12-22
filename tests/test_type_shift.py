from scripts.type_shift import contrast, title


def test_dark_field_preserves_light_marks():
    assert contrast(bytes([30, 32, 225, 210, 35]), b"11111") == bytes([0, 0, 1, 1, 0])
    assert contrast(bytes([255, 255, 90]), b"001") == b"001"


def test_abstain_on_flat_band():
    from firm_memory.style_extract import Page

    page = Page.__new__(Page)
    page.w = 960
    page.h = 540
    page.L = [bytes([25] * 960)] * 60 + [bytes([255] * 960)] * 480
    page.ink = [bytes([1] * 960)] * 60 + [bytes(960)] * 480
    assert title(page, True, True, True) is None


def test_native_hint_is_required_and_does_not_force_match():
    from scripts.type_shift import matches

    assert not matches(None, [(0.1, 0.05)])
    assert not matches((0.1, 0.05), [None, (0.1, 0.08)])
    assert matches((0.1, 0.05), [(0.1, 0.08), (0.1, 0.052)])
