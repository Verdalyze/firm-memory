from firm_memory.versions import align, deliverable_key, diff_versions, edits_for, version_order


def run(text, size=12.0, bold=False, color="000000"):
    return {"text": text, "size": size, "bold": bold, "color": color, "font": None}


def slide(i, title, body=(), runs=None, shapes=(), tables=(), charts=()):
    return {"index": i, "title": title, "runs": runs if runs is not None else [run(b) for b in body],
            "shapes": list(shapes), "tables": list(tables), "charts": list(charts), "notes": "",
            "text": "\n".join([title, *body])}


def ver(path, slides, modified=None, by="Jo", creator="Cy"):
    return {"path": path, "props": {"creator": creator, "last_modified_by": by, "modified": modified,
                                     "revision": None}, "slides": slides, "comments": []}


def box(x=0, y=0, w=1000, h=1000):
    return {"kind": "text", "name": "Box", "x": x, "y": y, "w": w, "h": h}


def test_deliverable_key_variants():
    names = ["Project Oak v3 - Copy.pptx", "project_oak_FINAL_JD.pptx", "Project Oak 2026-12-01 draft.pptx",
             "Project Oak (2).pptx", "project-oak_rev 4.pptx", "Project Oak 20261201.pptx", "Project Oak.pptx"]
    assert {deliverable_key(n) for n in names} == {"project oak"}
    assert deliverable_key("Project Pine v1.pptx") != deliverable_key("Project Oak v1.pptx")


def test_version_order_markers_then_modified():
    a, b, c = (ver(f"/m/deck v{n}.pptx", []) for n in (10, 2, 3))
    assert [v["path"] for v in version_order([a, b, c])] == [b["path"], c["path"], a["path"]]
    early = ver("/m/deck final.pptx", [], modified="2026-01-01")
    late = ver("/m/deck.pptx", [], modified="2026-06-01")
    other = ver("/m/deck b.pptx", [], modified="2026-03-01")
    assert version_order([early, late, other]) == [other, late, early]  # final goes last
    assert version_order([late, other]) == [other, late]


def test_align_title_then_text_then_position():
    old = [slide(1, "Overview", ["alpha beta gamma delta"]), slide(2, "Financials", ["x"]),
           slide(3, "Team", ["the quick brown fox jumps"]), slide(4, "Gone", ["zzz"])]
    new = [slide(1, "Zebra crossing", ["yy"]), slide(2, "Overview", ["alpha beta gamma"]),
           slide(3, "Management", ["the quick brown fox jumps"]), slide(4, "Fresh", ["qqq"])]
    pairs = align(old, new)
    assert (1, 2) in pairs      # title similarity
    assert (3, 3) in pairs      # text similarity (titles differ)
    assert (4, 4) in pairs      # same position fallback
    assert (2, 1) not in pairs and (2, None) in pairs and (None, 1) in pairs
    assert align([slide(1, "A", ["a"])], []) == [(1, None)]


def test_diff_kinds():
    old = [slide(1, "Overview", runs=[run("Revenue grew"), run("Margin", size=14, bold=False, color="000000")],
                 shapes=[box(0, 0)], tables=[[["a", "b"]]], charts=["barChart"]),
           slide(2, "Gone slide", ["bye"]), slide(3, "Stay", ["same"])]
    new = [slide(1, "Overview of Oak", runs=[run("Revenue grew strongly"), run("Margin", size=10, bold=True, color="FF0000")],
                 shapes=[box(2000000, 0)], tables=[[["a", "c"]]], charts=["lineChart"]),
           slide(2, "Stay", ["same"]), slide(3, "Brand new", ["hi"])]
    new[0]["text"] = "Overview of Oak\nRevenue grew strongly\nMargin"
    old[0]["text"] = "Overview\nRevenue grew\nMargin"
    edits = diff_versions(ver("a v1.pptx", old, "2026-01-01", by="Old"), ver("a v2.pptx", new, "2026-02-01", by="Ann"),
                          "M", "oak")
    kinds = {e["kind"] for e in edits}
    assert {"title", "text", "font", "color", "shape", "table", "chart", "slide_added", "slide_removed"} <= kinds
    e = edits[0]
    assert (e["matter"], e["deliverable"], e["author"], e["date"]) == ("M", "oak", "Ann", "2026-02-01")
    assert (e["from_version"], e["to_version"]) == ("a v1.pptx", "a v2.pptx")
    assert any(x["kind"] == "chart" and x["before"] == "barChart" and x["after"] == "lineChart" for x in edits)
    moved = diff_versions(ver("a", [slide(1, "One", ["1"]), slide(2, "Two", ["2"]), slide(3, "Three", ["3"])]),
                          ver("b", [slide(1, "Two", ["2"]), slide(2, "Three", ["3"]), slide(3, "One", ["1"])]), "M", "d")
    assert [(e["kind"], e["slide"]) for e in moved] == [("slide_moved", 3)]
    assert diff_versions(ver("a", [slide(1, "T", ["x"])]), ver("b", [slide(1, "T", ["x"])]), "M", "d") == []
    assert edits[0]["author"] == "Ann"
    assert diff_versions(ver("a", []), ver("b", [], by=None, creator=None), "M", "d") == []


def test_edits_for_groups_by_deliverable():
    s = lambda t: [slide(1, "Title", [t])]  # noqa: E731
    vs = [ver("/m/Oak v2.pptx", s("two")), ver("/m/Oak v1.pptx", s("one")), ver("/m/Oak v3 - Copy.pptx", s("three")),
          ver("/m/Pine.pptx", s("solo"))]
    edits = edits_for("M", vs)
    assert [(e["deliverable"], e["before"], e["after"]) for e in edits] == [("oak", "one", "two"), ("oak", "two", "three")]


def _same(a, b):
    return diff_versions(ver("a", a), ver("b", b), "M", "d")


def test_same_text_runs_with_different_fonts_are_not_edits():
    runs = [run("2024", size=28), run("body"), run("2024", size=12)]
    s = lambda: slide(1, "T", runs=[dict(r) for r in runs])  # noqa: E731
    assert _same([s()], [s()]) == []


def test_run_pairing_is_positional():
    a = slide(1, "T", runs=[run("x", size=28), run("y"), run("2024", size=12)])
    b = slide(1, "T", runs=[run("x", size=20), run("y"), run("2024", size=12)])
    assert [(e["kind"], e["before"], e["after"]) for e in _same([a], [b])] == [("font", "size=28", "size=20")]


def test_duplicate_shape_names_are_not_edits():
    mk = lambda: slide(1, "T", shapes=[box(0, 0), box(5000000, 0)])  # noqa: E731
    assert _same([mk()], [mk()]) == []
    moved = slide(1, "T", shapes=[box(0, 0), box(6000000, 0)])
    assert [e["kind"] for e in _same([mk()], [moved])] == ["shape"]


def test_align_prefers_exact_then_best_title():
    old = [slide(1, "Revenue 2024", ["a"]), slide(2, "Revenue 2025", ["b"])]
    assert align(old, [slide(1, "Revenue 2025", ["b"])]) == [(2, 1), (1, None)]
    old = [slide(1, "Revenue overview 2024", ["a"]), slide(2, "Revenue overview 2025x", ["b"])]
    assert (2, 1) in align(old, [slide(1, "Revenue overview 2025", ["z"])])


def test_edits_carry_from_slide():
    old = [slide(1, "Gone", ["g"]), slide(2, "Stay", ["old"])]
    new = [slide(1, "Stay", ["new"]), slide(2, "Fresh", ["f"])]
    by = {(e["kind"], e["slide"]): e["from_slide"] for e in _same(old, new)}
    assert by[("text", 1)] == 2 and by[("slide_added", 2)] is None and by[("slide_removed", 1)] == 1


def test_deliverable_key_dotted_versions_autosave_initials():
    names = ["Oak v1.2.pptx", "Oak v1.3.pptx", "Oak v2 (Autosaved).pptx", "Oak v1.pptx", "Oak_JD.pptx", "Oak-JD.pptx"]
    assert {deliverable_key(n) for n in names} == {"oak"}
    assert deliverable_key("project_oak.pptx") == "project oak"
    a, b = ver("/m/d v1.2.pptx", []), ver("/m/d v1.10.pptx", [])
    assert version_order([b, a]) == [a, b]


def test_align_retitled_templated_slide_stays_in_place():
    from firm_memory.versions import align
    body = lambda n: f"EV of € {n} m implies 8.5 x LTM EBITDA\nPeer median trades at 9.1 x\nRevenue grew 12 % in FY2025"
    s = lambda i, t, n: {"index": i, "title": t, "text": f"{t}\n{body(n)}"}
    old = [s(1, "Valuation summary", 410), s(2, "Trading comparables", 412), s(3, "Financial overview", 414)]
    new = [s(1, "Valuation summary", 410), s(2, "Peers trade between 8.4x and 10.2x LTM EBITDA.", 412),
           s(3, "Financial overview", 414)]
    assert sorted(align(old, new)) == [(1, 1), (2, 2), (3, 3)]


def test_align_repeated_titles_pair_with_the_nearest_slide():
    from firm_memory.versions import align
    s = lambda i, t, x: {"index": i, "title": t, "text": f"{t}\n{x}"}
    old = [s(1, "Overview", "a b c"), s(2, "Precedent transactions", "deal one at 9.8x"),
           s(3, "Precedent transactions", "deal two at 8.7x")]
    new = [s(1, "Overview", "a b c"), s(2, "Precedents support a range of 8.0x to 9.5x.", "deal one at 9.8x"),
           s(3, "Precedent transactions", "deal two at 8.7x")]
    assert sorted(align(old, new)) == [(1, 1), (2, 2), (3, 3)]


def test_same_font_change_on_two_runs_survives_replay_filter():
    from firm_memory.standard import rules_from

    def deck(version, size):
        runs = [run("Revenue", size=size), run("Costs", size=size)]
        return ver(f"board v{version}.pptx", [slide(1, "P&L", runs=runs)])

    old, new = deck(1, 12), deck(2, 10)
    edits = diff_versions(old, new, "M", "board")
    assert len(edits) == 2
    assert edits == diff_versions(old, new, "M", "board")
    graded = [dict(e, pattern="font: size down", grade=1) for e in edits]
    rule, = rules_from(graded * 2, [], min_deliverables=1)
    assert (rule["edits"], rule["sum_grade"]) == (2, 2)
    new["slides"][0]["runs"][1]["size"] = 12
    single, = diff_versions(old, new, "M", "board")
    assert "occurrence" not in single


def test_repeated_word_changes_count_once_per_occurrence_across_versions():
    revision = dict(slide=1, author="Jo", date="2026-01-01", heading=False, before="a", after="b")

    def memo(version, count):
        body = ["b"] * count + ["a"] * (2 - count)
        return dict(ver(f"memo v{version}.docx", [slide(1, "Summary", body)]), revisions=[revision] * count)

    edits = edits_for("M", [memo(1, 1), memo(2, 2), memo(3, 2)])
    assert [(e["before"], e["after"]) for e in edits] == [("a", "b"), ("a", "b")]
    first, second = edits_for("M", [memo(1, 2), memo(2, 2)])
    assert first != second
