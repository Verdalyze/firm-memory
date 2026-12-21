import json

import pytest

from firm_memory.mcp import Server

PRIVATE = "/synthetic/Example-Client/board-notes.pptx"


@pytest.mark.parametrize("failure", [ValueError, KeyError, OSError, RuntimeError])
def test_tool_error_omits_private_diagnostics(failure):
    def fail(args):
        raise failure(PRIVATE)

    server = Server("test", "1", [{"name": "read", "fn": fail}])
    reply = server.handle({"id": 5, "method": "tools/call", "params": {"name": "read"}})
    assert reply["id"] == 5 and reply["result"]["isError"]
    assert reply["result"]["content"][0]["text"]
    assert PRIVATE not in json.dumps(reply)


def test_internal_error_omits_private_diagnostics(monkeypatch):
    def fail(msg):
        raise RuntimeError(PRIVATE)

    server = Server("test", "1", [])
    monkeypatch.setattr(server, "_handle", fail)
    reply = server.handle({"id": 6, "method": "ping"})
    assert reply["error"]["code"] == -32603
    assert PRIVATE not in json.dumps(reply)


def test_unknown_names_are_not_echoed():
    server = Server("test", "1", [])
    tool = server.handle({"id": 7, "method": "tools/call", "params": {"name": PRIVATE}})
    method = server.handle({"id": 8, "method": PRIVATE})
    assert tool["result"]["isError"] and method["error"]["code"] == -32601
    assert PRIVATE not in json.dumps([tool, method])
