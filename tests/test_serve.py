import io
import json

from firm_memory import cli, serve

STD = "# House standard: f\n\n## Rules\n\n1. Use action titles.\n   Keep them short.\n2. Cut body text.\n\n## Exemplars\n\n- x\n"


def _export(store, n, text, rows=()):
    d = store / "exports" / str(n)
    d.mkdir(parents=True)
    (d / "standard.md").write_text(text)
    (d / "exemplars.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    with (store / "exports.jsonl").open("a") as f:
        f.write(json.dumps({"n": n, "at": "2026-12-01"}) + "\n")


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
