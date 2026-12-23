import json
from itertools import permutations

import pytest

from firm_memory.style_extract import CAP, title_support


def page(**changes):
    title = dict(position='top', stroke=.14, x=.03, top=.04, color='123456', cap=.02, lines=1)
    return {'name': 'private filename', 'title': {**title, **changes}}


def test_individually_common_properties_can_have_no_joint_support():
    rows = [page(position='side', column=.3), page(stroke=.18), page(x=.105),
            page(top=.14), page(color='FF0000')]
    result = title_support(rows)
    assert result['profile'] == dict(position='top', bold=False, x=.03, top=.04, color='123456',
                                     size=round(.02 / CAP, 4))
    for key in ('position', 'bold', 'x', 'top', 'color'):
        assert result['fields'][key] == {'observed': 5, 'matched': 4}
    assert result['joint'] == 0 and result['complete'] == 5
    assert all(title_support(order) == result for order in permutations(rows))


def test_reviewed_evidence_collapses_copies_before_estimating_the_profile():
    side = page(position='side', column=.27)
    rows = [side, dict(side, name='other'), side, page(), page()]
    naive = title_support(rows)
    assert naive['independence'] == 'unavailable' and naive['profile']['position'] == 'side'
    assert naive['joint'] == 3
    report = title_support(rows, evidence_ids=['copy'] * 3 + ['b', 'c'])
    assert report['independence'] == 'reviewed_ids'
    assert (report['observations'], report['duplicates'], report['units']) == (5, 2, 3)
    assert report['profile']['position'] == 'top' and report['joint'] == 2


@pytest.mark.parametrize('ids', [[], ['x'], ['x', ''], ['x', None], ['x', 'x'], ['x', 'y', 'z'], 'xy'])
def test_ids_must_be_present_aligned_and_consistent(ids):
    with pytest.raises(ValueError):
        title_support([page(), page(stroke=.19)], evidence_ids=ids)


def test_absent_titles_and_partial_fields_are_visible():
    report = title_support([page(), {'title': None}, {'title': {'x': .032}}, {}])
    assert (report['observations'], report['complete'], report['incomplete'], report['joint']) == (4, 1, 3, 1)
    assert report['fields']['x'] == dict(observed=2, matched=2)
    assert report['fields']['top'] == dict(observed=1, matched=1)
    empty = title_support([])
    assert not empty['profile'] and empty['joint'] == empty['complete'] == 0
    assert {'font', 'italic', 'case', 'max_lines', 'position', 'bold', 'size'} <= set(empty['unmeasured'])


def test_privacy_and_defaults():
    row = page(text='private title', font='private font', italic=True)
    report = title_support([dict(row, slug='private slug')], evidence_ids=['private id'])
    assert 'private' not in json.dumps(report)
    assert set(report['unmeasured']) == {'font', 'italic', 'case', 'max_lines'}
    assert not set(report['unmeasured']).intersection(report['profile'])
    bad = page(color='private color', x='private x', position='private direction', cap=float('nan'))
    result = title_support([bad])
    assert 'private' not in json.dumps(result, allow_nan=False)
    assert result['complete'] == result['joint'] == 0


def test_side_column_and_flush_and_tie_directions():
    rows = [page(position='side', column=.28), page(position='side'), page(flush=False, stroke=.19)]
    report = title_support(rows)
    assert report['profile']['column'] == .28 and report['joint'] == 1
    assert report['fields']['top']['matched'] == 2
    assert report['nonflush'] == 1
    tie = title_support([rows[0], rows[2]])
    assert tie['profile']['position'] == 'top' and tie['profile']['bold'] is True
    assert 'column' not in tie['profile'] and tie['joint'] == 0


def test_tolerance_uses_unrounded_median():
    rows = [page(), page(), page(top=.0459, x=.0399, cap=.0215999, color='123457'), page(cap=.0216001)]
    report = title_support(rows + [page()])
    assert report['joint'] == 4


@pytest.mark.parametrize('invalid', [True, '.14', float('nan'), float('inf'), -1, 10**500])
def test_geometry_accepts_only_finite_normalized_numbers(invalid):
    report = title_support([page(x=invalid, stroke=invalid, cap=invalid)])
    assert report['size_unit'] == 'em/page_height'
    assert {'size', 'x', 'bold'} <= set(report['unmeasured'])
    assert report['joint'] == 0


def test_conflict_does_not_echo_ids_or_values():
    with pytest.raises(ValueError) as exc:
        title_support([page(stroke=.13), page(stroke=.15)], evidence_ids=['private', 'private'])
    assert 'private' not in str(exc.value)


def test_measured_line_counts_must_agree_even_though_line_limit_is_a_policy():
    with pytest.raises(ValueError):
        title_support([page(lines=1), page(lines=2)], evidence_ids=['a', 'a'])


def test_side_column_cannot_come_from_an_unrelated_top_title():
    rows = [page(position='side'), page(position='side'), page(column=.22)]
    result = title_support(rows)
    assert 'column' in result['unmeasured'] and result['joint'] == 0
