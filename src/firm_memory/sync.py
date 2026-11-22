"""Mirror every version of every .pptx in a SharePoint folder into store/graph for ingestion."""
import json
import re
from pathlib import Path

from .harvest import atomic_write

_BAD = re.compile(r"[^\w \-.()]", re.ASCII)


def safe_part(name: str) -> str:
    """One path component: no separators, no '..', no control or odd chars, same on any OS."""
    s = _BAD.sub("", name.replace("..", "")).strip(" .")
    return s or "_"


def _who(d: dict):
    return ((d.get("lastModifiedBy") or {}).get("user") or {}).get("displayName")


def _walk(graph, drive, folder_id, rel=()):
    for it in graph.paged(f"/drives/{drive}/items/{folder_id}/children"):
        if "folder" in it:
            yield from _walk(graph, drive, it["id"], rel + (safe_part(it["name"]),))
        elif it["name"].lower().endswith(".pptx") and not it["name"].startswith("~$"):
            yield it, rel


def sync(graph, site: str, folder: str, store: Path) -> dict:
    base = Path(store) / "graph"
    base.mkdir(parents=True, exist_ok=True)
    mpath = base / "manifest.jsonl"
    old = [json.loads(l) for l in mpath.read_text().splitlines()] if mpath.exists() else []
    known = {(r["item_id"], r["version_id"]): r for r in old}
    sid = graph.get_json(f"/sites/{site}")["id"]
    drive = graph.get_json(f"/sites/{sid}/drive")["id"]
    root = graph.get_json(f"/drives/{drive}/root:/{folder.strip('/')}")
    root_name = safe_part(folder.strip("/").rsplit("/", 1)[-1])
    jobs = []  # (matter, item, rel dirs)
    matters = set()
    for it in graph.paged(f"/drives/{drive}/items/{root['id']}/children"):
        if "folder" in it:
            m = safe_part(it["name"])
            matters.add(m)
            jobs += [(m, f, rel) for f, rel in _walk(graph, drive, it["id"])]
        elif it["name"].lower().endswith(".pptx") and not it["name"].startswith("~$"):
            matters.add(root_name)
            jobs.append((root_name, it, ()))
    counts = {"matters": len(matters), "files": len(jobs), "versions": 0, "downloaded": 0, "skipped": 0}
    rows, moves, fetch = [], [], []
    for matter, it, rel in jobs:
        vs = sorted(graph.paged(f"/drives/{drive}/items/{it['id']}/versions"),
                    key=lambda v: (v["lastModifiedDateTime"], v["id"]))
        current = max(vs, key=lambda v: v["lastModifiedDateTime"])["id"] if vs else None
        stem = safe_part(it["name"][:-5])
        for k, v in enumerate(vs, 1):
            path = "/".join((matter, *rel, f"{stem} v{k}.pptx"))
            row = {"matter": matter, "path": path, "item_id": it["id"], "version_id": v["id"], "k": k,
                   "modified": v["lastModifiedDateTime"], "modified_by": _who(v)}
            counts["versions"] += 1
            if (prev := known.get((it["id"], v["id"]))):
                counts["skipped"] += 1
                if prev["path"] != path:  # k shifted (older version appeared) or file moved/renamed
                    moves.append((prev["path"], path))
            else:
                counts["downloaded"] += 1
                url = f"/drives/{drive}/items/{it['id']}/" + ("content" if v["id"] == current else f"versions/{v['id']}/content")
                fetch.append((url, base / path))
            rows.append(row)
    tmp = []  # two-phase rename so k shifts (v1->v2, v2->v3) never overwrite each other
    for src, dst in moves:
        t = base / (src + ".mv")
        (base / src).replace(t)
        tmp.append((t, base / dst))
    for t, dst in tmp:
        dst.parent.mkdir(parents=True, exist_ok=True)
        t.replace(dst)
    for url, dest in fetch:  # after the renames, so a new v1 never clobbers a file still waiting to become v2
        dest.parent.mkdir(parents=True, exist_ok=True)
        graph.download(url, dest)
    # shortcut: versions gone from SharePoint are dropped from the manifest but their local files stay
    atomic_write(mpath, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode())
    return counts
