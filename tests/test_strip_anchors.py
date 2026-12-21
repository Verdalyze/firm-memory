from scripts.strip_anchors import signals


def test_full_currency_token_and_decimals():
    assert signals('Offer of $ 1,210.00 per share', '1210.00') == (True, True, True)
    assert signals('Offer of $10.001 per share', '10.00') == (True, False, False)
    assert signals('Offer of $10.00. Approved', '10.00') == (True, True, True)
    assert signals('Offer of 10.00%', '10.00') == (True, False, False)


def test_window_does_not_validate_a_role():
    assert signals('Offer ' + 'x'*90 + ' $7.70', '7.70') == (True, True, False)
    assert signals('Previous proposal $7.70', '7.70') == (True, True, True)
    assert signals('Previous proposal $7.70', '7.71') == (False, False, False)
