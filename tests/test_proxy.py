import json
import urllib.error

import pytest
from conftest import FIX, read
from firm_memory.proxy import cut_section, fetch_proxy, html_to_text, pick_proxy

SUB = json.loads((FIX / "submissions.json").read_text())
ACC = "0001104659-26-134396"
BASE = "https://www.sec.gov/Archives/edgar/data/1638833/000110465926134396"


def test_pick_proxy_newest_on_or_after():
    assert pick_proxy(SUB, "2026-12-03") == ("0001104659-26-138886", "tm2630555-3_prer14a.htm")


def test_pick_proxy_none_when_only_older():
    assert pick_proxy(SUB, "2026-12-19") is None


def test_pick_proxy_prefers_def_over_prer_same_day():
    sub = {"filings": {"recent": {"form": ["PRER14A", "DEFM14A", "PREM14A"], "filingDate": ["2026-12-18"] * 3,
                                  "accessionNumber": ["a", "b", "c"], "primaryDocument": ["a.htm", "b.htm", "c.htm"]}}}
    assert pick_proxy(sub, "2026-12-01") == ("b", "b.htm")


def test_html_to_text_rows_and_entities():
    t = html_to_text("<style>x{}</style><p>A&nbsp;&amp;&#8203; B</p><table><tr><td>1</td><td>2</td></tr></table><p></p><p></p><p></p>C<br>D")
    assert t == "A & B\n1\t2\t\nC\nD"


def test_cut_section_skips_toc():
    text = html_to_text(read("proxy_toc.htm"))
    sec = cut_section(text, "Opinion of Centerview Partners LLC", "Opinion of Leerink Partners LLC")
    assert "$412 million" in sec and "9.5x" in sec and "29.75" in sec
    assert "52" not in sec


def test_cut_section_missing_raises():
    with pytest.raises(ValueError):
        cut_section("abc", "Opinion", "End")
    with pytest.raises(ValueError):
        cut_section("Opinion of X only", "Opinion", "End")


class Fake:
    def __init__(self, pages):
        self.pages, self.calls = pages, []

    def __call__(self, url):
        self.calls.append(url)
        if url not in self.pages:
            raise urllib.error.HTTPError(url, 404, "Not Found", None, None)
        return self.pages[url]


def seed(tmp_path, rows):
    d = tmp_path / "edgar"
    d.mkdir()
    (d / "manifest.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


ROW = {"accession": ACC, "cik": "1638833", "date": "2026-12-03", "exhibit": "x.htm", "type": "EX-99.(c)(2)"}


def test_fetch_proxy_writes_and_skips(tmp_path):
    seed(tmp_path, [ROW, ROW])
    url = "https://www.sec.gov/Archives/edgar/data/1638833/000110465926138886/tm2630555-3_prer14a.htm"
    f = Fake({"https://data.sec.gov/submissions/CIK0001638833.json": (FIX / "submissions.json").read_bytes(),
              url: read("proxy_toc.htm").encode("latin1")})
    assert fetch_proxy(tmp_path, None, f) == 1
    d = tmp_path / "edgar" / ACC
    assert "$412 million" in (d / "proxy.txt").read_text()
    assert json.loads((d / "proxy.json").read_text()) == {"url": url, "form": "PRER14A", "accession": ACC}
    n = len(f.calls)
    assert fetch_proxy(tmp_path, None, f) == 0 and len(f.calls) == n


def test_fetch_proxy_falls_back_to_largest_a_exhibit(tmp_path):
    seed(tmp_path, [{**ROW, "date": "2026-12-19"}])
    row = '<td scope="row"><a href="/Archives/edgar/data/1638833/000110465926134396/{}">{}</a></td>\n<td scope="row">{}</td>'
    index = "".join(row.format(n, n, t) for n, t in [("small.htm", "EX-99.(a)(1)"), ("big.htm", "EX-99.(a)(2)"),
                                                     ("deck.htm", "EX-99.(c)(1)")])
    f = Fake({"https://data.sec.gov/submissions/CIK0001638833.json": (FIX / "submissions.json").read_bytes(),
              BASE + f"/{ACC}-index.htm": index.encode(),
              BASE + "/small.htm": b"<p>tiny</p>", BASE + "/big.htm": b"<p>the bigger circular text</p>",
              BASE + "/deck.htm": b"<p>" + b"x" * 500 + b"</p>"})
    assert fetch_proxy(tmp_path, None, f) == 1
    d = tmp_path / "edgar" / ACC
    assert "bigger circular" in (d / "proxy.txt").read_text()
    assert json.loads((d / "proxy.json").read_text())["url"] == BASE + "/big.htm"


def _sub(forms):
    return {"filings": {"recent": {"form": forms, "filingDate": ["2026-12-18"] * len(forms),
                                   "accessionNumber": list(forms), "primaryDocument": ["d"] * len(forms)}}}


def test_pick_proxy_tiers_same_day():
    assert pick_proxy(_sub(["PRER14A", "DEFM14C"]), "2026-12-01")[0] == "DEFM14C"
    assert pick_proxy(_sub(["PREM14A", "PRER14C"]), "2026-12-01")[0] == "PRER14C"


def test_fetch_proxy_keeps_utf8(tmp_path):
    seed(tmp_path, [ROW])
    url = "https://www.sec.gov/Archives/edgar/data/1638833/000110465926138886/tm2630555-3_prer14a.htm"
    f = Fake({"https://data.sec.gov/submissions/CIK0001638833.json": (FIX / "submissions.json").read_bytes(),
              url: "<p>$21.00 – $29.75</p>".encode()})
    fetch_proxy(tmp_path, None, f)
    assert "$21.00 – $29.75" in (tmp_path / "edgar" / ACC / "proxy.txt").read_text(encoding="utf-8")


def test_fetch_proxy_continues_after_http_error(tmp_path, capsys):
    bad = {**ROW, "accession": "0000000000-26-000001", "cik": "999", "date": "2026-12-04"}
    seed(tmp_path, [bad, ROW])
    url = "https://www.sec.gov/Archives/edgar/data/1638833/000110465926138886/tm2630555-3_prer14a.htm"
    f = Fake({"https://data.sec.gov/submissions/CIK0001638833.json": (FIX / "submissions.json").read_bytes(),
              url: b"<p>ok</p>"})
    assert fetch_proxy(tmp_path, None, f) == 1
    assert (tmp_path / "edgar" / ACC / "proxy.txt").exists()
    assert "0000000000-26-000001" in capsys.readouterr().err


def test_fetch_proxy_continues_after_bad_json(tmp_path, capsys):
    bad = {**ROW, "accession": "0000000000-26-000001", "cik": "999", "date": "2026-12-04"}
    seed(tmp_path, [bad, ROW])
    url = "https://www.sec.gov/Archives/edgar/data/1638833/000110465926138886/tm2630555-3_prer14a.htm"
    f = Fake({"https://data.sec.gov/submissions/CIK0000000999.json": b"{not json",
              "https://data.sec.gov/submissions/CIK0001638833.json": (FIX / "submissions.json").read_bytes(),
              url: b"<p>ok</p>"})
    assert fetch_proxy(tmp_path, None, f) == 1
    assert "0000000000-26-000001" in capsys.readouterr().err


def _subs(rows):
    cols = list(zip(*rows))
    return json.dumps({"filings": {"recent": dict(zip(["form", "filingDate", "accessionNumber", "primaryDocument"], cols))}}).encode()


def test_def14a_used_when_no_merger_proxy(tmp_path):
    seed(tmp_path, [ROW])
    sub = _subs([("DEF 14A", "2026-12-10", "0000000001-26-000001", "def.htm")])
    f = Fake({"https://data.sec.gov/submissions/CIK0001638833.json": sub,
              "https://www.sec.gov/Archives/edgar/data/1638833/000000000126000001/def.htm": b"<p>merger proxy</p>"})
    assert fetch_proxy(tmp_path, None, f) == 1
    assert json.loads((tmp_path / "edgar" / ACC / "proxy.json").read_text())["form"] == "DEF 14A"


def test_defm14a_beats_newer_def14a():
    sub = _subs([("DEFM14A", "2026-12-05", "m", "m.htm"), ("DEF 14A", "2026-12-15", "d", "d.htm")])
    assert pick_proxy(json.loads(sub), "2026-12-01") == ("m", "m.htm")


def test_foreign_issuer_exhibit_from_latest_13e3_amendment(tmp_path):
    seed(tmp_path, [ROW])
    A2 = "0000000002-26-000002"
    b2 = f"https://www.sec.gov/Archives/edgar/data/1638833/{A2.replace('-', '')}"
    sub = _subs([("SC 13E3/A", "2026-12-12", A2, "a2.htm"), ("SC 13E3/A", "2026-12-08", "0000000001-26-000001", "a1.htm"),
                 ("SC 13E3", "2026-12-03", ACC, "o.htm")])
    row = '<td scope="row"><a href="/x/{}">{}</a></td>\n<td scope="row">{}</td>'
    index = row.format("proxy.htm", "proxy.htm", "EX-99.(A)(1)").encode()
    f = Fake({"https://data.sec.gov/submissions/CIK0001638833.json": sub,
              f"{b2}/{A2}-index.htm": index, f"{b2}/proxy.htm": b"<p>latest proxy statement</p>"})
    assert fetch_proxy(tmp_path, None, f) == 1
    d = tmp_path / "edgar" / ACC
    assert "latest proxy" in (d / "proxy.txt").read_text()
    assert json.loads((d / "proxy.json").read_text()) == {"url": f"{b2}/proxy.htm", "form": "SC 13E3/A EX-99.(A)(1)", "accession": ACC}


def test_13e3_amendment_primary_doc_when_no_exhibit(tmp_path):
    seed(tmp_path, [ROW])
    A1 = "0000000001-26-000001"
    b1 = f"https://www.sec.gov/Archives/edgar/data/1638833/{A1.replace('-', '')}"
    sub = _subs([("SC 13E3/A", "2026-12-08", A1, "a1.htm"), ("SC 13E3", "2026-12-03", ACC, "o.htm")])
    f = Fake({"https://data.sec.gov/submissions/CIK0001638833.json": sub,
              f"{b1}/{A1}-index.htm": b"", f"{BASE}/{ACC}-index.htm": b"", f"{b1}/a1.htm": b"<p>big amendment text here</p>",
              f"{BASE}/o.htm": b"<p>x</p>"})
    assert fetch_proxy(tmp_path, None, f) == 1
    assert json.loads((tmp_path / "edgar" / ACC / "proxy.json").read_text())["url"] == f"{b1}/a1.htm"


def test_def14a_fallback_takes_earliest_after_deal_not_later_annual_proxy():
    sub = _subs([("DEF 14A", "2026-12-10", "merger", "m.htm"), ("DEF 14A", "2027-04-20", "annual", "a.htm")])
    assert pick_proxy(json.loads(sub), "2026-12-01") == ("merger", "m.htm")


PROXY_WITH_PROJECTIONS = "\n".join([
    "TABLE OF CONTENTS", "Unaudited Prospective Financial Information\t45", "Opinion of Bank\t50",
    "Background of the Merger", "The board met many times. " * 20,
    "Unaudited Prospective Financial Information",
    "Management prepared projections, which are summarized below. " * 3,
    "For the Year Ended December 31,", "($mm)", "2026E(1)", "2027E", "2028E",
    "Total Revenue", "$\t", "2,636\t", "$\t", "2,858\t", "$\t", "3,109\t",
    "Unlevered Free Cash Flow(5)", "62\t", "(9)\t", "44\t",
    "(1) Pro forma for the Idaho Transaction.",
    "Opinion of Bank", "Bank rendered its opinion. 12.5% to 13.5% WACC.",
])


def test_projections_finds_the_body_section_not_the_toc_and_rebuilds_rows():
    from firm_memory.proxy import projections
    got = projections(PROXY_WITH_PROJECTIONS)
    assert got.startswith("Unaudited Prospective Financial Information")
    assert "($mm) | 2026E(1) | 2027E | 2028E" in got
    assert "Total Revenue | 2,636 | 2,858 | 3,109" in got
    assert "Unlevered Free Cash Flow(5) | 62 | (9) | 44" in got
    assert "13.5%" not in got  # stops at the next section
    assert "Background" not in got


def test_projections_is_bounded_and_empty_when_absent():
    from firm_memory.proxy import projections
    big = PROXY_WITH_PROJECTIONS.replace("Opinion of Bank", "x").replace("(1) Pro", "\n".join(
        f"Row {i}\n1.0\t\n2.0\t" for i in range(3000)) + "\n(1) Pro")
    assert len(projections(big, limit=4000)) <= 4000
    assert projections("No forecasts here.\nJust prose 1 2 3.") == ""


def test_projections_rows_join_split_negatives_and_unit_suffixes():
    from firm_memory.proxy import _rows
    assert _rows(["Capital Expenditures", "(249", ")", "$20.0k", "$\t", "1,234"]) == [
        ["Capital Expenditures", "(249)", "$20.0k", "1,234"]]


def test_projections_header_without_label_and_prose_that_starts_like_a_heading():
    from firm_memory.proxy import projections
    text = "\n".join(["Certain Financial Projections", "2026E", "2027E", "2028E", "Revenue", "1.0\t", "2.0\t", "3.0\t",
                      "The Merger Agreement contains provisions that matter here", "EBITDA", "4.0\t", "5.0\t", "6.0\t",
                      "Opinion of Bank", "9.9%"])
    got = projections(text)
    assert "EBITDA | 4.0 | 5.0 | 6.0" in got and "9.9%" not in got
