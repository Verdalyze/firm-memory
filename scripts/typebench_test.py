from scripts.typebench import estimate, matched_height, Page


def test_earlier_pages_only():
    def p(cik, num, height, book="a", title="ABC"):
        return Page(cik, "house", book, num, title, 1.3, height, 1, 1)
    t = p(1, 3, 5)
    result = estimate([p(2, 1, 3), t, p(1, 4, 6), p(1, 1, 4, "b"),
                       p(1, 2, 2, title="XYZ")], t)
    assert result["global"] == 3
    assert result["first"] == 2
    assert result["distinct"] == 2


def test_title_first_line():
    def line(word, i, h=24):
        return f'5\t1\t1\t1\t1\t{i}\t{i * 80}\t50\t72\t{h}\t91\t{word}'
    assert matched_height("Market Growth Outlook", [line("Market",1),line("Growth",2),line("Outlook",3,70)]) == 24
    assert matched_height("Market Growth", [line("Growth",1),line("Market",2)]) is None
    assert matched_height("Market Growth", [line("Details",1),line("Market",2),line("Growth",3)]) is None


def test_dominant_band():
    from scripts.typebench import band
    assert band([0]*4 + [12]*26 + [0]*15 + [8]*10) == 26
    assert band([0, 2, 10, 15, 10, 1, 0]) == 5


def test_cross_book_and_caps():
    from scripts.typebench import adjusted
    assert adjusted('Growth', 24) == 24
    assert adjusted('Company', 30) == 24
    def page(cik, book, h):
        return Page(cik, "f", book, 1, "title", 1.5, h, h, "topic")
    target = page(1, "a", 11)
    scores = estimate([target, page(2, "b", 2), page(1, "c", 3)], target)
    assert scores['sibling'] == 3
    assert scores['hybrid'] == 2
