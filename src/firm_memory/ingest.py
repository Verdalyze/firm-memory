"""Local-only ingestion of a firm's .pptx, .docx and .xlsx deliverables. No network, no subprocess."""
import hashlib
import json
from collections import defaultdict
from datetime import date
from pathlib import Path, PurePath

from .firm_store import check_firm, validate_firm
from .grade import grade_edits
from .harvest import atomic_write
from .office import SUFFIXES, read_office
from .versions import deliverable_key, edits_for, version_order


def _check_store(store: Path) -> Path:
    store = store.expanduser()
    if store.is_symlink():
        raise ValueError("firm store must not be a link")
    store = store.resolve()
    for d in (store, *store.parents):
        py = d / "pyproject.toml"
        if py.is_file() and 'name = "firm-memory"' in py.read_text(errors="ignore"):
            raise ValueError("store must be outside the firm-memory repo")
    return store


def _jsonl(rows) -> bytes:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode()


def ingest(folder: Path, firm: str, store: Path | None = None, roles: dict | None = None,
           now: date | None = None, manifest: Path | None = None) -> dict:
    folder = Path(folder)
    validate_firm(firm)
    store = _check_store(store or Path.home() / ".firm-memory" / firm)
    check_firm(store, firm)
    fingerprints = {}
    by_matter: dict[str, list] = defaultdict(list)
    errors, files = [], 0
    mf = Path(manifest) if manifest else None  # written by `graph sync`: SharePoint authors/dates beat file core properties
    mrows = {r["path"]: r for r in map(json.loads, mf.read_text().splitlines())} if mf and mf.is_file() else {}
    for f in sorted(folder.glob("**/*")):
        if not f.is_file() or f.suffix.lower() not in SUFFIXES or f.name.startswith("~$"):
            continue
        files += 1
        rel = f.relative_to(folder)
        matter = rel.parts[0] if len(rel.parts) > 1 else folder.resolve().name
        try:
            v = read_office(f)
            with f.open("rb") as stream:
                fingerprints[v["path"]] = hashlib.file_digest(stream, "sha256").digest()
            if (row := mrows.get(rel.as_posix())):
                for prop, key in (("last_modified_by", "modified_by"), ("modified", "modified")):
                    if row.get(key):
                        v["props"][prop] = row[key]
            by_matter[matter].append(v)
        except Exception as e:  # unreadable file: record type only, never content
            errors.append({"path": str(f), "error": type(e).__name__})
    versions = [v for vs in by_matter.values() for v in vs]
    by_path = {v["path"]: v for v in versions}
    edits, deliverables, comments, finals = [], [], [], {}
    histories = set()
    duplicates = 0
    for matter, vs in by_matter.items():
        edits += edits_for(matter, vs)
        groups: dict[str, list] = defaultdict(list)
        for v in vs:
            groups[deliverable_key(PurePath(v["path"]).name)].append(v)
        for key, g in groups.items():
            g = version_order(g)
            # Preserve matter boundaries. Warn about repeats without deciding which copy is authoritative.
            signature = tuple(fingerprints[v["path"]] for v in g)
            duplicate = signature in histories
            histories.add(signature)
            duplicates += duplicate
            finals[(matter, key)] = g[-1]  # a matter is a hard boundary
            for v in g:
                deliverables.append({"matter": matter, "deliverable": key, "version": v["path"],
                                     "final": v is g[-1], "duplicate_history": duplicate, "slides": len(v["slides"]), "props": v["props"]})
                comments += [{"matter": matter, "deliverable": key, "version": v["path"], **c} for c in v["comments"]]
    if now is None:  # recency is measured from the newest version in the store
        mods = [v["props"]["modified"][:10] for v in versions if v["props"].get("modified")]
        now = date.fromisoformat(max(mods)) if mods else date.today()
    graded = grade_edits(edits, by_path, finals, roles or {}, now)
    stats: dict[str, list] = defaultdict(list)
    for e in graded:
        stats[e["pattern"]].append(e["grade"])
    top = sorted(([p, len(g), sum(g) / len(g)] for p, g in stats.items()), key=lambda r: (-r[1], -r[2], r[0]))
    summary = {"duplicate_histories": duplicates, "firm": firm, "files": files, "deliverables": len({(d["matter"], d["deliverable"]) for d in deliverables}),
               "versions": len(versions), "edits": len(graded), "comments": len(comments), "top_patterns": top[:15]}
    for name, data in (("deliverables.jsonl", _jsonl(deliverables)), ("edits.jsonl", _jsonl(graded)),
                       ("comments.jsonl", _jsonl(comments)), ("errors.jsonl", _jsonl(errors)),
                       ("summary.json", json.dumps(summary, indent=2).encode())):
        atomic_write(store / name, data)
    return summary
