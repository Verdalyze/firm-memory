from scripts.h25_selection import choose, evaluate


def test_ties_and_weak_margins_abstain():
    assert choose([.3, .3], 0) is None
    assert choose([.3, .35], .1) is None
    assert choose([.4, .3], .1) == 1


def test_held_out_scores_and_ties_not_counted_as_losses():
    # First pass picks A, second pass prefers B. Equal scores for the other task.
    result = evaluate([([.2, .6], [.7, .4]), ([.2, .4], [.3, .3]), ([.4, .4], [.2, .6])], 0)
    assert (result['selected'], result['reversed'], result['tie']) == (2, 1, 1)
    assert round(result['replay_gain'], 4) == -.15
    assert round(result['apparent_gain'], 4) == .3
