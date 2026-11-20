"""MCP tools over the latest APPROVED export and the visual library. Never reads drafts or the raw store."""
import json
import re
from pathlib import Path

from . import export

NONE = "No approved house standard exists yet."
NO_LIB = "No visual library is configured (start the server with --library FILE)."
_SCHEMA = lambda **p: {"type": "object", "properties": {k: {"type": "string", "description": v} for k, v in p.items()}}


def _match(text: str, query) -> bool:
    return all(w in text.lower() for w in str(query or "").lower().split())


def _rules(md: str) -> list[str]:
    out, inside = [], False
    for line in md.splitlines():
        if line.startswith("## "):
            inside = line.strip() == "## Rules"
        elif inside and re.match(r"\d+\.", line):
            out.append(line)
        elif inside and out and line.strip():
            out[-1] += "\n" + line
    return out


def tools_for(store: Path, library: Path | None) -> list[dict]:
    store = Path(store)

    def latest():  # re-read on every call so a new approval is served without a restart
        return export.last_export(store)

    def house(_):
        d = latest()
        if not d:
            return NONE
        meta = next((r for r in map(json.loads, (store / "exports.jsonl").read_text().splitlines() if (store / "exports.jsonl").is_file() else [])
                     if r.get("n") == int(d.name)), {})
        return f"Export {d.name}, approved {meta.get('at', 'unknown')}\n\n" + (d / "standard.md").read_text(encoding="utf-8")

    def rules(a):
        d = latest()
        if not d:
            return NONE
        hit = [r for r in _rules((d / "standard.md").read_text(encoding="utf-8")) if _match(r, a.get("query"))]
        return "\n".join(hit) or "No matching rules."

    def exemplars(a):
        d = latest()
        if not d:
            return NONE
        p = d / "exemplars.jsonl"
        rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.is_file() else []
        hit = [r for r in rows if str(a.get("pattern") or "").lower() in r["pattern"].lower()]
        return json.dumps(hit, indent=1, ensure_ascii=False) if hit else "No matching exemplars."

    def entries():
        return json.loads(Path(library).read_text(encoding="utf-8"))["entries"]

    def vtypes(a):
        if not library:
            return NO_LIB
        keys = ("id", "name", "slides", "banks", "chart_types")
        hit = [{k: e[k] for k in keys} for e in entries() if _match(f"{e['id']} {e['name']}", a.get("query"))]
        return json.dumps(hit, indent=1) if hit else "No matching visual types."

    def vtype(a):
        if not library:
            return NO_LIB
        e = next((e for e in entries() if e["id"] == a.get("id")), None)
        return json.dumps(e, indent=1) if e else f"No visual type with id {a.get('id')!r}."

    T = lambda n, d, s, f: {"name": n, "description": d, "inputSchema": s, "fn": f}
    return [
        T("house_standard", "The full approved house standard, with export number and approval date.", _SCHEMA(), house),
        T("rules", "Numbered house rules; with a query, only rules containing every word.", _SCHEMA(query="words to match"), rules),
        T("exemplars", "Approved before/after exemplars, optionally filtered by pattern substring.", _SCHEMA(pattern="pattern substring"), exemplars),
        T("visual_types", "Slide types from the visual library; optional query.", _SCHEMA(query="words to match"), vtypes),
        T("visual_type", "One full visual library entry by id.", {**_SCHEMA(id="entry id"), "required": ["id"]}, vtype),
    ]
