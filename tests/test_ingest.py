import json
import os
import socket
from pathlib import Path

import pytest

from firm_memory import cli, ingest as ing
from firm_memory.pptx_write import make_pptx

SECRET = "Zorblax Holdings"


def _slide(title, body):
    return {"title": title, "body": body}


def _tree(root: Path):
    a = root / "Oak"
    a.mkdir(parents=True)
    p = lambda i: {"creator": "Ann", "last_modified_by": "Pat", "modified": f"2026-1{i}-01T10:00:00Z"}
    make_pptx(a / "Oak Deck v1.pptx", [_slide("Overview", ["Revenue grew 5 percent"]), _slide("Old", ["gone"])],
              p(0), comments=[{"slide": 1, "author": "Pat", "text": "tighten this", "date": "2026-10-02T00:00:00Z"}])
    make_pptx(a / "Oak Deck v2.pptx", [_slide("Overview", [f"{SECRET} revenue rose"])], p(1))
    make_pptx(a / "Oak Deck v3.pptx", [_slide("Overview", [f"{SECRET} revenue rose"]), _slide("New", ["extra"])], p(2))
    (root / "Other").mkdir()
    make_pptx(root / "Other" / "Solo.pptx", [_slide("Solo", ["x"])])
    (root / "Other" / "~$Solo.pptx").write_bytes(b"lock")
    (root / "Other" / "bad.pptx").write_bytes(b"not a zip")


def test_ingest_end_to_end(tmp_path):
    _tree(tmp_path / "in")
    store = tmp_path / "store"
    s = ing.ingest(tmp_path / "in", "acme", store, roles={"Pat": "partner"})
    assert (s["files"], s["deliverables"], s["versions"], s["comments"]) == (5, 2, 4, 1)
    assert s["edits"] > 0
    edits = [json.loads(l) for l in (store / "edits.jsonl").read_text().splitlines()]
    assert all(e["grade"] > 0 and e["factors"]["who"] == 1.0 for e in edits)
    c = json.loads((store / "comments.jsonl").read_text().splitlines()[0])
    assert (c["matter"], c["text"]) == ("Oak", "tighten this") and c["version"].endswith("v1.pptx")
    summ = (store / "summary.json").read_text()
    assert SECRET not in summ and "tighten" not in summ and "Oak" not in summ and "Overview" not in summ
    err = json.loads((store / "errors.jsonl").read_text())
    assert set(err) == {"path", "error"} and err["error"] == "ValueError"


def test_store_refuses_repo_path(tmp_path):
    _tree(tmp_path / "in")
    repo = Path(__file__).resolve().parents[1]
    with pytest.raises(ValueError):
        ing.ingest(tmp_path / "in", "x", repo / "store")


def test_no_network_or_subprocess(tmp_path, monkeypatch):
    src = Path(ing.__file__).parent
    for m in ("office", "versions", "grade", "ingest"):
        text = (src / f"{m}.py").read_text()
        for bad in ("socket", "urllib", "http", "subprocess", "requests", "llm"):
            assert f"import {bad}" not in text and f"from {bad}" not in text, (m, bad)
        assert "from .harvest import atomic_write" in text or m != "ingest"
        assert "firm_memory.harvest" not in text and "firm_memory.llm" not in text
    def boom(*a, **k):
        raise AssertionError("network used")
    monkeypatch.setattr(socket, "socket", boom)
    _tree(tmp_path / "in")
    ing.ingest(tmp_path / "in", "acme", tmp_path / "store")


def test_cli_ingest(tmp_path, capsys):
    _tree(tmp_path / "in")
    (tmp_path / "roles.json").write_text('{"Pat": "partner"}')
    cli.main(["ingest", str(tmp_path / "in"), "--firm", "acme", "--roles", str(tmp_path / "roles.json"),
              "--store", str(tmp_path / "store")])
    out = capsys.readouterr().out
    assert "4 versions" in out and SECRET not in out and "Overview" not in out
    assert (tmp_path / "store" / "summary.json").exists()


@pytest.mark.skipif(os.name != "posix", reason="POSIX file modes")
def test_ingest_creates_private_store_files(tmp_path):
    store = tmp_path / "store"
    _tree(tmp_path / "in")
    ing.ingest(tmp_path / "in", "acme", store)
    assert store.stat().st_mode & 0o777 == 0o700
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in store.iterdir() if p.is_file())


def test_ingest_rejects_firm_change_before_overwriting_summary(tmp_path):
    store = tmp_path / "store"
    ing.ingest(tmp_path / "in", "acme", store)
    before = (store / "summary.json").read_bytes()
    with pytest.raises(ValueError):
        ing.ingest(tmp_path / "in", "other", store)
    assert (store / "summary.json").read_bytes() == before


def test_ingest_rejects_invalid_firm_even_with_explicit_store(tmp_path):
    store = tmp_path / "store"
    with pytest.raises(ValueError, match="firm"):
        ing.ingest(tmp_path / "in", "invalid/name", store)
    assert not store.exists()


def test_ingest_preserves_store_link_check(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "store"
    link.symlink_to(target, target_is_directory=True)
    with pytest.raises(ValueError, match="link"):
        ing.ingest(tmp_path / "in", "acme", link)
    assert not list(target.iterdir())


def test_copied_histories_warn_only_in_local_review(tmp_path):
    import shutil

    root, store = tmp_path / "in", tmp_path / "store"
    _tree(root)
    shutil.copytree(root / "Oak", root / "Second")
    shutil.copytree(root / "Oak", root / "Third")
    # Matching final files alone are insufficient.
    make_pptx(root / "Third" / "Oak Deck v1.pptx", [_slide("Different", ["Changed"])])
    report = ing.ingest(root, "acme", store)
    assert report["duplicate_histories"] == 1
    assert report["deliverables"] == 4
    review, digest = cli.standard_draft("acme", store)
    assert "Repeated file histories: 1" in review.read_text()
    approved = cli.standard_approve("acme", store, review.parent.name, digest, "reviewer")
    assert "Repeated file histories" not in (approved / "standard.md").read_text()
