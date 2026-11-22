import json
from pathlib import Path, PurePath

from firm_memory import ingest as ing
from firm_memory.sync import safe_part, sync
from firm_memory.versions import deliverable_key, version_order
from pptxfix import make_pptx


class FakeGraph:
    """In-memory Graph: tree maps folder item id -> children; versions maps item id -> list (newest first)."""

    def __init__(self, tree, versions, blobs):
        self.tree, self.versions, self.blobs, self.downloads = tree, versions, blobs, []

    def get_json(self, url):
        if url == "/sites/host.sharepoint.com:/sites/Firm":
            return {"id": "S"}
        if url == "/sites/S/drive":
            return {"id": "D"}
        assert url.startswith("/drives/D/root:/"), url
        return {"id": "ROOT", "name": url.rsplit("/", 1)[-1], "folder": {}}

    def paged(self, url):
        parts = url.split("/")
        if url.endswith("/children"):
            yield from self.tree[parts[4]]
        else:
            assert url.endswith("/versions"), url
            yield from self.versions[parts[4]]

    def download(self, url, dest):
        self.downloads.append(url)
        data = self.blobs[url]
        Path(dest).write_bytes(data)
        return len(data)


def _v(vid, mod, who="Pat"):
    return {"id": vid, "lastModifiedDateTime": mod, "lastModifiedBy": {"user": {"displayName": who}}}


def _file(i, name):
    return {"id": i, "name": name, "file": {}}


def _graph(extra=()):
    tree = {"ROOT": [{"id": "M1", "name": "Oak", "folder": {}}, {"id": "M2", "name": "Elm", "folder": {}},
                     _file("F0", "Loose.pptx"), _file("X", "notes.docx")],
            "M1": [_file("F1", "Deck.pptx"), {"id": "SUB", "name": "sub", "folder": {}}],
            "SUB": [_file("F2", "Extra.pptx")], "M2": []}
    versions = {"F1": [_v("3.0", "2026-03-01T00:00:00Z", "Cy"), _v("2.0", "2026-02-01T00:00:00Z"), _v("1.0", "2026-01-01T00:00:00Z", "Ann")],
                "F2": [_v("1.0", "2026-01-05T00:00:00Z")], "F0": [_v("1.0", "2026-01-06T00:00:00Z")]}
    blobs = {"/drives/D/items/F1/content": b"F1-3", "/drives/D/items/F1/versions/2.0/content": b"F1-2",
             "/drives/D/items/F1/versions/1.0/content": b"F1-1", "/drives/D/items/F2/content": b"F2-1",
             "/drives/D/items/F0/content": b"F0-1"}
    for i, v, b in extra:
        versions[i].insert(0, v)
        blobs.update(b)
    return FakeGraph(tree, versions, blobs)


def _rows(store):
    return [json.loads(l) for l in (store / "graph" / "manifest.jsonl").read_text().splitlines()]


def test_sync_mirrors_versions_oldest_first(tmp_path):
    g = _graph()
    c = sync(g, "host.sharepoint.com:/sites/Firm", "Path/Matters", tmp_path)
    assert c == {"matters": 3, "files": 3, "versions": 5, "downloaded": 5, "skipped": 0}
    base = tmp_path / "graph"
    assert (base / "Oak" / "Deck v1.pptx").read_bytes() == b"F1-1"
    assert (base / "Oak" / "Deck v3.pptx").read_bytes() == b"F1-3"
    assert (base / "Oak" / "sub" / "Extra v1.pptx").read_bytes() == b"F2-1"
    assert (base / "Matters" / "Loose v1.pptx").exists()  # loose files: matter named after the folder
    assert "/drives/D/items/F1/content" in g.downloads
    r = [x for x in _rows(tmp_path) if x["path"] == "Oak/Deck v1.pptx"][0]
    assert r == {"matter": "Oak", "path": "Oak/Deck v1.pptx", "item_id": "F1", "version_id": "1.0", "k": 1,
                 "modified": "2026-01-01T00:00:00Z", "modified_by": "Ann"}


def test_sync_incremental_skips_known_versions(tmp_path):
    sync(_graph(), "host.sharepoint.com:/sites/Firm", "Path/Matters", tmp_path)
    g = _graph([("F1", _v("4.0", "2026-04-01T00:00:00Z", "Di"), {"/drives/D/items/F1/content": b"F1-4",
                "/drives/D/items/F1/versions/3.0/content": b"F1-3"})])
    c = sync(g, "host.sharepoint.com:/sites/Firm", "Path/Matters", tmp_path)
    assert (c["downloaded"], c["skipped"], c["versions"]) == (1, 5, 5 + 1)
    assert g.downloads == ["/drives/D/items/F1/content"]
    assert (tmp_path / "graph" / "Oak" / "Deck v4.pptx").read_bytes() == b"F1-4"
    assert len(_rows(tmp_path)) == 6


def test_sync_renumbers_when_older_version_appears(tmp_path):
    sync(_graph(), "host.sharepoint.com:/sites/Firm", "Path/Matters", tmp_path)
    g = _graph([("F1", _v("0.5", "2025-12-01T00:00:00Z"), {"/drives/D/items/F1/versions/0.5/content": b"F1-0"})])
    # listing order must not matter: put the oldest first
    g.versions["F1"].sort(key=lambda v: v["lastModifiedDateTime"])
    sync(g, "host.sharepoint.com:/sites/Firm", "Path/Matters", tmp_path)
    d = tmp_path / "graph" / "Oak"
    assert [(d / f"Deck v{k}.pptx").read_bytes() for k in (1, 2, 3, 4)] == [b"F1-0", b"F1-1", b"F1-2", b"F1-3"]
    assert {x["k"] for x in _rows(tmp_path) if x["item_id"] == "F1"} == {1, 2, 3, 4}


def test_matters_from_first_level_folders(tmp_path):
    c = sync(_graph(), "host.sharepoint.com:/sites/Firm", "Path/Matters", tmp_path)
    assert c["matters"] == 3
    assert {r["matter"] for r in _rows(tmp_path)} == {"Oak", "Matters"}
    assert not (tmp_path / "graph" / "Elm").exists()


def test_safe_part_blocks_traversal():
    assert safe_part("..") == "_" and safe_part("") == "_"
    assert "/" not in safe_part("a/b\\c") and ".." not in safe_part("a..b/../c")
    assert safe_part("Deck (final)-1_x.y") == "Deck (final)-1_x.y"
    assert safe_part("ab\x00\x1fc") == "abc"


def test_names_group_and_order_with_versions_module():
    names = [f"Q4 Review v{k}.pptx" for k in (1, 2, 10)]
    assert {deliverable_key(n) for n in names} == {"q4 review"}
    vs = [{"path": n, "props": {}} for n in reversed(names)]
    assert [v["path"] for v in version_order(vs)] == names


def test_ingest_uses_manifest_authors(tmp_path):
    base = tmp_path / "graph"
    (base / "Oak").mkdir(parents=True)
    props = {"creator": "Zed", "last_modified_by": "Zed", "modified": "2020-01-01T00:00:00Z"}
    for k, t in ((1, "a"), (2, "b")):
        make_pptx(base / "Oak" / f"Deck v{k}.pptx", [{"title": "T", "body": [t]}], props)
    rows = [{"matter": "Oak", "path": "Oak/Deck v2.pptx", "item_id": "F", "version_id": "2.0", "k": 2,
             "modified": "2026-02-01T00:00:00Z", "modified_by": "Pat"}]
    (base / "manifest.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    ing.ingest(base, "acme", tmp_path / "store")
    e = [json.loads(l) for l in (tmp_path / "store" / "edits.jsonl").read_text().splitlines()]
    assert e and all(x["author"] == "Pat" and x["date"] == "2026-02-01T00:00:00Z" for x in e)
    d = [json.loads(l) for l in (tmp_path / "store" / "deliverables.jsonl").read_text().splitlines()]
    assert [x["props"]["last_modified_by"] for x in d] == ["Zed", "Pat"]  # v1 has no row: falls back
