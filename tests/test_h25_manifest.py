import json

import pytest

from scripts.h25_manifest import build, copy_verified


def _run(root, name, route, files, failures=()):
    d = root / name
    d.mkdir(parents=True)
    (d / "run.json").write_text(json.dumps({"run": name, "model": "gen-1", "route": route, "tasks": ["a-1", "b-2"]}))
    for f, data in files.items():
        (d / f).write_bytes(data)
    if failures:
        (d / "failures.jsonl").write_text("".join(json.dumps(x) + "\n" for x in failures))
    (d / "judgements.jsonl").write_text('{"score": 0.9}\n')  # scores must never reach the manifest
    return d


def test_manifest_lists_every_attempt_with_hashes_and_missing_reasons_and_no_scores(tmp_path):
    _run(tmp_path, "r-native", "native", {"a-1.jpg": b"img", "a-1.html": b"<p>w</p>", "b-2.html": b"<p>orphan</p>"},
         [{"task": "b-2", "error": "ValueError: does not fit its panel"}])
    m = build(tmp_path, ["r-native"], {"a-1": {"accession": "A"}, "b-2": {"accession": "B"}})
    a, b = m
    assert (a["task"], a["route"], a["model"], a["accession"], a["missing"]) == ("a-1", "native", "gen-1", "A", None)
    assert len(a["image_sha256"]) == 64 and a["html_sha256"]
    assert b["image_sha256"] is None and b["missing"] == "ValueError: does not fit its panel"
    assert "score" not in json.dumps(m)


def test_copy_verifies_bytes_and_never_writes_into_the_source(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    _run(src, "r", "html", {"a-1.jpg": b"img", "a-1.html": b"h"})
    m = build(src, ["r"], {"a-1": {"accession": "A"}, "b-2": {"accession": "B"}})
    copy_verified(m, src, dst)
    assert (dst / "r" / "a-1.jpg").read_bytes() == b"img" and not (dst / "r" / "judgements.jsonl").exists()
    assert json.loads((dst / "r" / "run.json").read_text())["tasks"] == ["a-1", "b-2"]
    (src / "r" / "a-1.jpg").write_bytes(b"changed")
    with pytest.raises(ValueError, match="hash"):
        copy_verified(m, src, tmp_path / "dst2")


def test_copy_refuses_an_existing_destination_so_no_stale_image_can_be_judged(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    _run(src, "r", "html", {"a-1.jpg": b"img", "a-1.html": b"h"})
    m = build(src, ["r"], {})
    (dst / "r").mkdir(parents=True)
    (dst / "r" / "b-2.jpg").write_bytes(b"stale")  # b-2 has no image in the manifest
    with pytest.raises(ValueError, match="exists"):
        copy_verified(m, src, dst)
