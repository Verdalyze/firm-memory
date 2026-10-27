import pytest

from firm_memory.office import read_pptx
from firm_memory.pptx_write import make_pptx


def test_reads_titles_runs_and_order(tmp_path):
    p = make_pptx(tmp_path / "a.pptx", [
        {"title": "First", "body": [{"text": "Hello", "size": 18, "bold": True, "color": "FF0000", "font": "Arial"}, "plain"],
         "shapes": [{"name": "Box", "x": 1, "y": 2, "w": 3, "h": 4}]},
        {"title": "Second", "body": []}])
    v = read_pptx(p)
    assert [s["index"] for s in v["slides"]] == [1, 2]
    assert [s["title"] for s in v["slides"]] == ["First", "Second"]
    r = next(r for r in v["slides"][0]["runs"] if r["text"] == "Hello")
    assert (r["size"], r["bold"], r["color"], r["font"]) == (18.0, True, "FF0000", "Arial")
    plain = next(r for r in v["slides"][0]["runs"] if r["text"] == "plain")
    assert plain["size"] is None and plain["bold"] is None
    assert {"kind": "other", "name": "Box", "id": "30", "x": 1, "y": 2, "w": 3, "h": 4} in v["slides"][0]["shapes"]
    assert "Hello" in v["slides"][0]["text"]
    assert v["path"] == str(p)


def test_reads_table_chart_notes(tmp_path):
    v = read_pptx(make_pptx(tmp_path / "a.pptx", [
        {"title": "T", "table": [["a", "b"], ["c", "d"]], "chart": "barChart", "notes": "say this"}, {"title": "U"}]))
    s, u = v["slides"]
    assert s["tables"] == [[["a", "b"], ["c", "d"]]]
    assert s["charts"] == ["barChart"]
    assert s["notes"] == "say this"
    assert {"table", "chart"} <= {sh["kind"] for sh in s["shapes"]}
    assert (u["tables"], u["charts"], u["notes"]) == ([], [], "")


@pytest.mark.parametrize("modern", [False, True])
def test_reads_legacy_and_modern_comments(tmp_path, modern):
    cm = [{"slide": 2, "author": "Ann Lee", "initials": "AL", "date": "2026-01-02T03:04:05", "text": "Shrink logo"}]
    v = read_pptx(make_pptx(tmp_path / "a.pptx", [{"title": "A"}, {"title": "B"}], comments=cm, modern_comments=modern))
    assert len(v["comments"]) == 1
    c = v["comments"][0]
    assert (c["slide"], c["author"], c["initials"], c["text"]) == (2, "Ann Lee", "AL", "Shrink logo")
    assert c["date"].startswith("2026-01-02")


def test_reads_core_props(tmp_path):
    v = read_pptx(make_pptx(tmp_path / "a.pptx", [{"title": "A"}],
                            props={"creator": "ann", "last_modified_by": "bob", "modified": "2026-03-04T05:06:07Z", "revision": 7}))
    assert v["props"] == {"creator": "ann", "last_modified_by": "bob", "modified": "2026-03-04T05:06:07Z", "revision": 7}
    bare = read_pptx(make_pptx(tmp_path / "b.pptx", [{"title": "A"}]))
    assert bare["props"]["revision"] is None and bare["props"]["creator"] is None


def test_corrupt_file_raises(tmp_path):
    bad = tmp_path / "bad.pptx"
    bad.write_bytes(b"not a zip")
    with pytest.raises(ValueError):
        read_pptx(bad)
    import zipfile
    z = tmp_path / "empty.pptx"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("x.txt", "hi")
    with pytest.raises(ValueError):
        read_pptx(z)


def test_group_children_are_read(tmp_path):
    v = read_pptx(make_pptx(tmp_path / "a.pptx", [
        {"title": "T", "group": {"name": "G", "body": [{"text": "inner", "size": 9}], "group": {"name": "G2", "body": ["deep"]}}}]))
    s = v["slides"][0]
    assert "inner" in s["text"] and "deep" in s["text"]
    assert {r["text"] for r in s["runs"]} >= {"inner", "deep"}


def test_shapes_expose_id(tmp_path):
    v = read_pptx(make_pptx(tmp_path / "a.pptx", [{"title": "T", "shapes": [{"name": "Box", "x": 1, "y": 2, "w": 3, "h": 4}]}]))
    assert next(x for x in v["slides"][0]["shapes"] if x["name"] == "Box")["id"] == "30"


def test_oversized_member_rejected(tmp_path, monkeypatch):
    import zipfile
    p = make_pptx(tmp_path / "a.pptx", [{"title": "T"}])
    monkeypatch.setattr("firm_memory.office.MAX_MEMBER", 10)
    with pytest.raises(ValueError):
        read_pptx(p)


def test_zip_oddities_become_valueerror(tmp_path, monkeypatch):
    import zipfile
    p = make_pptx(tmp_path / "a.pptx", [{"title": "T"}])
    for exc in (NotImplementedError, RuntimeError, EOFError, zipfile.LargeZipFile):
        def boom(self, name, *a, **k):
            raise exc("x")
        monkeypatch.setattr(zipfile.ZipFile, "read", boom)
        with pytest.raises(ValueError):
            read_pptx(p)


def test_modern_comment_replies_and_status_from_real_world_structure(tmp_path):
    # XML shape as reported from real Microsoft 365 decks (docling issue #5977), not from our own fixture builder
    import zipfile
    src = make_pptx(tmp_path / "a.pptx", [{"title": "A"}], comments=[{"slide": 1, "author": "X", "text": "x"}],
                    modern_comments=True)
    authors = ('<p188:authorLst xmlns:p188="http://schemas.microsoft.com/office/powerpoint/2018/8/main">'
               '<p188:author id="{A1}" name="Jane Doe" initials="JD" userId="jdoe@example.com" providerId="AD"/>'
               '</p188:authorLst>')
    cms = ('<p188:cmLst xmlns:p188="http://schemas.microsoft.com/office/powerpoint/2018/8/main" '
           'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
           '<p188:cm id="{C1}" authorId="{A1}" created="2026-10-01T12:00:00Z" status="resolved">'
           '<p188:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:t>Use EV/EBITDA here</a:t></a:r></a:p></p188:txBody>'
           '<p188:replyLst><p188:reply id="{R1}" authorId="{A1}" created="2026-10-01T12:05:00Z">'
           '<p188:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:t>Done, switched the multiple</a:t></a:r></a:p></p188:txBody>'
           '</p188:reply></p188:replyLst></p188:cm></p188:cmLst>')
    out = tmp_path / "real.pptx"
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(out, "w") as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "ppt/authors.xml":
                data = authors.encode()
            elif item.filename.startswith("ppt/comments/modernComment_"):
                data = cms.encode()
            zout.writestr(item, data)
    cs = read_pptx(out)["comments"]
    assert [(c["text"], c["author"], c.get("reply_to"), c.get("status")) for c in cs] == [
        ("Use EV/EBITDA here", "Jane Doe", None, "resolved"),
        ("Done, switched the multiple", "Jane Doe", "{C1}", None)]
    assert "jdoe@example.com" not in repr(cs)  # the author's account id is never read
