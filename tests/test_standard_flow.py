import json

import pytest

from firm_memory import cli, ingest as ing
from pptxfix import make_pptx


def _store(tmp_path):
    root = tmp_path / "in"
    for m in ("Alpha", "Beta"):
        (root / m).mkdir(parents=True)
        p = lambda i: {"creator": "Jane Roe", "last_modified_by": "Jane Roe", "modified": f"2026-1{i}-01T10:00:00Z"}
        make_pptx(root / m / "Deck v1.pptx", [{"title": "Acme overview", "body": ["Acme revenue grew 5 percent in the year to date"]}],
                  p(0), comments=[{"slide": 1, "author": "Jane Roe", "text": "Acme is too wordy", "date": "2026-10-02T00:00:00Z"}])
        make_pptx(root / m / "Deck v2.pptx", [{"title": "Acme growth is driven by pricing and volume", "body": ["Revenue up"]}], p(1))
    store = tmp_path / "store"
    ing.ingest(root, "firm", store)
    names = tmp_path / "names.txt"
    names.write_text("Acme\n")
    return store, names


def _all_text(d):
    return "".join(p.read_text() for p in d.rglob("*") if p.is_file())


def _draft(store, names, capsys, *extra):
    cli.main(["standard", "draft", "--firm", "firm", "--store", str(store), "--names", str(names), *extra])
    out = capsys.readouterr().out.split("\n")
    return out[0], out[1].split()[-1]


def test_draft_approve_flow(tmp_path, capsys):
    store, names = _store(tmp_path)
    review, h = _draft(store, names, capsys, "--model", "none")
    drafts = store / "drafts"
    text = _all_text(drafts)
    assert "Acme" not in text and "Jane Roe" not in text and "Roe" not in text
    assert review.endswith("review.html") and h in (drafts / review.split("/")[-2] / "review.html").read_text()
    did = review.split("/")[-2]
    args = ["standard", "approve", "--firm", "firm", "--store", str(store), "--names", str(names), did, "--by", "me"]
    with pytest.raises(SystemExit):
        cli.main([*args, "--hash", "0" * 64])
    cli.main([*args, "--hash", h])
    assert (store / "exports/1/SKILL.md").exists()
    assert len((store / "exports.jsonl").read_text().splitlines()) == 1
    cli.main(["standard", "list", "--firm", "firm", "--store", str(store)])
    assert "export 1" in capsys.readouterr().out and did in drafts.iterdir().__next__().name


def test_model_reply_with_client_name_refused(tmp_path, capsys, monkeypatch):
    store, names = _store(tmp_path)
    monkeypatch.setattr(cli, "ASK", lambda prompt: "1. Acme must be mentioned.")
    with pytest.raises(SystemExit, match="leak"):
        cli.main(["standard", "draft", "--firm", "firm", "--store", str(store), "--names", str(names), "--model", "sonnet"])
    assert not (store / "drafts").exists()


def test_model_reply_used_when_clean(tmp_path, capsys, monkeypatch):
    store, names = _store(tmp_path)
    monkeypatch.setattr(cli, "ASK", lambda prompt: "1. write takeaway titles (support 4)")
    review, _ = _draft(store, names, capsys, "--model", "sonnet")
    assert "write takeaway titles" in _all_text(store / "drafts")


def test_approve_requires_names_when_draft_used_them(tmp_path, capsys):
    store, names = _store(tmp_path)
    review, h = _draft(store, names, capsys, "--model", "none")
    did = review.split("/")[-2]
    with pytest.raises(SystemExit, match="names"):
        cli.main(["standard", "approve", "--firm", "firm", "--store", str(store), did, "--by", "me", "--hash", h])
    assert not (store / "exports").exists() or not any((store / "exports").iterdir())


def test_draft_keeps_tool_text_readable(tmp_path, capsys):
    store, names = _store(tmp_path)
    review, _ = _draft(store, names, capsys, "--model", "none")
    std = (store / "drafts" / review.split("/")[-2] / "standard.md").read_text()
    assert std.startswith("# House standard") and "## Rules" in std and "## Exemplars" in std
