from scripts.exchange_market import retrieve


def test_unaffected_literal_is_dated():
    doc = 'The closing stock price of $4.91 per share (the “Unaffected Stock Price”) as of December 18, 2024.'
    for mode in range(3):
        assert retrieve(doc, mode)['pair'] == ('2024-12-18', '4.91')


def test_offer_and_wrong_units_do_not_become_market_quotes():
    doc = ('The $9.00 offer was an 83% premium over the unaffected closing price on December 18, 2024. '
           'The low was $4.91 and market value was $120 million.')
    assert retrieve(doc, 2)['pair'] is None


def test_date_join_cannot_cross_years():
    cue = 'The premium to the unaffected closing price on May 8, 2025 was 14.7%. '
    other = 'We used the closing price of $12.82 on May 8, 2024.'
    direct = 'The closing price of the common stock of $14.38 on May 8, 2025.'
    assert retrieve(cue + other, 2)['pair'] is None
    assert retrieve(cue + other + ' ' + direct, 1)['pair'] is None
    assert retrieve(cue + other + ' ' + direct, 2)['pair'] == ('2025-05-08', '14.38')


def test_same_day_conflicting_closes_require_review():
    doc = ('Unaffected closing price of $14.38 on May 8, 2025. '
           'Unaffected closing price of $12.25 on May 8, 2025.')
    assert retrieve(doc, 2)['pair'] is None
