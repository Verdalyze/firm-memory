"""MCP tools over the latest APPROVED export and the visual library. Never reads drafts or the raw store."""
import json
import re
from pathlib import Path

from . import brief, export, grade, layout_examples, standard
from .firm_store import check_firm

NONE = "No approved house standard exists yet."
NO_LIB = "No visual library is configured (start the server with --library FILE)."
_SCHEMA = lambda **p: {"type": "object", "properties": {k: {"type": "string", "description": v} for k, v in p.items()}}


FAILED = "the latest approved export failed verification; re-approve it"


def _s(a: dict, key: str) -> str:
    v = a.get(key)
    if v is not None and not isinstance(v, str):
        raise ValueError(f"{key} must be a string")
    return v or ""


def _match(text: str, query: str) -> bool:
    return all(w in text.lower() for w in query.lower().split())


def _rules(md: str) -> list[str]:
    out, inside = [], False
    for line in md.splitlines():
        if not inside:
            inside = line.strip() == "## Rules"
            continue
        if line.strip() == "## Exemplars":
            break
        if not line.strip():
            continue
        # Model drafts may have prose or bullets. Anonymisation masks list numbers too.
        if not out or re.match(r"^(?:(?:\d+|\[X\])[.)]|[-*+]|#{1,6})\s", line):
            out.append(line)
        else:
            out[-1] += "\n" + line
    return out


def _chart_rule(text):
    prefix = standard.TEMPLATES["chart: "].partition("{pattern}")[0] + "chart: "
    if not text.startswith(prefix):
        return False
    sides = text[len(prefix):].split(" → ")
    allowed = grade._CHARTS | {"other"}
    return len(sides) == 2 and all(side == "none" or all(t in allowed for t in side.split(", "))
                                    for side in sides)


def _fixed_rules(md: str) -> list[str] | None:
    """Only emit built-in strings. Reject free text and ambiguous section boundaries."""
    lines = md.splitlines()
    if not lines or not lines[0].startswith("# House standard: "):
        return None
    sections = [line for line in lines[1:] if line.lstrip().startswith("#")]
    if sections != ["## Rules", export.EXEMPLARS_HEADING] or lines[4:6] != ["## Rules", ""]:
        return None
    if any("```" in line or "~~~" in line for line in lines):
        return None
    headings = {t.partition(" (")[0] for t in standard.TEMPLATES.values() if "{pattern}" not in t}
    out = []
    edits = 0
    end = lines.index(export.EXEMPLARS_HEADING)
    for i, line in enumerate(lines[6:end - 1], 1):
        m = re.fullmatch(r"([0-9]+)\. (.+) \(([0-9]{1,9}) edits across [0-9]{1,9} deliverables, [0-9]{1,9} matters\)\.", line)
        if not m or m[1] != str(i) or (m[2] not in headings and not _chart_rule(m[2])):
            return None
        edits += int(m[3])
        out.append(m[2])
    summary = f"Drawn from {len(out)} rules supported by {edits} graded edits."
    if lines[end - 1] or lines[1:4] != ["", summary, ""]:
        return None
    return out


def tools_for(store: Path, library: Path | None, *, firm: str | None = None, rules_only: bool = False) -> list[dict]:
    store = Path(store)

    def verified():  # re-read on every call so a new approval is served without a restart
        if any(path.is_symlink() for path in (store, store / "exports", store / "exports.jsonl")):
            return FAILED
        if firm is not None:
            try:
                check_firm(store, firm, bind=False)
            except ValueError:
                return FAILED
        got = export.approved_export(store)
        if not got:
            return FAILED if export.rows(store) else NONE
        if firm is not None:
            directory, row = got
            # Earlier ledgers omit the firm. The approved hash also covers the heading.
            with (directory / "standard.md").open(encoding="utf-8") as standard:
                heading = standard.readline().rstrip("\r\n")
            if row.get("firm", firm) != firm or heading != f"# House standard: {firm}":
                return FAILED
        return got

    def house(_):
        got = verified()
        if isinstance(got, str):
            return got
        d, meta = got
        return f"Export {d.name}, approved {meta.get('at', 'unknown')}\n\n" + (d / "standard.md").read_text(encoding="utf-8")

    def rules(a):
        got = verified()
        if isinstance(got, str):
            return got
        q = _s(a, "query")
        md = (got[0] / "standard.md").read_text(encoding="utf-8")
        items = _fixed_rules(md) if rules_only else _rules(md)
        if items is None:
            return FAILED
        hit = [r for r in items if _match(r, q)]
        return "\n".join(hit) or "No matching rules."

    def exemplars(a):
        got = verified()
        if isinstance(got, str):
            return got
        p = got[0] / "exemplars.jsonl"
        rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.is_file() else []
        pat = _s(a, "pattern").lower()
        hit = [r for r in rows if pat in r["pattern"].lower()]
        return json.dumps(hit, indent=1, ensure_ascii=False) if hit else "No matching exemplars."

    def entries():
        return json.loads(Path(library).read_text(encoding="utf-8"))["entries"]

    def vtypes(a):
        if not library:
            return NO_LIB
        keys = ("id", "name", "slides", "banks", "chart_types")
        q = _s(a, "query")
        hit = [{k: e[k] for k in keys} for e in entries() if _match(f"{e['id']} {e['name']}", q)]
        return json.dumps(hit, indent=1) if hit else "No matching visual types."

    def vtype(a):
        if not library:
            return NO_LIB
        i = _s(a, "id")
        e = next((e for e in entries() if e["id"] == i), None)
        return json.dumps(e, indent=1) if e else f"No visual type with id {i!r}."

    T = lambda n, d, s, f: {"name": n, "description": d, "inputSchema": s, "fn": f}
    tools = [
        T("work_brief", "Instructions for one exhibit stage. Design and review include approved rules. Use independent for original work without a reference page, or enhance for an optional layout.",
          brief.SCHEMA, lambda a: brief.instructions(a, rules, FAILED)),
        T("house_standard", "The full approved house standard, with export number and approval date.", _SCHEMA(), house),
        T("rules", "Approved house rules; with a query, only rules containing every word.", _SCHEMA(query="words to match"), rules),
        T("exemplars", "Approved before/after exemplars, optionally filtered by pattern substring.", _SCHEMA(pattern="pattern substring"), exemplars),
        T("layout_examples", "Optional public exhibit measurements and checks by role and page format. No deal evidence or house rules.",
          layout_examples.SCHEMA, layout_examples.lookup),
        T("visual_types", "Slide types from the visual library; optional query.", _SCHEMA(query="words to match"), vtypes),
        T("visual_type", "One full visual library entry by id.", {**_SCHEMA(id="entry id"), "required": ["id"]}, vtype),
    ]
    return [t for t in tools if t["name"] in {"rules", "work_brief"}] if rules_only else tools
