import json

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
