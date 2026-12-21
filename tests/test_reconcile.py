from fractions import Fraction

import pytest

from scripts.research_reconcile import reconcile, rows


def test_shared_metric_can_fail_even_when_each_cell_fits():
    # A displayed 10 allows 9.5 to 10.5. These cells need disjoint pieces.
    result = reconcile(["10", "20"], "10", ["1.04x", "1.94x"])
    assert result["cell_conflicts"] == []
    assert not result["compatible"]


def test_precision_and_negative_premiums():
    assert reconcile(["9", "11"], "10.00", ["(10%)", "10%"])["compatible"]
    assert reconcile(["9"], "10", ["(9%)"])["compatible"]
    assert reconcile(["9"], "10.00", ["(9%)"])["cell_conflicts"] == [1]


def test_exact_price_and_conservative_ties():
    result = reconcile(["9.00"], "8.00", ["13%"])
    assert result["compatible"]
    assert Fraction(result["upper"]) == 8


def test_reject_invalid_rows():
    with pytest.raises(ValueError):
        reconcile(["10"], "2", ["5x", "5x"])
    with pytest.raises(ValueError):
        reconcile(["10", "10"], "2", ["5x", "5%"])
    with pytest.raises(ValueError):
        rows("Offer price $1.00 $2.00")


def test_sensitivity_reader_rejects_extra_cells_and_duplicate_labels():
    header = "Purchase Price Metric $10.00 $11.00 $12.00 $13.00 $14.00"
    body = " Premium to Current Price $10.00 0% 10% 20% 30% 40%"
    body += "".join(f" Price / {year}E PF EPS $2.00 5x 5.5x 6x 6.5x 7x"
                   for year in range(2020, 2024))
    assert len(rows(header + body)) == 5
    with pytest.raises(ValueError):
        rows(header + body + " 8x")
    with pytest.raises(ValueError):
        rows(header + body.replace("2021", "2020"))
