import zipfile

import pytest

from firm_memory.office import read_office
from firm_memory.ooxml_write import make_docx, make_xlsx
from firm_memory.versions import deliverable_key, edits_for

H = lambda t, n=1: {"text": t, "style": f"Heading{n}"}


def test_docx_sections_follow_headings_and_keep_tables(tmp_path):
    p = make_docx(tmp_path / "memo v1.docx", ["Prepared for the board", H("Valuation"), "EV of 412m", H("Comps", 2), "Peers"],
                  tables={4: [["Peer", "EV/EBITDA"], ["Alpha", "9.1x"]]}, props={"last_modified_by": "Ann", "modified": "2026-03-01T00:00:00Z"})
    v = read_office(p)
    assert [s["title"] for s in v["slides"]] == ["", "Valuation", "Comps"]
    assert [s["index"] for s in v["slides"]] == [1, 2, 3]
    assert "EV of 412m" in v["slides"][1]["text"]
    assert v["slides"][2]["tables"] == [[["Peer", "EV/EBITDA"], ["Alpha", "9.1x"]]]
    assert "9.1x" in v["slides"][2]["text"]
    assert v["props"]["last_modified_by"] == "Ann" and v["kind"] == "docx"


def test_docx_reads_run_formatting(tmp_path):
    p = make_docx(tmp_path / "a.docx", [H("T"), {"runs": [{"text": "Big", "size": 14, "bold": True, "color": "FF0000", "font": "Arial"}]}])
    r = next(r for r in read_office(p)["slides"][0]["runs"] if r["text"] == "Big")
    assert (r["size"], r["bold"], r["color"], r["font"]) == (14.0, True, "FF0000", "Arial")


def test_docx_tracked_changes_read_as_accepted_text_plus_revisions(tmp_path):
    p = make_docx(tmp_path / "a.docx", [H("Valuation"), {"text": "Implied multiple ", "del": "8.5 times", "ins": "8.5x",
                                                         "author": "Pat Partner", "date": "2026-03-02T10:00:00Z"}])
    v = read_office(p)
    assert [s["title"] for s in v["slides"]] == ["Valuation"]  # no empty preamble section
    assert "8.5x" in v["slides"][0]["text"] and "8.5 times" not in v["slides"][0]["text"]
    assert v["revisions"] == [{"slide": 1, "heading": False, "author": "Pat Partner", "date": "2026-03-02T10:00:00Z",
                               "before": "Implied multiple 8.5 times", "after": "Implied multiple 8.5x"}]


def test_docx_threaded_comments_replies_resolved_and_no_account_email(tmp_path):
    cm = [{"para": 2, "author": "Pat Partner", "initials": "PP", "date": "2026-03-01T09:00:00Z", "text": "Add a source", "done": True,
           "replies": [{"author": "Alex Associate", "date": "2026-03-01T11:00:00Z", "text": "Done, added"}]}]
    p = make_docx(tmp_path / "a.docx", [H("Intro"), "x", H("Valuation"), "y"], comments=cm)
    cs = read_office(p)["comments"]
    root, reply = cs
    assert (root["slide"], root["author"], root["initials"], root["text"], root["status"], root["reply_to"]) == \
        (2, "Pat Partner", "PP", "Add a source", "resolved", None)
    assert (reply["slide"], reply["author"], reply["text"], reply["reply_to"]) == (2, "Alex Associate", "Done, added", root["id"])
    with zipfile.ZipFile(p) as z:
        assert b"@example.com" in z.read("word/people.xml")  # the email exists in the file...
    assert "example.com" not in repr(read_office(p))  # ...and is never read


def test_xlsx_sheets_values_formats(tmp_path):
    p = make_xlsx(tmp_path / "model v1.xlsx", [
        {"name": "Comps", "rows": [["Peer", "EV/EBITDA"], ["Alpha", 9.1], ["Beta", 8.4]], "formats": {"B2": '0.0"x"'}},
        {"name": "DCF", "rows": [["WACC", 0.095]]}])
    v = read_office(p)
    assert [s["title"] for s in v["slides"]] == ["Comps", "DCF"] and v["kind"] == "xlsx"
    assert v["slides"][0]["tables"] == [[["Peer", "EV/EBITDA"], ["Alpha", "9.1"], ["Beta", "8.4"]]]
    assert v["slides"][0]["formats"] == {"B2": '0.0"x"'}
    assert "Alpha 9.1" in v["slides"][0]["text"]


def test_xlsx_threaded_comments_tree_skips_placeholders_and_emails(tmp_path):
    th = [{"sheet": 1, "ref": "B2", "author": "Pat Partner", "date": "2026-03-01T09:00:00Z", "text": "Show as multiple", "done": True,
           "replies": [{"author": "Alex Associate", "date": "2026-03-01T10:00:00Z", "text": "Done"}]}]
    notes = [{"sheet": 1, "ref": "A1", "author": "Old Note", "text": "check peers"}]
    p = make_xlsx(tmp_path / "m.xlsx", [{"name": "Comps", "rows": [["Peer", "x"], ["Alpha", 9.1]]}],
                  notes=notes, threads=th, replies_first=True)
    cs = read_office(p)["comments"]
    assert [c["text"] for c in cs] == ["check peers", "Show as multiple", "Done"]  # placeholder "tc=" note not duplicated
    note, root, reply = cs
    assert (note["author"], note["cell"], note["reply_to"]) == ("Old Note", "A1", None)
    assert (root["author"], root["status"], root["reply_to"], root["slide"]) == ("Pat Partner", "resolved", None, 1)
    assert reply["reply_to"] == root["id"] and reply["author"] == "Alex Associate"
    assert "example.com" not in repr(read_office(p))


def test_unreadable_office_file_raises_valueerror(tmp_path):
    for name in ("bad.docx", "bad.xlsx"):
        (tmp_path / name).write_bytes(b"not a zip")
        with pytest.raises(ValueError):
            read_office(tmp_path / name)


def test_same_name_in_different_formats_are_different_deliverables():
    assert deliverable_key("Falcon board v2.docx") != deliverable_key("Falcon board v2.pptx")
    assert deliverable_key("Falcon board v2.docx") == deliverable_key("Falcon board v3.docx")
    assert deliverable_key("Falcon board v2.pptx") == "falcon board"  # PowerPoint keys unchanged


def test_word_revisions_become_edits_once_and_excel_format_changes_are_edits(tmp_path):
    rev = {"text": "Multiple ", "del": "8.5 times", "ins": "8.5x", "author": "Pat Partner", "date": "2026-03-02T10:00:00Z"}
    d1 = read_office(make_docx(tmp_path / "memo v1.docx", [H("Valuation"), rev]))
    d2 = read_office(make_docx(tmp_path / "memo v2.docx", [H("Valuation"), rev]))  # still unaccepted in v2: no double count
    es = [e for e in edits_for("m", [d1, d2]) if e["kind"] == "text"]
    assert len(es) == 1 and (es[0]["before"], es[0]["after"], es[0]["author"]) == ("Multiple 8.5 times", "Multiple 8.5x", "Pat Partner")
    x1 = read_office(make_xlsx(tmp_path / "model v1.xlsx", [{"name": "Comps", "rows": [["Alpha", 9.1]], "formats": {"B1": "0.0"}}]))
    x2 = read_office(make_xlsx(tmp_path / "model v2.xlsx", [{"name": "Comps", "rows": [["Alpha", 9.1]], "formats": {"B1": '0.0"x"'}}]))
    fe = [e for e in edits_for("m", [x1, x2]) if e["kind"] == "format"]
    assert [(e["before"], e["after"], e["slide"]) for e in fe] == [("0.0", '0.0"x"', 1)]


def test_ingest_learns_from_word_and_excel_without_leaking_emails(tmp_path):
    import json
    from firm_memory.ingest import ingest
    for m in ("Oak", "Elm"):
        d = tmp_path / "in" / m
        d.mkdir(parents=True)
        rev = {"text": "Multiple ", "del": "8.5 times", "ins": "8.5x", "author": "Pat Partner", "date": "2026-03-02T10:00:00Z"}
        make_docx(d / "memo v1.docx", [H("Valuation"), rev], props={"modified": "2026-03-02T10:00:00Z"},
                  comments=[{"para": 1, "author": "Pat Partner", "text": "Use x for multiples", "date": "2026-03-01T00:00:00Z"}])
        for k, code in ((1, "0.0"), (2, '0.0"x"')):
            make_xlsx(d / f"model v{k}.xlsx", [{"name": "Comps", "rows": [["Alpha", 9.1]], "formats": {"B1": code}}],
                      props={"modified": f"2026-03-0{k}T00:00:00Z"})
    s = ingest(tmp_path / "in", "Firm", tmp_path / "store")
    assert (s["files"], s["deliverables"], s["comments"]) == (6, 4, 2)
    pats = {p for p, *_ in s["top_patterns"]}
    assert {"format: number format changed", "text: reworded"} & pats and "format: number format changed" in pats
    assert "example.com" not in "".join(p.read_text() for p in (tmp_path / "store").iterdir() if p.is_file())
    assert all(json.loads(l)["deliverable"].endswith(("(docx)", "(xlsx)"))
               for l in (tmp_path / "store" / "deliverables.jsonl").read_text().splitlines())


def test_tracked_change_first_seen_in_a_later_version_counts_once(tmp_path):
    d1 = read_office(make_docx(tmp_path / "memo v1.docx", [H("Valuation"), "Multiple 8.5 times", "Peers trade at 9.1x"]))
    rev = {"text": "Multiple ", "del": "8.5 times", "ins": "8.5x", "author": "Pat Partner", "date": "2026-03-02T10:00:00Z"}
    d2 = read_office(make_docx(tmp_path / "memo v2.docx", [H("Valuation"), rev, "Peers trade at 9.1x"]))
    es = [e for e in edits_for("m", [d1, d2]) if e["kind"] in ("text", "title")]
    assert len(es) == 1 and es[0]["author"] == "Pat Partner"  # the revision, not also the version diff


def test_tracked_change_accepted_in_the_next_version_counts_once(tmp_path):
    rev = {"text": "Multiple ", "del": "8.5 times", "ins": "8.5x", "author": "Pat Partner", "date": "2026-03-02T10:00:00Z"}
    d1 = read_office(make_docx(tmp_path / "memo v1.docx", [H("Valuation"), rev]))
    d2 = read_office(make_docx(tmp_path / "memo v2.docx", [H("Valuation"), "Multiple 8.5x"]))  # accepted
    es = [e for e in edits_for("m", [d1, d2]) if e["kind"] in ("text", "title")]
    assert len(es) == 1 and es[0]["author"] == "Pat Partner"
