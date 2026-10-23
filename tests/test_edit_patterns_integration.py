from firm_memory.grade import pattern
from firm_memory.versions import diff_versions


def _slide(i, title, runs, tables=()):
    return {"index": i, "title": title, "runs": runs, "shapes": [], "tables": list(tables), "charts": [],
            "notes": "", "text": "\n".join([title, *(r["text"] for r in runs)])}


def _v(path, slides):
    return {"path": path, "props": {"creator": "a", "last_modified_by": "b", "modified": None, "revision": None},
            "slides": slides, "comments": []}


def test_patterns_from_real_diff_output():
    run = lambda size, bold: {"text": "Revenue grew", "size": size, "bold": bold, "color": None, "font": None}
    old = _v("d v1.pptx", [_slide(1, "Overview", [run(14.0, False)], [[["a", "b"]]])])
    new = _v("d v2.pptx", [_slide(1, "Overview", [run(10.0, True)], [[["a", "b"], ["c", "d"]]])])
    pats = {pattern(e) for e in diff_versions(old, new, "m", "d")}
    assert {"font: size down", "font: bold on", "table: rows added"} <= pats, pats
