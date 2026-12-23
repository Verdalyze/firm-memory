import io
import json
import os

import pytest

from firm_memory import cli, export, serve

STD = "# House standard: f\n\n## Rules\n\n1. Use action titles.\n   Keep them short.\n2. Cut body text.\n\n## Exemplars\n\n- x\n"


def _export(store, n, text, rows=()):
    d = store / "exports" / str(n)
    d.mkdir(parents=True)
    (d / "standard.md").write_text(text)
    (d / "exemplars.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    with (store / "exports.jsonl").open("a") as f:
        f.write(json.dumps({"n": n, "at": "2026-12-01", "hash": export.draft_hash(d)}) + "\n")


def _call(tools, name, **args):
    return next(t for t in tools if t["name"] == name)["fn"](args)


def test_no_export_message(tmp_path):
    tools = serve.tools_for(tmp_path, None)
    for n in ("house_standard", "rules", "exemplars"):
        assert "No approved" in _call(tools, n)
    assert "no visual library" in _call(tools, "visual_types").lower()


def test_serves_latest_export_only(tmp_path):
    _export(tmp_path, 1, STD.replace("action", "OLD"))
    _export(tmp_path, 2, STD)
    (tmp_path / "exports" / ".tmp").mkdir()
    (tmp_path / "exports" / "junk").mkdir()
    (tmp_path / "drafts" / "d1").mkdir(parents=True)
    (tmp_path / "drafts" / "d1" / "standard.md").write_text("SECRET")
    tools = serve.tools_for(tmp_path, None)
    out = _call(tools, "house_standard")
    assert "Export 2" in out and "2026-12-01" in out and "action titles" in out
    assert all("SECRET" not in _call(tools, t["name"]) for t in tools if t["name"] != "visual_type")
    _export(tmp_path, 3, STD.replace("action", "NEW"))  # picked up without restart
    assert "NEW" in _call(tools, "house_standard")


REFUSED = "failed verification"


def _all_refused(tmp_path, secret):
    tools = serve.tools_for(tmp_path, None)
    for n in ("house_standard", "rules", "exemplars"):
        out = _call(tools, n)
        assert REFUSED in out and secret not in out


def test_symlinked_export_refused(tmp_path):
    _export(tmp_path, 1, STD)
    d = tmp_path / "drafts" / "d1"
    d.mkdir(parents=True)
    (d / "standard.md").write_text("SECRET")
    (d / "exemplars.jsonl").write_text("")
    with (tmp_path / "exports.jsonl").open("a") as f:
        f.write(json.dumps({"n": 2, "at": "x", "hash": export.draft_hash(d)}) + "\n")
    os.symlink(d, tmp_path / "exports" / "2")
    _all_refused(tmp_path, "SECRET")


def test_planted_export_without_row_ignored(tmp_path):
    _export(tmp_path, 1, STD)
    d = tmp_path / "exports" / "999"
    d.mkdir()
    (d / "standard.md").write_text("SECRET")
    out = _call(serve.tools_for(tmp_path, None), "house_standard")
    assert "Export 1" in out and "SECRET" not in out


def test_symlinked_file_in_export_refused(tmp_path):
    _export(tmp_path, 1, STD)
    edits = tmp_path / "edits.jsonl"
    edits.write_text("")
    ex = tmp_path / "exports" / "1" / "exemplars.jsonl"
    ex.unlink()
    os.symlink(edits, ex)  # same bytes, so the hash still matches
    edits.write_text("")
    d = tmp_path / "exports" / "1"
    (d / "standard.md").write_text(STD)
    _all_refused(tmp_path, "SECRET")


def test_modified_export_refused_not_older(tmp_path):
    _export(tmp_path, 1, STD.replace("action", "OLD"))
    _export(tmp_path, 2, STD)
    with (tmp_path / "exports" / "2" / "standard.md").open("a") as f:
        f.write("\nSECRET\n")
    _all_refused(tmp_path, "SECRET")
    assert "OLD" not in _call(serve.tools_for(tmp_path, None), "house_standard")


def test_non_string_args(tmp_path):
    _export(tmp_path, 1, STD)
    lib = tmp_path / "l.json"
    lib.write_text(json.dumps({"entries": []}))
    tools = serve.tools_for(tmp_path, lib)
    for name, k in (("rules", "query"), ("exemplars", "pattern"), ("visual_types", "query"), ("visual_type", "id")):
        for bad in (["a"], 5, {"a": 1}):
            with pytest.raises(ValueError, match="must be a string"):
                _call(tools, name, **{k: bad})


def test_rules_query(tmp_path):
    _export(tmp_path, 1, STD)
    tools = serve.tools_for(tmp_path, None)
    assert _call(tools, "rules", query="SHORT action") == "1. Use action titles.\n   Keep them short."
    assert _call(tools, "rules").count("\n") == 2
    assert "No matching" in _call(tools, "rules", query="zzz")


def test_exemplars_filter(tmp_path):
    _export(tmp_path, 1, STD, [{"pattern": "title: lengthened", "before": "a", "after": "b"}, {"pattern": "text: cut", "before": "c", "after": "d"}])
    tools = serve.tools_for(tmp_path, None)
    got = json.loads(_call(tools, "exemplars", pattern="TITLE"))
    assert [r["after"] for r in got] == ["b"] and len(json.loads(_call(tools, "exemplars"))) == 2


def test_visual_types_and_entry(tmp_path):
    lib = tmp_path / "lib.json"
    e = {"id": "football-field", "name": "Football field", "slides": 9, "banks": 3, "chart_types": ["bar"], "recipe": "R"}
    lib.write_text(json.dumps({"built": "x", "pack": None, "entries": [e, {**e, "id": "timeline", "name": "Timeline"}]}))
    tools = serve.tools_for(tmp_path, lib)
    assert [x["id"] for x in json.loads(_call(tools, "visual_types", query="field"))] == ["football-field"]
    assert "recipe" not in _call(tools, "visual_types") and json.loads(_call(tools, "visual_type", id="timeline"))["name"] == "Timeline"
    assert "No visual type" in _call(tools, "visual_type", id="nope")


def test_cli_serve_stdio(tmp_path, monkeypatch, capsys):
    _export(tmp_path, 1, STD)
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "rules", "arguments": {}}}]
    out = io.StringIO()
    monkeypatch.setattr("sys.stdin", io.StringIO("".join(json.dumps(m) + "\n" for m in msgs)))
    monkeypatch.setattr("sys.stdout", out)
    cli.main(["serve", "--firm", "f", "--store", str(tmp_path)])
    lines = out.getvalue().splitlines()
    assert len(lines) == 1 and "action titles" in json.loads(lines[0])["result"]["content"][0]["text"]


@pytest.mark.parametrize("link", [".", "exports", "exports.jsonl"])
def test_refuses_linked_store_or_approval_path(tmp_path, link):
    first, second = tmp_path / "first", tmp_path / "second"
    _export(second, 1, STD, [{"pattern": "SECOND"}])
    if link != ".":
        first.mkdir()
        if link == "exports":
            (first / "exports.jsonl").write_bytes((second / "exports.jsonl").read_bytes())
        else:
            _export(first, 1, STD, [{"pattern": "SECOND"}])
            (first / "exports.jsonl").rename(first / "old.jsonl")
    (first / link).symlink_to(second / link)
    _all_refused(first, "SECOND")


def test_firm_checked_on_each_approval(tmp_path):
    _export(tmp_path, 1, STD, [{"pattern": "FIRST"}])
    tools = serve.tools_for(tmp_path, None, firm="f")
    assert "FIRST" in _call(tools, "exemplars")
    _export(tmp_path, 2, STD.replace("standard: f", "standard: firm2"), [{"pattern": "SECOND"}])
    for name in ("house_standard", "rules", "exemplars"):
        assert _call(tools, name) == serve.FAILED
    assert "SECOND" in _call(serve.tools_for(tmp_path, None, firm="firm2"), "exemplars")


def test_rejects_conflicting_approval_identity(tmp_path):
    _export(tmp_path, 1, STD)
    ledger = tmp_path / "exports.jsonl"
    ledger.write_text(json.dumps(dict(json.loads(ledger.read_text()), firm="firm2")) + "\n")
    assert _call(serve.tools_for(tmp_path, None, firm="f"), "rules") == serve.FAILED


def test_cli_refuses_another_firms_explicit_store(tmp_path, monkeypatch):
    _export(tmp_path, 1, STD)
    message = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": "house_standard", "arguments": {}}}
    out = io.StringIO()
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(message) + "\n"))
    monkeypatch.setattr("sys.stdout", out)
    cli.main(["serve", "--firm", "other", "--store", str(tmp_path)])
    assert json.loads(out.getvalue())["result"]["content"][0]["text"] == serve.FAILED


@pytest.mark.parametrize("metadata", ["summary.json", ".firm.json"])
def test_checks_store_identity_per_request_without_binding(tmp_path, metadata):
    _export(tmp_path, 1, STD)
    tools = serve.tools_for(tmp_path, None, firm="f")
    assert "action titles" in _call(tools, "rules")
    assert not (tmp_path / ".firm.json").exists()
    (tmp_path / metadata).write_text(json.dumps({"firm": "Other"}))
    assert _call(tools, "rules") == serve.FAILED


def test_brief_separates_roles_and_house_rules(tmp_path):
    _export(tmp_path, 1, STD)
    tools = serve.tools_for(tmp_path, None, firm="f")
    for stage in ("evidence", "analysis", "design", "review"):
        for topic in ("operations", "counterparties", "concentration", "pipeline", "process"):
            result = _call(tools, "work_brief", topic=topic, stage=stage)
            assert ("action titles" in result) == (stage in ("design", "review"))
            assert "Optional visual" not in result
    assert "clustered" in _call(tools, "work_brief", topic="operations", stage="design", mode="enhance")
    (tmp_path / "exports/1/standard.md").write_text("SECRET")
    assert _call(tools, "work_brief", topic="process", stage="design") == serve.FAILED
    assert "SECRET" not in _call(tools, "work_brief", topic="process", stage="analysis")
    with pytest.raises(ValueError):
        _call(tools, "work_brief", topic="process", stage="review", path="/tmp")


def test_design_brief_keeps_evidence_bearing_graphics(tmp_path):
    tools=serve.tools_for(tmp_path,None)
    for topic,element in [('concentration','doughnut'),('process','funnel'),('pipeline','funnel'),('counterparties','matrix')]:
        result=_call(tools,'work_brief',topic=topic,stage='design',mode='enhance')
        assert element in result
        assert 'inventory' in result
    assert 'repeated layouts' in _call(tools,'work_brief',topic='process',stage='review')


def test_independent_work_brief_needs_no_visual_or_exemplar(tmp_path):
    _export(tmp_path, 1, STD, [dict(pattern="title", before="PRIVATE", after="OTHER")])
    tools = serve.tools_for(tmp_path, None, firm="f")
    for stage in ("evidence", "analysis", "design", "review"):
        result = _call(tools, "work_brief", topic="pricing", stage=stage, mode="independent")
        assert "recurring" in result and "break-even" in result
        assert ("action titles" in result) == (stage in ("design", "review"))
        assert all(t not in result for t in ("PRIVATE", "Optional visual", "mapped bank page", "## Exemplars"))
    _export(tmp_path, 2, STD.replace("action titles", "topic titles"))
    assert "topic titles" in _call(tools, "work_brief", topic="process", stage="design", mode="independent")
    (tmp_path / "exports/2/standard.md").write_text("tampered")
    assert _call(tools, "work_brief", topic="process", stage="review", mode="independent") == serve.FAILED


@pytest.mark.parametrize("mode", ["house", "enhance", "independent"])
def test_brief_requires_a_decision_reason_for_extra_detail(tmp_path, mode):
    tools = serve.tools_for(tmp_path, None)
    for stage in ("evidence", "analysis", "design", "review"):
        brief = _call(tools, "work_brief", topic="operations", stage=stage, mode=mode)
        if stage in ("design", "review"):
            assert "comparison, calculation basis or breakpoint" in brief
            assert "only if removing it" in brief
            assert "make or verify the decision" in brief
            assert "Link it directly to the affected figure" in brief
        else:
            assert "only if removing it" not in brief


def test_process_brief_keeps_bidder_identity_and_conditions(tmp_path):
    tools = serve.tools_for(tmp_path, None)
    for stage in ("evidence", "analysis", "design", "review"):
        brief = _call(tools, "work_brief", topic="process", stage=stage, mode="independent")
        for phrase in ("bidder and date", "screening", "participation", "unchanged count"):
            assert phrase in brief
        assert "bidder columns" not in brief
    enhance = _call(tools, "work_brief", topic="process", stage="design", mode="enhance")
    assert "bidder columns" in enhance and "stable cohort" in enhance


@pytest.mark.parametrize("topic", ["operations", "pricing", "process"])
def test_independent_exhibit_focus(tmp_path, topic):
    tools = serve.tools_for(tmp_path, None)
    design = _call(tools, "work_brief", topic=topic, stage="design", mode="independent")
    review = _call(tools, "work_brief", topic=topic, stage="review", mode="independent")
    assert "one primary exhibit" in design and "exact lookup" in design
    assert "align" in design and "additional panel" in design
    assert "missing cases" in review and "Hide each panel" in review
    assert "one primary exhibit" not in _call(tools, "work_brief", topic=topic, stage="design", mode="house")


def _template_export():
    from firm_memory import standard
    rules = [{"edits": 123, "text": standard.TEMPLATES[k].format(edits=123, deliverables=5, matters=2)}
             for k in ("font: bold off", "title: shortened")]
    examples = [dict(pattern="title: shortened", before="sunfish", after="mackerel")]
    return standard.render_standard("f", rules, examples)


def test_rules_only_cli_limits_discovery_and_calls(tmp_path, monkeypatch):
    _export(tmp_path, 1, _template_export(), [dict(pattern="sunfish")])
    calls = [{"method": "tools/list"}] + [
        {"method": "tools/call", "params": {"name": name, "arguments": args}}
        for name, args in [("house_standard", {}), ("exemplars", {}), ("visual_type", {"id": "x"}),
                           ("rules", {"query": "shorten"}),
                           ("work_brief", {"topic": "operations", "stage": "design"})]]
    stdin = "".join(json.dumps(dict(msg, jsonrpc="2.0", id=i)) + "\n" for i, msg in enumerate(calls))
    out = io.StringIO()
    monkeypatch.setattr("sys.stdin", io.StringIO(stdin))
    monkeypatch.setattr("sys.stdout", out)
    cli.main(["serve", "--firm", "f", "--store", str(tmp_path), "--rules-only"])
    assert all(secret not in out.getvalue() for secret in ("sunfish", "mackerel", "123 edits"))
    results = [json.loads(line)["result"] for line in out.getvalue().splitlines()]
    assert {t["name"] for t in results[0]["tools"]} == {"rules", "work_brief"}
    assert all(r["isError"] for r in results[1:4])
    assert results[4]["content"][0]["text"] == "Reviewers shorten slide titles"
    assert "Reviewers shorten slide titles" in results[5]["content"][0]["text"]


@pytest.mark.parametrize("old,new", [
    ("## Rules", "## Rules\n## Rules"), ("## Rules", "~~~\n## Rules\n~~~"),
    ("## Exemplars", ""), ("## Exemplars", "## Examples"),
    ("## Exemplars", "## Exemplars\n## Exemplars"), ("## Exemplars", "```\n## Exemplars\n```"),
    ("123 edits", "123sunfish edits"), ("123 edits", "１２３ edits"),
    ("Reviewers shorten slide titles", "Reviewers change the chart type, shown as chart: sunfish"),
    ("Reviewers shorten slide titles", "Reviewers make this edit: sunfish"),
    ("Reviewers shorten slide titles", "Reviewers shorten slide titles\nsunfish"),
    ("2 matters).", "2 matters).\n## Other\nsunfish"),
])
def test_rules_only_rejects_ambiguous_export_and_brief(tmp_path, old, new):
    _export(tmp_path, 1, _template_export())
    tools = serve.tools_for(tmp_path, None, firm="f", rules_only=True)
    assert "shorten" in _call(tools, "rules")
    _export(tmp_path, 2, _template_export().replace(old, new))
    assert _call(tools, "rules") == serve.FAILED
    for mode in ("independent", "house", "enhance"):
        for stage in ("design", "review"):
            assert _call(tools, "work_brief", mode=mode, topic="process", stage=stage) == serve.FAILED


def test_rules_only_all_fixed_templates_and_exemplar_aliases(tmp_path):
    from firm_memory import standard
    fixed = [t for t in standard.TEMPLATES.values() if "{pattern}" not in t]
    rules = [dict(edits=6, text=t.format(edits=6, deliverables=5, matters=4)) for t in fixed]
    aliases = [f"projectmargin{chr(97 + i // 26)}{chr(97 + i % 26)}" for i in range(100)]
    examples = [dict(pattern="font: size up", before=a, after=a) for a in aliases]
    _export(tmp_path, 1, standard.render_standard("f", rules, examples), examples)
    full = serve.tools_for(tmp_path, None, firm="f")
    for name in ("house_standard", "exemplars"):
        result = _call(full, name)
        assert all(a in result for a in aliases)
    safe = serve.tools_for(tmp_path, None, firm="f", rules_only=True)
    result = _call(safe, "rules")
    assert len(result.splitlines()) == len(fixed)
    assert not any(a in result for a in aliases)
    assert _call(safe, "rules", query="projectmargin") == "No matching rules."
    for mode in ("house", "enhance", "independent"):
        for stage in ("evidence", "analysis", "design", "review"):
            text = _call(safe, "work_brief", stage=stage, mode=mode, topic="pricing")
            assert not any(a in text for a in aliases)
            assert (result in text) == (stage in ("design", "review"))
    _export(tmp_path, 2, standard.render_standard("other", rules, []))
    assert _call(safe, "rules") == serve.FAILED


@pytest.mark.parametrize("transition", [
    "barChart → lineChart", "none → barChart", "barChart → other",
    "barChart, lineChart → doughnutChart",
])
def test_restricted_chart_vocabulary(tmp_path, transition):
    replacement = "Reviewers change the chart type, shown as chart: " + transition
    tools = serve.tools_for(tmp_path, None, firm="f", rules_only=True)
    for i, text in enumerate([transition, transition + ", sunfish"], 1):
        _export(tmp_path, i, _template_export().replace(
            "Reviewers shorten slide titles", "Reviewers change the chart type, shown as chart: " + text))
        for value in (_call(tools, "rules"), _call(tools, "work_brief", topic="process", stage="design")):
            if i == 1:
                assert replacement in value and "123" not in value
            else:
                assert value == serve.FAILED
