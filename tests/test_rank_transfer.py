import pytest

from scripts.rank_transfer import winner, analyze
from firm_memory.compose import WEIGHTS


def pick(chart=False, **changes):
    terms = dict.fromkeys(WEIGHTS, 0.)
    terms.update(changes)
    score = 1 - sum(terms[k] * w for k, w in WEIGHTS.items()) / sum(WEIGHTS.values())
    return ['example', round(score, 4), ['range'] if chart else [], terms]


def test_ablation_uses_all_picks_and_preserves_tie_order():
    picks = [pick(band=.04), pick(True, fill=.3), pick(True, fill=.1, band=.02)]
    assert winner(picks, ()) == 0
    assert winner(picks, ('fill',)) == 1
    assert winner(picks, ('fill','band')) == 0


def test_counts_gains_and_losses_separately():
    a = [pick(hole=.03), pick(True, fill=.08)]
    b = [pick(True, hole=.03), pick(fill=.08)]
    rows = [dict(content='x', family='y', frame=i, same=True, picks=p) for i,p in enumerate([a,b])]
    stats = analyze(rows, ('fill',))
    assert stats['gained'] == stats['lost'] == 1
    assert stats['families'] == 1
    with pytest.raises(ValueError):
        analyze(rows + rows, ())
    with pytest.raises(ValueError):
        analyze([dict(rows[0], same=False)], ())
    with pytest.raises(ValueError):
        analyze([dict(rows[0], picks=[pick(),pick()])], ())
    with pytest.raises(ValueError):
        analyze([dict(rows[0], picks=[pick(),['bad',0,['range'],None]])], ())


def test_refuses_unverified_scores_and_bad_penalties():
    picks = [pick(), pick(True, fill=.12)]
    picks[1][1] = 1.
    with pytest.raises(ValueError):
        analyze([dict(content='sample', family='case', frame=1, same=True, picks=picks)], ())
    for dropped in (('unknown',), tuple(WEIGHTS)):
        with pytest.raises(ValueError):
            winner(picks, dropped)
