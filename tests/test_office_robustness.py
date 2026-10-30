"""Shapes found in real-world files (docs/research/2026-12-20-office-robustness.md), synthesised, never copied."""
import re
import time
import zipfile

from firm_memory.office import read_office
from firm_memory.ooxml_write import make_docx, make_xlsx
from firm_memory.pptx_write import make_pptx
from firm_memory.versions import edits_for

H = lambda t: {"text": t, "style": "Heading1"}


def _rewrite(p, edit):
    """Rewrites a package in place: edit(name, text) returns new text, or None to drop the part."""
    with zipfile.ZipFile(p) as z:
        parts = {n: z.read(n).decode() for n in z.namelist()}
    with zipfile.ZipFile(p, "w") as z:
        for n, t in parts.items():
            t = edit(n, t)
            if t is not None:
                z.writestr(n, t)
    return p


def test_email_addresses_in_identity_metadata_are_never_output(tmp_path):
    # Real files (e.g. POI bug60499.pptx) carry an account email as dc:creator / cp:lastModifiedBy.
    mail = {"creator": "ann.lee@corp.example", "last_modified_by": "pat@corp.example", "modified": "2026-03-01T00:00:00Z"}
    d = make_docx(tmp_path / "m v1.docx", [H("Valuation"), {"text": "EV ", "del": "8.5 times", "ins": "8.5x",
                                                             "author": "rev@corp.example", "date": "2026-03-02T00:00:00Z"}],
                  props=mail, comments=[{"para": 1, "author": "cm@corp.example", "initials": "x@corp.example", "text": "Hi"}])
    x = make_xlsx(tmp_path / "m v1.xlsx", [{"name": "S", "rows": [["a"]]}], props=mail,
                  notes=[{"sheet": 1, "ref": "A1", "author": "note@corp.example", "text": "check"}])
    p = make_pptx(tmp_path / "d v1.pptx", [{"title": "T", "body": ["b"]}], props=mail,
                  comments=[{"slide": 1, "author": "pp@corp.example", "text": "c"}])
    vs = [read_office(f) for f in (d, x, p)]
    assert "corp.example" not in repr(vs) + repr(edits_for("m", vs))
    assert vs[0]["revisions"][0]["author"] == "unknown" and vs[0]["comments"][0]["text"] == "Hi"


def test_legacy_word_comments_without_para_ids_are_separate_roots(tmp_path):
    # Word 2007 writes no w14:paraId and no commentsExtended.xml; such files were rejected with KeyError('reply_to').
    p = make_docx(tmp_path / "a.docx", [H("Intro"), "x", "y"],
                  comments=[{"para": 1, "author": "A", "text": "one"}, {"para": 2, "author": "B", "text": "two"}])
    _rewrite(p, lambda n, t: None if n == "word/commentsExtended.xml" else re.sub(r' w14:paraId="\w+"', "", t))
    cs = read_office(p)["comments"]
    assert [(c["text"], c["reply_to"]) for c in cs] == [("one", None), ("two", None)]


def test_deeply_nested_word_tables_read_once_and_fast(tmp_path):
    # POI deep-table-cell.docx: 5,000 nested tables made the reader quadratic (>60 s).
    nest = lambda depth: "".join(f"<w:tbl><w:tr><w:tc><w:p><w:r><w:t>L{i}</w:t></w:r></w:p>" for i in range(depth)) \
        + "</w:tc></w:tr></w:tbl>" * depth
    p = make_docx(tmp_path / "a.docx", [H("T"), "MARK"])
    _rewrite(p, lambda n, t: t.replace("<w:p><w:r><w:t xml:space=\"preserve\">MARK</w:t></w:r></w:p>", nest(3))
             if n == "word/document.xml" else t)
    s = read_office(p)["slides"][0]
    assert s["tables"] == [[["L0 L1 L2"]]] and s["text"] == "T\nL0 L1 L2"
    _rewrite(p, lambda n, t: re.sub(r"<w:tbl>.*</w:tbl>", nest(3000), t) if n == "word/document.xml" else t)
    t = time.perf_counter()
    read_office(p)
    assert time.perf_counter() - t < 5


def test_xlsx_one_huge_shared_string_reused_by_many_cells_is_bounded(tmp_path):
    # POI poc-shared-strings.xlsx: a 1 MB shared string referenced by 12,000 cells (a 12 GB expansion).
    p = make_xlsx(tmp_path / "a.xlsx", [{"name": "S", "rows": [["big"] * 50] * 100}])
    _rewrite(p, lambda n, t: t.replace(">big<", ">" + "x" * 200_000 + "<"))
    t = time.perf_counter()
    s = read_office(p)["slides"][0]
    assert time.perf_counter() - t < 5 and len(s["text"]) < 2_000_000
