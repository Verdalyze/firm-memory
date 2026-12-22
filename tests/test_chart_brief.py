import json
from io import StringIO

import pytest

from firm_memory.chart_mcp import read_brief

BRIEF = dict(title="Forecast changes", units="fraction", timing="snapshot")


def test_read_portable_brief():
    assert read_brief(StringIO(json.dumps(BRIEF)), "fraction", "snapshot") == BRIEF["title"]


@pytest.mark.parametrize("change", [dict(path="other.xlsx"), dict(out="other.pptx"),
                                    dict(address="A1:Z100"), dict(units="number"), dict(title=None),
                                    dict(timing="effective"), dict(title="x\ny"), dict(title=" "),
                                    dict(title="x"*151), dict(rows=[[1]])])
def test_rejects_expanded_or_conflicting_brief(change):
    with pytest.raises(ValueError):
        read_brief(StringIO(json.dumps({**BRIEF, **change})), "fraction", "snapshot")


@pytest.mark.parametrize("bad", ["[]", "{}", "a"*4100, '{"title":"x","title":"y","units":"fraction","timing":"snapshot"}'])
def test_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        read_brief(StringIO(bad), "fraction", "snapshot")


def test_local_brief_uses_pinned_source_and_refuses_overwrite(tmp_path, monkeypatch):
    import sys
    from firm_memory import chart_mcp
    from test_chart_range import _book

    source = _book(tmp_path)
    target = tmp_path / "chart.pptx"
    path = tmp_path / "request.json"
    path.write_text(json.dumps(BRIEF))
    monkeypatch.setattr(sys, "argv", ["chart_mcp", str(source), "--sheet", "Inputs", "--range", "B2:C3",
                                     "--timing", "snapshot", "--units", "fraction",
                                     "--brief", str(path), "--out", str(target)])

    def render(rows, units, title, out, timing):
        assert rows[1][1] == "0.75"
        assert (units, title, timing) == ("fraction", "Forecast changes", "snapshot")
        out.write(b"example")

    monkeypatch.setattr(chart_mcp, "_render", render)
    chart_mcp.main()
    with pytest.raises(SystemExit) as exc:
        chart_mcp.main()
    assert exc.value.code == 2 and target.read_bytes() == b"example"


@pytest.mark.parametrize("template", ["\ufeff{}", "```json\r\n{}\r\n```\r\n", "```\n{}\n```"])
def test_single_pasted_json_brief(template):
    assert read_brief(StringIO(template.format(json.dumps(BRIEF))), "fraction", "snapshot") == BRIEF["title"]


@pytest.mark.parametrize("template", ["intro\n```json\n{}\n```", "```json\n{}\n```\n{}", "```json\n{}",
                                      "```python\n{}\n```", "```json\n{}\n```\nnotes"])
def test_never_searches_for_a_brief_in_a_response(template):
    raw = json.dumps(BRIEF)
    with pytest.raises(ValueError):
        read_brief(StringIO(template.format(raw, raw)), "fraction", "snapshot")
