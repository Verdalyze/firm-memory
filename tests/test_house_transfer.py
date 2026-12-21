from scripts.research_house_transfer import role, prediction, title_boxes


def test_specific_nonvaluation_topics():
    assert role('process update') == 'process'
    assert role('industry overview') == 'market'
    assert role('management projections') == 'operations'
    assert role('dcf') is None
    assert role('valuation summary') is None


def test_group_issuer_and_abstain():
    rows = [('A','x','process',[1]),('B','x','process',[7]),('C','y','other',[10])]
    assert prediction(rows, rows[0], 'house') == [7]
    assert prediction(rows, rows[0], 'global') == [8.5]
    assert prediction(rows, rows[0], 'two') == [8.5]
    assert prediction(rows, rows[-1], 'house') == [4]
    assert prediction(rows + [rows[2]]*9, rows[0], 'global') == [8.5]


def test_ocr_requires_first_word_and_matching_heading():
    lines = ['5\t1\t1\t1\t1\t1\t25\t10\t60\t22\t92\tBusiness',
             '5\t1\t1\t1\t1\t2\t92\t10\t60\t22\t95\tUpdate']
    assert title_boxes('Business update',lines) == [(25,10,60,22),(92,10,60,22)]
    assert not title_boxes('Market update',lines)


def test_aspect_before_topic_when_joint_data_missing():
    rows=[('A','x','process',[1],True),('B','x','process',[7],False),
          ('C','x','other',[10],True)]
    assert prediction(rows,rows[0],'joint') == [10]
    assert prediction(rows,rows[0],'topic') == [7]
