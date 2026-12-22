import json

import pytest

from firm_memory import mcp, serve


def call(tmp_path, **args):
    server = mcp.Server("test", "1", serve.tools_for(tmp_path, None))
    params = {"name": "layout_examples", "arguments": args}
    return server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params})["result"]


def test_table_formats_and_unavailable_matches(tmp_path):
    def examples(canvas):
        result = call(tmp_path, role="peer_table", canvas=canvas)
        assert not result["isError"]
        return json.loads(result["content"][0]["text"])["examples"]

    assert examples("portrait")[0]["data_pt"] == 8
    assert examples("wide")[0]["pitch_pt"] == 20.3
    assert examples("letter_landscape") == []


def test_no_invisible_title_or_deal_payload(tmp_path):
    result = call(tmp_path, role="market_overview", canvas="wide")
    example = json.loads(result["content"][0]["text"])["examples"][0]
    assert "heading_pt" not in example
    assert "Calibri" not in str(example)
    assert "company" not in example and "source_text" not in example


@pytest.mark.parametrize(
    "args",
    [{"role": "other"}, {"canvas": "any", "role": "peer_table"}, {"path": "/tmp/other"}, {"role": None}],
)
def test_no_arbitrary_input(tmp_path, args):
    assert call(tmp_path, **args)["isError"]


def test_all_examples_are_approved_and_searchable(tmp_path):
    from firm_memory.layout_examples import EXAMPLES
    from firm_memory.reference_firms import FIRMS

    all_rows = json.loads(call(tmp_path)["content"][0]["text"])["examples"]
    assert len({r["id"] for r in all_rows}) == len(EXAMPLES)
    for firm, role, canvas, spec in EXAMPLES:
        assert firm in FIRMS
        assert firm not in str(all_rows)
        rows = json.loads(call(tmp_path, role=role, canvas=canvas)["content"][0]["text"])["examples"]
        assert spec["id"] in {r["id"] for r in rows}
        assert all(r["canvas"] == canvas and r["role"] == role for r in rows)


@pytest.mark.parametrize("role,canvas,key,guard", [
    ("forecast_comparison", "wide", "R17", "denominator"),
    ("unit_economics", "letter_landscape", "R18", "interim"),
    ("peer_multiples", "wide", "R19", "median"),
])
def test_linked_views_preserve_the_secondary_lookup(tmp_path, role, canvas, key, guard):
    result = call(tmp_path, role=role, canvas=canvas)
    assert not result["isError"]
    example, = json.loads(result["content"][0]["text"])["examples"]
    assert example["id"] == key
    assert guard in example["check"].lower()
    assert "heading_pt" not in example and "heading_face" not in example
    assert "upright" in example["typography"].lower()
    assert json.loads(call(tmp_path, role=role, canvas="portrait")["content"][0]["text"])["examples"] == []
