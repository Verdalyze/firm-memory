import json

import pytest

from firm_memory import chart_mcp
from test_chart_range import _book


def call(server, name, **args):
    reply = server.handle({"id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}})
    return reply["result"]["content"][0]["text"]


@pytest.fixture
def pinned(tmp_path, monkeypatch):
    def fake(rows, units, title, out, timing):
        assert timing == "effective"
        assert rows[1][1] == "0.75" and units == "fraction"
        out.write(b"75%")

    monkeypatch.setattr(chart_mcp, "_render", fake)
    path = _book(tmp_path)
    target = tmp_path / "output.pptx"
    server = chart_mcp.server(path, "Inputs", "B2:C3", "fraction", "Private title", target, timing="effective")
    return server, target


def test_only_pinned_selection_and_fresh_output(pinned):
    server, target = pinned
    assert "Private title" not in str(server.handle({"id": 1, "method": "tools/list"}))
    status = json.loads(call(server, "chart_status"))
    assert set(status) == {"state", "revision"} and status["state"] == "ready"
    assert "Sales" not in str(status) and "0.75" not in str(status)
    assert "bad value" in call(server, "chart_status", path="different.xlsx")
    assert "bad value" in call(server, "export_chart", revision=status["revision"], address="A1:D50")
    assert "bad value" in call(server, "export_chart", revision="other")
    assert not target.exists()
    assert call(server, "export_chart", revision=status["revision"]) == "exported"
    assert target.read_bytes() == b"75%"
    target.write_bytes(b"existing")
    assert call(server, "export_chart", revision=status["revision"]) != "exported"
    assert target.read_bytes() == b"existing"


def test_changed_selection_requires_local_repin(tmp_path, pinned):
    server, target = pinned
    rev = json.loads(call(server, "chart_status"))["revision"]
    _book(tmp_path, value='<c r="C3"><v>0.25</v></c>')
    assert json.loads(call(server, "chart_status")) == {"state": "changed"}
    assert call(server, "export_chart", revision=rev) == "changed"
    assert not target.exists()


def test_change_during_render_is_caught(tmp_path, pinned, monkeypatch):
    server, target = pinned
    rev = json.loads(call(server, "chart_status"))["revision"]
    def replace(*args):
        _book(tmp_path, value='<c r="C3"><v>0.99</v></c>')
    monkeypatch.setattr(chart_mcp, "_render", replace)
    assert call(server, "export_chart", revision=rev) == "changed"
    assert not target.exists()


def test_real_export_repin_and_excluded_cells(tmp_path):
    from zipfile import ZipFile
    from firm_memory.excel import XN

    def save(value, other):
        path = _book(tmp_path)
        with ZipFile(path) as z:
            parts = {key: z.read(key) for key in z.namelist()}
        data = [("Date", "2025E", "2026E", other), ("2024-01-03", "0.75", "0.67"),
                ("2024-03-31", value, "0.65")]
        rows = []
        for i, row in enumerate(data, 1):
            cells = "".join(f'<c r="{c}{i}" t="inlineStr"><is><t>{v}</t></is></c>'
                            for c, v in zip("ABCD", row))
            rows.append(f'<row r="{i}">{cells}</row>')
        parts["xl/sheet.xml"] = (f'<worksheet xmlns="{XN[1:-1]}"><sheetData>'
                                 + "".join(rows) + "</sheetData></worksheet>")
        with ZipFile(path, "w") as z:
            for key, content in parts.items():
                z.writestr(key, content)
        return path

    target = tmp_path / "chart.pptx"
    args = (save("0.74", "OutsideSelection"), "Inputs", "A1:C3", "fraction", "Margins", target)
    original = chart_mcp.server(*args, timing="snapshot")
    revision = json.loads(call(original, "chart_status"))["revision"]
    save("0.73", "OutsideSelection")
    assert call(original, "export_chart", revision=revision) == "changed"
    current = chart_mcp.server(*args, timing="snapshot")
    assert "bad value" in call(current, "export_chart", revision=revision)
    save("0.73", "OutsideSelectionEdited")
    fresh = json.loads(call(current, "chart_status"))["revision"]
    assert call(current, "export_chart", revision=fresh) == "exported"
    with ZipFile(target) as z:
        xml = z.read("ppt/slides/slide1.xml")
        assert b"2025E  73%" in xml and b"2025E  74%" not in xml
        assert all(b"OutsideSelection" not in z.read(part) for part in z.namelist())


def test_reviewed_export_rechecks_the_original_selection_on_relaunch(tmp_path, monkeypatch):
    from firm_memory.chart_review import capture_review
    path = _book(tmp_path)
    out = tmp_path / "exhibit.pptx"
    receipt = tmp_path / "review.json"
    scope = (path, "Inputs", "B2:C3", "fraction")
    args = (*scope, "Example", out)
    options = dict(timing="snapshot", review=receipt, as_of="2026-01-14")
    capture_review(receipt, *scope, "snapshot", options["as_of"])
    with pytest.raises(ValueError):
        chart_mcp.server(*args, timing="snapshot", review=receipt)
    with pytest.raises(ValueError):
        chart_mcp.server(*args, timing="snapshot", as_of=options["as_of"])
    session = chart_mcp.server(*args, **options)
    rev = json.loads(call(session, "chart_status"))["revision"]
    _book(tmp_path, value='<c r="C3"><v>0.74</v></c>')
    assert call(session, "export_chart", revision=rev) == "changed"
    with pytest.raises(ValueError):
        chart_mcp.server(*args, **options)
    assert not out.exists()
