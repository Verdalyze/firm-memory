from conftest import read
from firm_memory.edgar import (Filing, filing_base_url, parse_exhibit_images,
                               parse_filing_index, parse_form_idx)


def test_form_idx_keeps_only_13e3():
    fs = parse_form_idx(read("form.idx"))
    assert [f.form for f in fs] == ["SC 13E3", "SC 13E3/A"]
    assert fs[0].cik == "1606745" and fs[0].accession == "0001104659-25-005457"
    assert fs[0].company == "Liberty TripAdvisor Holdings, Inc." and fs[0].date == "2025-01-23"


def test_base_url():
    f = Filing("SC 13E3", "X", "1606745", "2025-01-23", "0001104659-25-005457")
    assert filing_base_url(f) == "https://www.sec.gov/Archives/edgar/data/1606745/000110465925005457"


def test_filing_index_finds_c_exhibits():
    ex = parse_filing_index(read("filing-index.htm"))
    assert ("tm251763d2_ex99-c2.htm", "EX-99.(C)(2)") in ex
    assert all("(C)" in t.upper() or "99.C" in t.upper() for _, t in ex)


def test_exhibit_images_in_order():
    assert parse_exhibit_images(read("exhibit.htm")) == [
        "tm251763d2_ex99-c2img001.jpg", "tm251763d2_ex99-c2img002.jpg", "tm251763d2_ex99-c2img003.jpg"]


def test_exhibit_without_images():
    assert parse_exhibit_images("<html><p>Fairness opinion letter</p></html>") == []


def test_subject_company_from_filing_index():
    from firm_memory.edgar import parse_subject
    assert parse_subject(read("filing-index.htm")) == ("Liberty TripAdvisor Holdings, Inc.", "1606745")
    assert parse_subject("<html>no header</html>") is None


def test_nordstrom_exhibit_family_excludes_commitment_letters():
    labels = ["EX-16.BI", "EX-16.CIII", "EX-16.CIV", "EX-16.CXXIV", "EX-16.CERT", "EX-116.CIII"]
    source = ''.join(f'<td scope="row"><a href="/{i}.htm">file</a></td>'
                     f'<td scope="row">{label}</td>' for i, label in enumerate(labels))
    assert parse_filing_index(source) == [('1.htm', 'EX-16.CIII'), ('2.htm', 'EX-16.CIV'),
                                         ('3.htm', 'EX-16.CXXIV')]
