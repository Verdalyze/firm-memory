import pytest

from scripts.capital_bridge import reconcile


def test_separate_rounding_from_bridge_error():
    levels, rounding = reconcile([(866, 592, 275), (889, 667, 221)], [(-53, 76)])
    assert levels == [(866, 813, 889)]
    assert rounding == [1, -1]


@pytest.mark.parametrize(
    "balances,moves",
    [
        ([(866, 592, 275), (889, 667, 221)], [(-53, 75)]),
        ([(866, 592, 277), (889, 667, 221)], [(-53, 76)]),
        ([(866, 592, 275), (889, 667, 221)], []),
        ([(866, 592, 275), (889, 667, 221)], [(-870, 893)]),
    ],
)
def test_reject_nonreconciling_or_missing_inputs(balances, moves):
    with pytest.raises(ValueError):
        reconcile(balances, moves)
