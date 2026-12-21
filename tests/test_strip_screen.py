from scripts.strip_screen import score


def test_screen_distinguishes_single_method_from_summary():
    assert score("Discounted cash flow analysis. DCF. Implied price per share $7–9.") < 4
    assert score("Valuation Summary. DCF and trading comparables. $12.00.") >= 4
    assert score("Market prices", "football field") >= 4
    assert score("Historical trading prices") < 4


def test_secondary_cues_detect_missed_houlihan_lokey_title_and_footer():
    from scripts.strip_screen import supplemental
    assert supplemental('Financial Analyses Summary')
    assert supplemental('Exhibit 9 ' * 80 + ' Valuation Conclusion')
    assert not supplemental('Selected Trading Comparables')
