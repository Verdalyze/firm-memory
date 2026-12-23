from firm_memory.grade import pattern
from firm_memory.standard import TEMPLATES, _template, exemplars_for, model_prompt, render_standard, rules_from


def E(matter="m", deck="d", pat="font: size down", grade=1.0, kind="text", fs=1, before="a", after="b"):
    return {"matter": matter, "deliverable": deck, "from_slide": fs, "pattern": pat, "grade": grade,
            "kind": kind, "before": before, "after": after}


def test_rules_grouped_ranked_and_min_deliverables():
    es = [E(deck="d1", grade=1), E(deck="d2", grade=1), E(matter="n", deck="d3", grade=1),
          E(pat="color: changed", deck="d1", grade=5), E(pat="slide: added", deck="d1", grade=9), E(pat="slide: added", deck="d1")]
    rs = rules_from(es, [])
    assert [r["pattern"] for r in rs] == ["font: size down"]
    r = rs[0]
    assert (r["edits"], r["deliverables"], r["matters"], r["sum_grade"], r["mean_grade"]) == (3, 3, 2, 3, 1)
    assert r["text"] == "Reviewers reduce type size (3 edits across 3 deliverables, 2 matters)."
    assert [x["pattern"] for x in rules_from(es, [], min_deliverables=1)] == ["font: size down", "slide: added", "color: changed"]


def test_comment_counted_on_from_slide():
    es = [E(deck="d1", fs=3), E(deck="d2", fs=3)]
    cs = [{"matter": "m", "deliverable": "d1", "slide": 3}, {"matter": "m", "deliverable": "d1", "slide": 4},
          {"matter": "m", "deliverable": "d2", "slide": 3}]
    assert rules_from(es, cs)[0]["comments"] == 2


def test_template_covers_every_pattern():
    mk = lambda kind, b, a: {"kind": kind, "before": b, "after": a}
    cases = [mk("title", "Market", "Revenue grew strongly across all regions."), mk("title", "A", "B C"),
             mk("title", "A B C", "A"), mk("text", "x" * 10, "x"), mk("text", "x" * 10, "x" * 20),
             mk("text", "1,000", "1000"), mk("text", "abc", "abd"), mk("font", "font=A", "font=B"),
             mk("font", "size=", "size=12"), mk("font", "size=12", "size="), mk("font", "size=14", "size=12"),
             mk("font", "size=12", "size=14"), mk("font", "bold=False", "bold=True"),
             mk("font", "bold=True", "bold=False"), mk("color", "a", "b"), mk("shape", "0,0,1,1", "0,0,2,2"),
             mk("shape", "0,0,2,2", "0,0,1,1"), mk("shape", "5,5,1,1", "9,5,1,1"), mk("shape", "5,5,1,1", "1,5,1,1"),
             mk("shape", "5,5,1,1", "5,9,1,1"), mk("shape", "5,5,1,1", "5,1,1,1"), mk("shape", "0,0,1", "0,0,1"), mk("table", "a", "a\nb"), mk("table", "a\nb", "a"),
             mk("table", "a", "b"), mk("chart", "bar", "line"), mk("slide_added", "", ""),
             mk("slide_removed", "", ""), mk("slide_moved", "", ""),
             mk("text", "a", "a\nSource: filings"), mk("text", "Key takeaways\nb", "b"), mk("format", "0.0", "0.0x")]
    pats = {pattern(c) for c in cases}
    assert len(pats) >= 20
    for p in pats:
        t = _template(p)
        assert "{edits}" in t and "{deliverables}" in t and "{matters}" in t
    assert all(k in ("chart: ", "") or k in pats for k in TEMPLATES)


def test_exemplars_use_anon():
    es = [E(pat="text: reworded", grade=2, before="old", after="new"), E(pat="text: reworded", grade=1, before="x", after="y"),
          E(pat="text: reworded", grade=0.5, before="p", after="q"), E(pat="text: reworded", before="same", after="same"),
          E(pat="text: reworded", kind="font", before="size=1", after="size=2")]
    rs = [{"pattern": "text: reworded"}]
    ex = exemplars_for(rs, es, str.upper)
    assert ex == [{"pattern": "text: reworded", "before": "OLD", "after": "NEW"},
                  {"pattern": "text: reworded", "before": "X", "after": "Y"}]
    assert exemplars_for(rs, es, lambda s: "ANON") == []


def test_render_standard_sections():
    rs = rules_from([E(deck="d1"), E(deck="d2")], [])
    ex = [{"pattern": "text: reworded", "before": "a", "after": "b"}]
    md = render_standard("Acme LLP", rs, ex, None)
    assert md.startswith("# House standard") and "## Rules" in md and "## Exemplars" in md
    assert "1. Reviewers reduce type size" in md and "\"a\" → \"b\"" in md
    assert "Model rules here" in render_standard("F", rs, ex, "Model rules here")
    p = model_prompt(rs, ex, ["c1"])
    assert "anonymised" in p and "placeholder" in p and "c1" in p


def test_comments_counted_once_per_slide():
    es = [E(deck="d1", fs=3), E(deck="d1", fs=3, pat="font: size down"), E(deck="d2", fs=5)]
    cs = [{"matter": "m", "deliverable": "d1", "slide": 3}]
    assert rules_from(es, cs)[0]["comments"] == 1


def test_unknown_pattern_falls_back():
    t = _template("shape: resized").format(edits=3, deliverables=2, matters=1)
    assert "shape: resized" in t and "3" in t


def _e(pattern, deliverable, grade=1.0, matter="m", version="v2", slide=1):
    return {"pattern": pattern, "matter": matter, "deliverable": deliverable, "grade": grade, "from_slide": slide,
            "slide": slide, "to_version": version, "kind": "text", "before": "a", "after": "b"}


def test_rules_need_a_consistent_direction():
    from firm_memory.standard import rules_from
    es = [_e("text: cut >20%", f"d{i}") for i in range(3)] + [_e("text: expanded >20%", f"d{i}") for i in range(3, 6)]
    assert rules_from(es, []) == []  # reviewers cut as often as they expand: no rule either way
    es += [_e("text: cut >20%", f"d{i}") for i in range(6, 9)]
    assert [r["pattern"] for r in rules_from(es, [])] == ["text: cut >20%"]


def test_rule_share_counts_only_deliverables_that_can_show_it():
    from firm_memory.standard import rules_from
    decks = [_e("text: reworded", f"deck {i}") for i in range(14)]  # 14 decks with edits
    sheets = [_e("format: number format changed", f"model {i} (xlsx)") for i in range(2)]  # 2 of 2 workbooks
    pats = [r["pattern"] for r in rules_from(decks + sheets, [])]
    assert "format: number format changed" in pats  # 2 of 2 eligible, not 2 of 16
    few = [_e("text: reworded", f"deck {i}") for i in range(3)] + [_e("text: summary box removed", f"deck {i}") for i in range(20)]
    assert "text: reworded" not in [r["pattern"] for r in rules_from(few, [])]  # 3 of 20 < 25%


def test_source_row_in_a_sheet_is_not_also_a_table_rule():
    from firm_memory.standard import rules_from
    es = []
    for i in range(3):
        d = f"model {i} (xlsx)"
        es += [_e("text: source line added", d), _e("table: rows added", d)]
    assert [r["pattern"] for r in rules_from(es, [])] == ["text: source line added"]


def test_rules_ranked_by_share_of_eligible_deliverables_then_sum_grade():
    # research log R3a/H23: an Excel-only habit in 2 of 2 sheets outranks text seen in 2 of 8 deliverables
    decks = [E(deck=f"d{i}", pat="text: reworded", grade=5) for i in (1, 2)] + [E(deck=f"d{i}", pat=f"x{i}") for i in range(3, 7)]
    sheets = [E(deck=f"s{i} (xlsx)", pat="format: number format changed", grade=1) for i in (1, 2)]
    ties = [E(deck=f"d{i}", pat="text: cut >20%", grade=1) for i in (1, 2)]  # same share as reworded, lower sum
    assert [r["pattern"] for r in rules_from(decks + sheets + ties, [])] == [
        "format: number format changed", "text: reworded", "text: cut >20%"]


def test_exact_replays_cannot_flip_a_tied_rule():
    edits = [_e("font: size down", "A"), _e("font: size down", "B"),
             _e("font: size up", "C"), _e("font: size up", "D")]
    edits[0]["factors"] = {"recency": 1, "who": 1}
    replay = dict(reversed(list(edits[0].items())), factors={"who": 1, "recency": 1})
    assert rules_from(edits, []) == []
    assert rules_from(edits + [replay] * 20, []) == []


def test_replay_filter_preserves_distinct_sources_and_events():
    edit = dict(_e("title: lengthened", "Board"), from_version="v1", author="A")
    events = [edit] + [dict(edit, **change) for change in (
        {"matter": "other"}, {"deliverable": "Update"}, {"from_version": "v0"},
        {"to_version": "v3"}, {"from_slide": 2}, {"slide": 2}, {"author": "B"},
        {"before": "x"}, {"after": "y"}, {"event_id": "second"},
    )]
    rule, = rules_from(events + [dict(e) for e in events], [])
    assert (rule["edits"], rule["sum_grade"], rule["deliverables"], rule["matters"]) == (
        len(events), len(events), 3, 2)


def test_exemplar_limit_applies_to_distinct_masked_pairs_per_pattern():
    pattern = "title: lengthened"
    edits = [E(pat=pattern, matter=m, before=m, after=m + " revenue") for m in ("Alpha", "Beta")]
    edits.append(E(pat=pattern, grade=0.5, before="Other", after="Other revenue"))
    masked = lambda text: text.replace("Alpha", "[X]").replace("Beta", "[X]")
    examples = exemplars_for([{"pattern": pattern}], edits, masked)
    assert [(e["before"], e["after"]) for e in examples] == [
        ("[X]", "[X] revenue"), ("Other", "Other revenue")]
