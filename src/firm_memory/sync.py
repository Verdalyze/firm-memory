"""Mirror every version of every .pptx, .docx and .xlsx in a SharePoint folder into store/graph for ingestion.

Layout: store/graph/<matter>/<relative dirs>/<stem> v<k>.<ext>; files directly in the synced folder go to
matter "_root". The manifest lives outside the mirror, at store/graph-manifest.jsonl.
"""
import json
import unicodedata
import urllib.parse
from pathlib import Path

from .harvest import atomic_write
from .office import SUFFIXES

ROOT_MATTER = "_root"
MAX_STEM = 150  # bytes


def safe_part(name: str) -> str:
    """One path component: no separators, no '..', no control or odd chars; Unicode letters/digits kept."""
    s = unicodedata.normalize("NFC", name).replace("..", "")
    s = "".join(c for c in s if c.isalnum() or c in "-_.() ").strip(" .")
    return s or "_"


def _wanted(name: str) -> bool:
    return name.lower().endswith(SUFFIXES) and not name.startswith("~$")


def _ext(name: str) -> str:
    return name.rsplit(".", 1)[-1].lower()


def _stem(name: str) -> str:
    s = safe_part(name.rsplit(".", 1)[0])
    while len(s.encode()) > MAX_STEM:
        s = s[:-1]
    return s.rstrip(" .") or "_"


def _who(d: dict):
    return ((d.get("lastModifiedBy") or {}).get("user") or {}).get("displayName")


def _walk(graph, drive, folder_id, rel=()):
    for it in graph.paged(f"/drives/{drive}/items/{folder_id}/children"):
        if "folder" in it:
            yield from _walk(graph, drive, it["id"], rel + (safe_part(it["name"]),))
        elif _wanted(it["name"]):
            yield it, rel


def _write_manifest(path: Path, rows) -> None:
    atomic_write(path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode())


def _remove(base: Path, rel: str) -> None:
    """Delete one mirrored file; never outside the mirror, never through a symlink."""
    p = base / rel
    root = base.resolve()
    if p.is_symlink() or not p.is_file() or not p.parent.resolve().is_relative_to(root):
        return
    p.unlink()
    for d in p.parents:
        if d.resolve() == root:
            break
        try:
            d.rmdir()
        except OSError:
            break


def sync(graph, site: str, folder: str, store: Path) -> dict:
    base = Path(store) / "graph"
    base.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    base.mkdir(mode=0o700, exist_ok=True)
    mpath = Path(store) / "graph-manifest.jsonl"
    old = [json.loads(l) for l in mpath.read_text().splitlines()] if mpath.exists() else []
    known = {(r["item_id"], r["version_id"]): r for r in old}
    sid = graph.get_json("/sites/" + urllib.parse.quote(site, safe="/:"))["id"]
    drive = graph.get_json(f"/sites/{sid}/drive")["id"]
    root = graph.get_json(f"/drives/{drive}/root:/" + urllib.parse.quote(folder.strip("/"), safe="/"))
    jobs = []  # (matter, item, rel dirs)
    matters = set()
    for it in graph.paged(f"/drives/{drive}/items/{root['id']}/children"):
        if "folder" in it:
            m = safe_part(it["name"])
            matters.add(m)
            jobs += [(m, f, rel) for f, rel in _walk(graph, drive, it["id"])]
        elif _wanted(it["name"]):
            matters.add(ROOT_MATTER)
            jobs.append((ROOT_MATTER, it, ()))
    counts = {"matters": len(matters), "files": len(jobs), "versions": 0, "downloaded": 0, "skipped": 0}
    rows, moves, fetch, taken = [], [], [], set()
    for matter, it, rel in sorted(jobs, key=lambda j: j[1]["id"]):  # id order: collision suffixes are deterministic
        vs = sorted(graph.paged(f"/drives/{drive}/items/{it['id']}/versions"),
                    key=lambda v: (v["lastModifiedDateTime"], v["id"]))
        current = max(vs, key=lambda v: v["lastModifiedDateTime"])["id"] if vs else None
        stem = _stem(it["name"])
        key = (tuple(p.casefold() for p in (matter, *rel)), stem.casefold())
        if key in taken:  # same local name in one directory (case-insensitive): later item gets its id
            stem = _stem(it["name"])[:MAX_STEM - 9].rstrip(" .") + f" [{safe_part(it['id'][:6])}]"
        taken.add(key)
        for k, v in enumerate(vs, 1):
            path = "/".join((matter, *rel, f"{stem} v{k}.{_ext(it['name'])}"))
            row = {"matter": matter, "path": path, "item_id": it["id"], "version_id": v["id"], "k": k,
                   "modified": v["lastModifiedDateTime"], "modified_by": _who(v)}
            counts["versions"] += 1
            url = f"/drives/{drive}/items/{it['id']}/" + ("content" if v["id"] == current else f"versions/{v['id']}/content")
            if (prev := known.get((it["id"], v["id"]))):
                counts["skipped"] += 1
                if prev["path"] != path:  # k shifted (older version appeared) or file moved/renamed
                    moves.append((prev["path"], path, url, row))
            else:
                counts["downloaded"] += 1
                fetch.append((url, base / path, row))
            rows.append(row)
    tmp = []  # two-phase rename so k shifts (v1->v2, v2->v3) never overwrite each other
    for src, dst, url, row in moves:
        s = base / src
        if not s.exists() and (base / (src + ".mv")).exists():
            s = base / (src + ".mv")  # a previous run died between the two phases
        if not s.is_file():  # lost locally: download it again instead of failing
            counts["downloaded"] += 1
            counts["skipped"] -= 1
            fetch.append((url, base / dst, row))
            continue
        t = base / (src + ".mv")
        if s != t:
            s.replace(t)
        tmp.append((t, base / dst))
    for t, dst in tmp:
        dst.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        t.replace(dst)
    new_paths = {r["path"] for r in rows}
    for r in old:  # versions or items gone from SharePoint
        if r["path"] not in new_paths:
            _remove(base, r["path"])
    pending = {id(r) for _, _, r in fetch}
    done = [r for r in rows if id(r) not in pending]
    _write_manifest(mpath, done)  # manifest always matches the disk, so a crash below is resumable
    for url, dest, row in fetch:  # after the renames, so a new v1 never clobbers a file still waiting to become v2
        dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        graph.download(url, dest)
        done.append(row)
        _write_manifest(mpath, [r for r in rows if r in done])  # shortcut: O(n^2) rewrites, fine at deck scale
    return counts
