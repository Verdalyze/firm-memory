"""Draft, review, hash-bound approval and export formats for the house standard."""
from __future__ import annotations

import difflib
import hashlib
import html
import json
import os
import re
import shlex
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from firm_memory.harvest import atomic_write

EXPORTED_DRAFT_FILES = ("standard.md", "exemplars.jsonl")  # hashed, leak-checked and exported
DRAFT_FILES = {*EXPORTED_DRAFT_FILES, "redactions.jsonl", "uncertain.jsonl", "draft.json", "review.html"}
EXEMPLARS_HEADING = "## Exemplars"  # standard.md contract: exemplars follow this heading


def _hash(files: dict[str, bytes]) -> str:
    h = hashlib.sha256()
    for name in sorted(files):
        h.update(name.encode() + b"\0" + files[name] + b"\0")
    return h.hexdigest()


def write_draft(store: Path, files: dict[str, str], meta: dict) -> tuple[str, str]:
    base = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    drafts = store / "drafts"
    store.mkdir(mode=0o700, parents=True, exist_ok=True)
    drafts.mkdir(mode=0o700, exist_ok=True)
    draft_id, n = base, 1
    while True:
        try:
            (drafts / draft_id).mkdir(mode=0o700)
            break
        except FileExistsError:
            n += 1
            draft_id = f"{base}-{n}"
    d = drafts / draft_id
    raw = {k: v.encode() for k, v in files.items()}
    for k, v in raw.items():
        atomic_write(d / k, v)
    h = _hash({k: v for k, v in raw.items() if k in EXPORTED_DRAFT_FILES})
    atomic_write(d / "draft.json", json.dumps({**meta, "id": draft_id, "hash": h}, indent=1).encode())
    return draft_id, h


def draft_hash(draft_dir: Path) -> str:
    return _hash({n: (draft_dir / n).read_bytes() for n in EXPORTED_DRAFT_FILES if (draft_dir / n).is_file()})


def draft_dir(store: Path, draft_id: str) -> Path:
    if not re.fullmatch(r"\d{14}(-\d+)?", draft_id):
        raise ValueError("bad draft id")
    return store / "drafts" / draft_id


def _exports(store: Path) -> list[Path]:
    root = store / "exports"
    if not root.is_dir():
        return []
    return sorted((p for p in root.iterdir() if re.fullmatch(r"\d+", p.name, re.ASCII)), key=lambda p: int(p.name))


def last_export(store: Path) -> Path | None:
    e = _exports(store)
    return e[-1] if e else None


def rows(store: Path) -> list[dict]:
    f = store / "exports.jsonl"
    out = []
    for line in f.read_text(encoding="utf-8").splitlines() if f.is_file() else []:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and isinstance(r.get("n"), int) and isinstance(r.get("hash"), str):
            out.append(r)
    return sorted(out, key=lambda r: r["n"])


def approved_export(store: Path) -> tuple[Path, dict] | None:
    """The newest approved export, only if its files still hash to what approval recorded. No fallback to older ones."""
    all_rows = rows(store)
    if not all_rows:
        return None
    row = all_rows[-1]
    d = store / "exports" / str(row["n"])
    if d.is_symlink() or not d.is_dir() or any(p.is_symlink() for p in d.rglob("*")):
        return None
    return (d, row) if draft_hash(d) == row["hash"] else None


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8") if p.is_file() else ""


def review_html(draft_dir: Path, previous: Path | None) -> str:
    e = html.escape
    meta = json.loads(_read(draft_dir / "draft.json") or "{}")
    did, h = meta.get("id", draft_dir.name), meta.get("hash") or draft_hash(draft_dir)
    std = _read(draft_dir / "standard.md")
    old = _read(previous / "standard.md") if previous else ""
    diff = "\n".join(difflib.unified_diff(old.splitlines(), std.splitlines(), "previous export", "this draft", lineterm=""))
    ex = "\n".join(e(json.dumps(json.loads(l), indent=1)) for l in _read(draft_dir / "exemplars.jsonl").splitlines() if l.strip())
    unc: dict[str, int] = {}
    for l in _read(draft_dir / "uncertain.jsonl").splitlines():
        if l.strip():
            ph = json.loads(l).get("placeholder", "")
            unc[ph] = unc.get(ph, 0) + 1
    unc_html = "".join(f"<li>{e(k)} x{v}</li>" for k, v in unc.items()) or "<li>none</li>"
    args = ["firm-memory", "standard", "approve", "--firm", meta.get("firm", "FIRM"),
            "--store", str(draft_dir.parent.parent.resolve()), did, "--hash", h, "--by", "NAME"]
    if meta.get("names"):
        args.extend(["--names", "NAMES_FILE"])
    cmd = shlex.join(args)
    coverage = ""
    if meta.get("coverage"):
        edited, total = meta["coverage"]
        coverage = (f"<p>Graded edits appear in {int(edited)} of {int(total)} deliverables. "
                    "Rule support uses only edited deliverables of eligible formats. "
                    "Check whether those files represent the intended audience.</p>")
    if meta.get("duplicate_histories"):
        coverage += (f"<p><strong>Repeated file histories: {int(meta['duplicate_histories'])}.</strong> "
                     "Identical ordered files can inflate support. Check copies before approving. "
                     "If copies are accidental, ingest an independent set and draft again.</p>")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Review {e(did)}</title>
<style>body{{font:15px system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem}}
pre{{background:#f4f4f4;padding:1rem;white-space:pre-wrap}}.h{{font:700 1.4rem monospace;word-break:break-all}}</style></head>
<body><h1>Draft {e(did)}</h1>
<p class="h">{e(did)}<br>{e(h)}</p>
{coverage}
<h2>Standard (rules and exemplars)</h2><pre>{e(std)}</pre>
<h2>Exemplar records</h2><pre>{ex}</pre>
<h2>Uncertain spans redacted</h2><ul>{unc_html}</ul>
<h2>Diff against last approved export</h2><pre>{e(diff) or "no changes"}</pre>
<h2>Approve</h2><pre>{e(cmd)}</pre>
</body></html>
"""


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "firm"


def skill_md(firm: str, standard: str) -> str:
    return (f"---\nname: {_slug(firm)}-house-standard\n"
            f"description: Use when drafting or reviewing {firm} client deliverables, to apply the firm's house standard.\n"
            f"---\n\n{standard}")


def instructions_md(standard: str, cap: int = 8000) -> str:
    if len(standard) > cap and EXEMPLARS_HEADING in standard:
        standard = standard.split(EXEMPLARS_HEADING)[0]
    if len(standard) <= cap:
        return standard
    cut = standard[:cap]
    if standard[cap] != "\n":  # cap landed mid-line: drop the partial line
        cut = cut.rsplit("\n", 1)[0] if "\n" in cut else ""
    return cut.rstrip() + "\n"


def approve(store: Path, draft_id: str, hash: str, by: str,
            leak: Callable[[str], list[str]], firm: str) -> Path:
    d = draft_dir(store, draft_id)
    if d.is_symlink() or not all((d / n).is_file() for n in EXPORTED_DRAFT_FILES):
        raise ValueError(f"draft {draft_id} not found")
    if any(p.name not in DRAFT_FILES or p.is_symlink() or not p.is_file() for p in d.iterdir()):
        raise ValueError("draft holds unexpected files; nothing exported")
    raw = {n: (d / n).read_bytes() for n in EXPORTED_DRAFT_FILES}  # read once: these bytes are hashed, checked, written
    if _hash(raw) != hash:
        raise ValueError("draft changed since review")
    text = raw["standard.md"].decode("utf-8")
    meta = json.loads(_read(d / "draft.json") or "{}")
    heading = text.partition("\n")[0].rstrip("\r")
    house_standard = heading.startswith("# House standard:")
    if house_standard and (heading != f"# House standard: {firm}" or meta.get("firm", firm) != firm):
        raise ValueError("draft belongs to a different firm")
    out = {**raw, "SKILL.md": skill_md(firm, text).encode(), "instructions.md": instructions_md(text).encode()}
    kinds = sorted({k for b in out.values() for k in leak(b.decode("utf-8"))})
    if kinds:
        raise ValueError(f"leak check failed: {', '.join(kinds)}")
    lock = store / ".approve.lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise ValueError(f"another approval is running (if none is, delete {lock})") from None
    try:
        os.close(fd)
        exports = store / "exports"
        exports.mkdir(mode=0o700, parents=True, exist_ok=True)
        n = 1 + len(_exports(store))
        tmp, final = exports / f".tmp-{n}", exports / str(n)
        shutil.rmtree(tmp, ignore_errors=True)
        try:
            tmp.mkdir(mode=0o700)
            for name, b in out.items():
                atomic_write(tmp / name, b)
            tmp.rename(final)
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)
            raise
        row = {"n": n, "draft_id": draft_id, "hash": hash, "by": by,
               "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "rules": meta.get("rules"), "exemplars": meta.get("exemplars")}
        if house_standard:
            row["firm"] = firm
        fd = os.open(store / "exports.jsonl", os.O_CREAT | os.O_APPEND | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    finally:
        lock.unlink(missing_ok=True)
    return final


def listing(store: Path) -> list[str]:
    out = []
    drafts = store / "drafts"
    for p in sorted(drafts.iterdir()) if drafts.is_dir() else []:
        out.append(f"draft {p.name}")
    for p in _exports(store):
        out.append(f"export {p.name}")
    return out


def truncation_note(export_dir: Path) -> str | None:
    """Warn when instructions.md had to be cut to the 8,000-character limit of Copilot agents and ChatGPT GPTs/Projects."""
    full = (Path(export_dir) / "standard.md").read_text()
    short = (Path(export_dir) / "instructions.md").read_text()
    if len(short) >= len(full.rstrip()):
        return None
    return (f"note: instructions.md holds {len(short):,} of {len(full):,} characters (the 8,000-character limit of "
            "Copilot agents and ChatGPT GPTs/Projects). Paste it as the instructions, and upload standard.md as a "
            "knowledge file so nothing is lost.")
