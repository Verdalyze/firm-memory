import io
import json

from firm_memory.mcp import Server


def _srv():
    def boom(a):
        raise ValueError("bad")

    return Server("fm", "1", [
        {"name": "echo", "description": "d", "inputSchema": {"type": "object"}, "fn": lambda a: a["x"]},
        {"name": "boom", "description": "d", "inputSchema": {"type": "object"}, "fn": boom},
    ])


def _call(name, args=None):
    return {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args or {}}}


def test_initialize_and_list():
    s = _srv()
    r = s.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}})
    assert r["result"]["serverInfo"] == {"name": "fm", "version": "1"}
    assert r["result"]["capabilities"] == {"tools": {}}
    assert r["result"]["protocolVersion"] == "2025-03-26"
    r = s.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert [t["name"] for t in r["result"]["tools"]] == ["echo", "boom"]
    assert "fn" not in r["result"]["tools"][0]


def test_call_ok_and_error():
    s = _srv()
    assert s.handle(_call("echo", {"x": "hi"}))["result"] == {"content": [{"type": "text", "text": "hi"}], "isError": False}
    for r in (s.handle(_call("boom")), s.handle(_call("nope"))):
        assert r["result"]["isError"] is True and "error" not in r
    assert "bad" in s.handle(_call("boom"))["result"]["content"][0]["text"]


def test_notification_no_reply():
    assert _srv().handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None


def test_unknown_method():
    assert _srv().handle({"jsonrpc": "2.0", "id": 3, "method": "x/y"})["error"]["code"] == -32601


def test_run_loop_over_streams():
    lines = [json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}),
             json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
             json.dumps(_call("echo", {"x": "yo"}))]
    out = io.StringIO()
    _srv().run(io.StringIO("\n".join(lines) + "\n"), out)
    rows = [json.loads(x) for x in out.getvalue().splitlines()]
    assert len(rows) == 2 and rows[0]["result"] == {} and rows[1]["result"]["content"][0]["text"] == "yo"


def test_parse_error():
    out = io.StringIO()
    _srv().run(io.StringIO("{nope\n"), out)
    r = json.loads(out.getvalue())
    assert r["id"] is None and r["error"]["code"] == -32700


def test_bad_params_are_errors_and_server_survives():
    s = _srv()
    bad = [
        {"method": "tools/call", "params": []},
        {"method": "initialize", "params": "x"},
        {"method": "tools/call", "params": {"name": ["echo"], "arguments": {}}},
        {"method": "tools/call", "params": {"name": "echo", "arguments": ["x"]}},
    ]
    for m in bad:
        r = s.handle({"jsonrpc": "2.0", "id": 1, **m})
        assert r["error"]["code"] == -32602, m
    r = s.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "echo", "arguments": {}}})
    assert r["result"]["isError"] is True  # tool KeyError stays a tool result
    out = io.StringIO()
    s.run(io.StringIO(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": []}) + "\n" + json.dumps(_call("echo", {"x": "ok"})) + "\n"), out)
    assert len(out.getvalue().splitlines()) == 2
