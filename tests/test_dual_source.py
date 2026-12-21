from scripts.research_dual_source import reconcile


def test_conflicts_and_unknowns():
    assert reconcile('support', 'flag') == 'conflict'
    assert reconcile('absent_value', 'flag') == 'flag'
    assert reconcile('support', 'absent_label') == 'support'
    assert reconcile('tie', 'absent_label') == 'unknown'
    assert reconcile('flag', 'flag') == 'flag'


def test_incomplete_anchor_is_not_a_match():
    from scripts.research_dual_source import guarded
    claim = 'DCF $10.60 to $14.80\nTrading peers $5.70 to $9.00'
    assert guarded('Trading $5.70 $9.00 DCF $10.60 $14.80', claim) == 'absent_label'
    assert guarded('Trading peers $5.70 $9.00 DCF $10.60 $14.80', claim) == 'support'
