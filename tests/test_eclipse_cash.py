import pytest

from scripts.eclipse_cash import audit, bridge, growth_check, read_rows


def test_rounded_endpoints_can_disagree_with_displayed_rate():
    result = growth_check(100, 110, 1, 10.4)
    assert result["compatible"] and result["point_pct"] == 10
    assert not growth_check(100, 110, 1, 12)["compatible"]


def test_five_intervals_not_six_year_labels():
    assert growth_check(1000, 1611, 5, 10)["compatible"]
    assert not growth_check(1000, 1611, 6, 10)["compatible"]


def test_smaller_use_of_cash_is_not_a_release():
    rows = {"nopat": [40, 50], "addback": [5, 6], "capex": [-4, -5], "nwc": [-15, -5], "ufcf": [26, 46]}
    result = bridge(rows, 1)
    assert result["nwc_change"] == 10 and result["nwc_share_pct"] == 50
    assert result["nwc_cash_flow"] == -5
    rows["nwc"][1] = 5
    with pytest.raises(ValueError, match="cash"):
        bridge(rows, 1)


def test_missing_year_is_rejected():
    with pytest.raises(ValueError):
        read_rows("Revenue $1 $2 $3 $4 $5 20.0%")


def test_rounded_cash_bridge_keeps_reported_total_and_residual():
    rows = {"nopat": [40, 50], "addback": [5, 6], "capex": [-4, -5], "nwc": [-15, -5], "ufcf": [27, 48]}
    result = bridge(rows, 1)
    assert result["current_residual"] == 2
    assert result["rounding_change"] == 1
    assert result["ufcf_change"] == 21
    rows["ufcf"][1] += 1
    with pytest.raises(ValueError, match="cash"):
        bridge(rows, 1)


def test_cash_conversion_uses_adjusted_denominator_and_flat_cash_has_no_share():
    text = "2025A(1) 2026P(1) 2027P 2028P 2029P 2030P "
    for label, value in [
        ("Revenue", 500),
        ("Adjusted EBITDA", 200),
        ("EBITDA", 160),
        ("EBIT", 130),
        ("Profit After Tax", 100),
    ]:
        text += label + f" ${value}" * 6 + " 0.0% "
    text += "(+) D&A" + " 30" * 6 + " CapEx" + " (20)" * 6
    text += " Net Working Capital" + " (10)" * 6 + " Unlevered Free Cash Flow" + " $100" * 6 + " 0.0%"
    forecast = audit(text)["years"][2027]
    assert forecast["ufcf_over_adjusted_ebitda_pct"] == 50
    assert forecast["bridge_usdm"]["nwc_share_pct"] is None
