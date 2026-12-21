"""Minimal stdio MCP server: JSON-RPC 2.0, one JSON message per line."""
import json

KNOWN = ("2024-11-05", "2025-03-26", "2025-06-18")


class _Invalid(Exception):
    pass


class Server:
    def __init__(self, name, version, tools):
        self.name, self.version = name, version
        self.tools = {t["name"]: t for t in tools}

    def _call(self, p):
        if not isinstance(p.get("name"), str) or not isinstance(p.get("arguments") or {}, dict):
            raise _Invalid("name must be a string and arguments an object")
        t = self.tools.get(p.get("name"))
        if t is None:
            return {"content": [{"type": "text", "text": "Unknown tool. Check tools/list."}], "isError": True}
        try:
            return {"content": [{"type": "text", "text": t["fn"](p.get("arguments") or {})}], "isError": False}
        except Exception as e:
            # Tool exceptions may contain private file paths or document text.
            text = "The tool could not complete the request."
            if isinstance(e, (ValueError, KeyError)):
                text = "The tool encountered a bad value. Check the arguments and source data."
            elif isinstance(e, OSError):
                text = "The tool could not access a resource. Check availability and permissions."
            return {"content": [{"type": "text", "text": text}], "isError": True}

    def handle(self, msg):
        if not isinstance(msg, dict):
            return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "invalid request"}}
        if "id" not in msg:
            return None
        try:
            return self._handle(msg)
        except _Invalid as e:
            code, text = -32602, str(e)
        except Exception:  # a bad message must never kill the server
            code, text = -32603, "internal error"
        return {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": code, "message": text}}

    def _handle(self, msg):
        method, p = msg.get("method"), msg.get("params")
        if p is None:
            p = {}
        if not isinstance(p, dict):
            raise _Invalid("params must be an object")
        if method == "initialize":
            v = p.get("protocolVersion")
            res = {"protocolVersion": v if v in KNOWN else KNOWN[-1], "capabilities": {"tools": {}},
                   "serverInfo": {"name": self.name, "version": self.version}}
        elif method == "ping":
            res = {}
        elif method == "tools/list":
            res = {"tools": [{k: v for k, v in t.items() if k != "fn"} for t in self.tools.values()]}
        elif method == "tools/call":
            res = self._call(p)
        else:
            return {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": "method not found"}}
        return {"jsonrpc": "2.0", "id": msg["id"], "result": res}

    def run(self, stdin, stdout):
        for line in stdin:
            if not line.strip():
                continue
            try:
                resp = self.handle(json.loads(line))
            except json.JSONDecodeError:
                resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
            if resp is not None:
                stdout.write(json.dumps(resp) + "\n")
                stdout.flush()
