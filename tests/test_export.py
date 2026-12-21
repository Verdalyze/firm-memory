import json
import os

import pytest

from firm_memory.export import (approve, draft_hash, instructions_md, last_export, listing,
                                review_html, write_draft)

STD = "# Standard\n\n1. Reduce type size.\n\n## Exemplars\nbefore -> after\n"


def mk(tmp_path, std=STD):
    return write_draft(tmp_path, {"standard.md": std, "exemplars.jsonl": '{"pattern":"p"}\n'},
                       {"rules": 1, "exemplars": 1, "firm": "Acme & Co"})


def test_draft_hash_stable_and_changes_on_edit(tmp_path):
    did, h = mk(tmp_path)
    d = tmp_path / "drafts" / did
    assert draft_hash(d) == h
    (d / "review.html").write_text("x")
    assert draft_hash(d) == h
    (d / "standard.md").write_text("changed")
    assert draft_hash(d) != h
    assert mk(tmp_path)[0] != did


def test_approve_refuses_changed_draft(tmp_path):
    did, h = mk(tmp_path)
    (tmp_path / "drafts" / did / "standard.md").write_text("edited")
    with pytest.raises(ValueError, match="draft changed since review"):
        approve(tmp_path, did, h, "me", lambda t: [], "Acme")
    assert not (tmp_path / "exports").exists() or not list((tmp_path / "exports").iterdir())


def test_approve_refuses_leak(tmp_path):
    did, h = mk(tmp_path)
    with pytest.raises(ValueError, match="leak check failed: name"):
        approve(tmp_path, did, h, "me", lambda t: ["name"], "Acme")
    assert last_export(tmp_path) is None and not (tmp_path / "exports.jsonl").exists()


def test_approve_writes_export_formats_and_log(tmp_path):
    did, h = mk(tmp_path)
    out = approve(tmp_path, did, h, "ann", lambda t: [], "Acme & Co")
    assert out == tmp_path / "exports" / "1" == last_export(tmp_path)
    assert (out / "SKILL.md").read_text().startswith("---\nname: acme-co-house-standard\ndescription: ")
    assert (out / "instructions.md").is_file() and (out / "standard.md").is_file()
    row = json.loads((tmp_path / "exports.jsonl").read_text())
    assert (row["n"], row["draft_id"], row["hash"], row["by"], row["rules"], row["exemplars"]) == (1, did, h, "ann", 1, 1)
    did2, h2 = mk(tmp_path, "second")
    assert approve(tmp_path, did2, h2, "ann", lambda t: [], "Acme").name == "2"
    assert len((tmp_path / "exports.jsonl").read_text().splitlines()) == 2
    assert len(listing(tmp_path)) == 4


def test_review_html_escaped_no_scripts(tmp_path):
    did, h = mk(tmp_path, "<script>alert(1)</script>\n")
    out = review_html(tmp_path / "drafts" / did, None)
    assert "&lt;script&gt;" in out and "<script" not in out and "http" not in out
    assert did in out and h in out and f"--hash {h}" in out


def test_instructions_cap():
    std = "1. " + "a" * 50 + "\n" + "2. " + "b" * 50 + "\n\n## Exemplars\n" + "x" * 500
    assert instructions_md(std, cap=300) == std.split("## Exemplars")[0]
    cut = instructions_md(std, cap=70)
    assert cut == "1. " + "a" * 50 + "\n"
    assert len(cut) <= 70


def test_approve_leak_checks_every_exported_file(tmp_path):
    did, h = write_draft(tmp_path, {"standard.md": STD, "exemplars.jsonl": '{"before":"LEAKY"}\n'},
                         {"rules": 1, "exemplars": 1, "firm": "Acme"})
    with pytest.raises(ValueError, match="leak check failed: client"):
        approve(tmp_path, did, h, "me", lambda t: ["client"] if "LEAKY" in t else [], "Acme")
    assert not (tmp_path / "exports").exists() or not list((tmp_path / "exports").iterdir())


def mk_full(tmp_path):
    did, h = write_draft(tmp_path, {"standard.md": STD, "exemplars.jsonl": '{"pattern":"p"}\n',
                                    "redactions.jsonl": "", "uncertain.jsonl": ""}, {"firm": "Acme"})
    d = tmp_path / "drafts" / did
    (d / "review.html").write_text("<p>review</p>")
    return did, h, d


def ok(t):
    return []


def test_export_holds_only_the_listed_files(tmp_path):
    did, h, d = mk_full(tmp_path)
    (d / "draft.json").write_text('{"secret": "Titan $1.2bn"}')
    (d / "review.html").write_text("Titan $1.2bn")
    out = approve(tmp_path, did, h, "me", ok, "Acme")
    assert sorted(p.name for p in out.iterdir()) == ["SKILL.md", "exemplars.jsonl", "instructions.md", "standard.md"]
    assert "Titan" not in "".join(p.read_text() for p in out.iterdir())


@pytest.mark.parametrize("plant", ["extra", "sub", "symlink"])
def test_approve_refuses_unexpected_draft_entries(tmp_path, plant):
    did, h, d = mk_full(tmp_path)
    if plant == "extra":
        (d / "notes.txt").write_text("Titan")
    elif plant == "sub":
        (d / "sub").mkdir()
        (d / "sub" / "draft.json").write_text("Titan")
    else:
        sec = tmp_path / "secret"
        sec.mkdir()
        (sec / "client.txt").write_text("Titan")
        (d / "link").symlink_to(sec)
    with pytest.raises(ValueError, match="unexpected"):
        approve(tmp_path, did, h, "me", ok, "Acme")
    assert last_export(tmp_path) is None


@pytest.mark.parametrize("bad", ["/abs/x", "../x", "2026", "20261219120000/.."])
def test_approve_refuses_bad_draft_id(tmp_path, bad):
    with pytest.raises(ValueError, match="draft id"):
        approve(tmp_path, bad, "0" * 64, "me", ok, "Acme")


def test_approve_refuses_when_another_is_running(tmp_path):
    did, h, d = mk_full(tmp_path)
    (tmp_path / ".approve.lock").write_text("")
    with pytest.raises(ValueError, match="another approval is running"):
        approve(tmp_path, did, h, "me", ok, "Acme")
    assert last_export(tmp_path) is None
    (tmp_path / ".approve.lock").unlink()
    approve(tmp_path, did, h, "me", ok, "Acme")
    assert not (tmp_path / ".approve.lock").exists()


def test_truncation_note_says_what_chat_tools_will_miss(tmp_path):
    from firm_memory.export import truncation_note
    (tmp_path / "standard.md").write_text("# Rules\n" + "- rule\n" * 3000)
    (tmp_path / "instructions.md").write_text("# Rules\n" + "- rule\n" * 1000)
    note = truncation_note(tmp_path)
    assert "instructions.md" in note and "standard.md" in note and "knowledge" in note
    (tmp_path / "instructions.md").write_text((tmp_path / "standard.md").read_text())
    assert truncation_note(tmp_path) is None


@pytest.mark.skipif(os.name != "posix", reason="POSIX file modes")
def test_approval_creates_private_drafts_exports_and_ledger(tmp_path):
    store = tmp_path / "store"
    did, h = mk(store)
    out = approve(store, did, h, "me", ok, "Acme & Co")
    for directory in (store, store / "drafts", store / "drafts" / did, store / "exports", out):
        assert directory.stat().st_mode & 0o777 == 0o700
    for file in [store / "exports.jsonl", *out.iterdir(), *(store / "drafts" / did).iterdir()]:
        assert file.stat().st_mode & 0o777 == 0o600


def test_approval_records_firm_from_reviewed_heading(tmp_path):
    did, h = mk(tmp_path, "# House standard: Acme & Co\n\nText")
    approve(tmp_path, did, h, "me", ok, "Acme & Co")
    assert json.loads((tmp_path / "exports.jsonl").read_text())["firm"] == "Acme & Co"


@pytest.mark.parametrize("heading,firm", [("Acme & Co", "Different"), ("Different", "Different")])
def test_approval_rejects_conflicting_firm_before_export(tmp_path, heading, firm):
    did, h = mk(tmp_path, f"# House standard: {heading}\n")
    with pytest.raises(ValueError, match="firm"):
        approve(tmp_path, did, h, "me", ok, firm)
    assert not (tmp_path / "exports.jsonl").exists()
    assert last_export(tmp_path) is None
