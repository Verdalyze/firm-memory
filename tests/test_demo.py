import socket
from pathlib import Path

import pytest

from firm_memory import cli, demo
from firm_memory.office import read_pptx
from firm_memory.versions import deliverable_key

REPO = Path(__file__).resolve().parents[1]


def test_build_writes_a_fictional_history(tmp_path):
    decks = demo.build(tmp_path / "out")
    files = sorted(decks.rglob("*.pptx"))
    assert len({f.parent.name for f in files}) == 3
    keys = {(f.parent.name, deliverable_key(f.name)) for f in files}
    assert len(keys) >= 4 and 12 <= len(files) <= 16
    cs = [c for f in files for c in read_pptx(f)["comments"]]
    replies = [c for c in cs if c["reply_to"]]
    assert replies and all(c["text"].startswith("Done") for c in replies)
    assert any(c["status"] == "resolved" for c in cs if not c["reply_to"])


def test_demo_learns_house_rules_without_network_or_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setattr(socket, "socket", lambda *a, **k: (_ for _ in ()).throw(AssertionError("network used")))
    r = cli.demo_run(tmp_path / "out")
    pats = [x["pattern"] for x in r["rules"]]
    assert len(pats) >= 3 and "title: topic → sentence" in pats
    assert {"text: source line added", "text: summary box removed", "text: numbers reformatted"} <= set(pats)
    assert r["summary"]["comments"] > 0 and r["summary"]["versions"] >= 12
    assert r["review"].is_file() and (r["export"] / "SKILL.md").is_file() and (r["export"] / "instructions.md").is_file()
    assert "Falcon" not in (r["export"] / "SKILL.md").read_text()  # client codenames are redacted
    assert not (tmp_path / "home").exists()


def test_demo_refuses_repo_and_non_empty_dirs(tmp_path):
    with pytest.raises(ValueError):
        demo.build(REPO / "demo-out")
    (tmp_path / "full").mkdir()
    (tmp_path / "full" / "x.txt").write_text("keep me")
    with pytest.raises(ValueError):
        demo.build(tmp_path / "full")
    assert not (REPO / "demo-out").exists()


def test_cli_demo_prints_paths_and_rules(tmp_path, capsys):
    cli.main(["demo", "--out", str(tmp_path / "out")])
    out = capsys.readouterr().out
    assert str(tmp_path / "out") in out and "review.html" in out and "SKILL.md" in out
    assert "versions" in out and "comments" in out and "full-sentence takeaways" in out
    with pytest.raises(SystemExit):
        cli.main(["demo", "--out", str(tmp_path / "out")])


def test_demo_includes_word_and_excel_and_learns_from_them(tmp_path):
    from firm_memory.office import read_office
    r = cli.demo_run(tmp_path / "out")
    memos, models = sorted(r["decks"].rglob("*.docx")), sorted(r["decks"].rglob("*.xlsx"))
    assert len(memos) >= 4 and len(models) >= 4
    assert any(read_office(m).get("revisions") for m in memos)  # partner edits arrive as tracked changes
    assert any(c["reply_to"] for m in models for c in read_office(m)["comments"])  # threaded Excel comments
    pats = [x["pattern"] for x in r["rules"]]
    assert "format: number format changed" in pats
    assert "Falcon" not in (r["export"] / "SKILL.md").read_text()
