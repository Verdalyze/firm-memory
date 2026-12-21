from scripts.reference_book import filing, changes, prepare
import pytest


def test_filing_preserves_order_and_text(tmp_path):
    for i in [2, 10]:
        (tmp_path / f'{i}.jpg').write_bytes(bytes([i]))
    path = tmp_path/'exhibit.htm'
    path.write_text(''.join(f'<img src="{i}.jpg"><div class="slideTextFrame">A &amp; B <b>${i}</b></div>' for i in [10,2]))
    pages = filing(path)
    assert [p["text"] for p in pages] == ["A & B $10", "A & B $2"]
    assert pages[0]["image"] == "10.jpg"
    path.write_text('<img src="2.jpg"><img src="10.jpg"><div class="slideTextFrame">Only one</div>')
    with pytest.raises(ValueError):
        filing(path)


def test_no_unmapped_or_empty_pages(tmp_path):
    p = tmp_path/'exhibit.htm'
    (tmp_path/'1.jpg').write_bytes(b'jpeg')
    p.write_text('<img src="1.jpg"><div class="slideTextFrame">Price $9</div>')
    with pytest.raises(ValueError):
        prepare(p, [2])
    p.write_text('<img src="1.jpg"><div class="slideTextFrame"> </div>')
    with pytest.raises(ValueError):
        prepare(p, [1])


def test_units_and_no_false_precision():
    assert changes('Range $6.19 to $7.23 at 10.25x', '$6.19 to $7.23 at 10.25%') == {
        "check_omissions": ["10.25x"], "check_additions": ["10.25%"]}


def test_review_blocks_changed_reference(tmp_path):
    p = tmp_path/'exhibit.htm'
    image = tmp_path/'1.jpg'
    image.write_bytes(b'jpeg')
    p.write_text('<img src="1.jpg"><div class="slideTextFrame">$9.00</div>')
    book = prepare(p, [1])
    image.write_bytes(b'changed')
    from scripts.reference_book import review
    with pytest.raises(ValueError, match="differs"):
        review(book, prepare(p, [1]), tmp_path)


@pytest.mark.parametrize('separator', ['page-break-before:always', 'break-before: page', 'page-break-after: always'])
def test_print_boundaries_keep_adjacent_white_text_on_its_page(tmp_path, separator):
    path = tmp_path/'exhibit.htm'
    for name in ['a.jpg', 'b.jpg']:
        (tmp_path / name).write_bytes(b'jpg')
    path.write_text(f'''<p>Exhibit</p><font color="#FFFFFF">First &amp; <b>Co</b></font><img src="a.jpg">
        <div style="{separator}"></div><img src="b.jpg">
        <p style="font-size:1pt;color:White">Second<br>case</p>''')
    assert [p['text'].strip() for p in filing(path)] == ['First & Co', 'Second\ncase']


def test_missing_or_ambiguous_pages_block_generation(tmp_path):
    path = tmp_path/'exhibit.htm'
    (tmp_path/'a.jpg').write_bytes(b'jpg')
    image = '<img src="a.jpg">'
    white = '<p style="color:white">Reference</p>'
    split = '<div style="break-before:page"></div>'
    for markup in [image+image+white, image+white+split+image, image+white+split+white,
                   image+'<p style="background-color:white">Decoration</p>', image+white+split+image+white]:
        path.write_text(markup)
        with pytest.raises(ValueError):
            filing(path)


def test_private_draft_notes_are_flagged_but_archived_unchanged(tmp_path):
    p = tmp_path/'exhibit.htm'
    (tmp_path/'x.jpg').write_bytes(b'jpg')
    raw = 'Offer $16.50\noPV of FSP should be 15.20 – 22.28\nTBU – update source'
    p.write_text(f'<img src="x.jpg"><p style="color:white">{raw}</p>')
    page = prepare(p, [1])['pages'][0]
    assert page['text'] == raw
    assert page['review_lines'] == [2, 3]


def test_reference_tokens_ignore_unit_spacing_without_changing_values():
    assert changes('$ 9.00 10.5 x 12\u00a0% $ 1,001', '$9.00 10.5x 12% $1,001') == {
        'check_omissions': [], 'check_additions': []}
    assert changes('$9.01', '$9.10')['check_additions'] == ['$9.10']
    assert changes('Revenue 12 years', 'Revenue 12 xylophones')['check_additions'] == []


def test_unit_matching_does_not_join_rows():
    assert changes('footnote 1\n% of revenue', '')['check_omissions'] == []
