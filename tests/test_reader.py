import json

import pytest
from firm_memory.reader import parse_slide_json, read_slides

GOOD = ('{"title":"Agenda","title_is_action_title":false,"slide_type":"agenda","chart_types":[],'
        '"text":"x","layout":"y","footnotes":false,"bank":"Citi"}')


class Runner:
    def __init__(self, reply):
        self.reply, self.count = reply, 0

    def __call__(self, image):
        self.count += 1
        return self.reply


def corpus(tmp_path, images):
    d = tmp_path / "edgar/ACC/ex1"
    d.mkdir(parents=True)
    for i in images:
        (d / i).write_bytes(b"jpg")
    row = {"accession": "ACC", "exhibit": "ex1.htm", "images": images, "date": "2025-01-01"}
    (tmp_path / "edgar/manifest.jsonl").write_text(json.dumps(row) + "\n")
    return d


def test_parse_plain_and_fenced():
    assert parse_slide_json(GOOD)["bank"] == "Citi"
    assert parse_slide_json("Here you go:\n```json\n" + GOOD + "\n```")["title"] == "Agenda"


def test_parse_accepts_null_bank():
    assert parse_slide_json(GOOD.replace('"Citi"', "null"))["bank"] is None


def test_parse_rejects_missing_field():
    with pytest.raises(ValueError):
        parse_slide_json('{"title":"x"}')


def test_parse_rejects_wrong_type():
    with pytest.raises(ValueError):
        parse_slide_json(GOOD.replace('"footnotes":false', '"footnotes":"no"'))


def test_parse_rejects_no_json():
    with pytest.raises(ValueError):
        parse_slide_json("I cannot read this image.")


def test_read_writes_json_and_skips_done(tmp_path):
    d = corpus(tmp_path, ["img001.jpg", "img002.jpg"])
    assert read_slides(tmp_path, None, run=Runner(GOOD)) == (2, 0)
    assert json.loads((d / "img001.json").read_text())["title"] == "Agenda"
    assert read_slides(tmp_path, None, run=Runner(GOOD)) == (0, 0)


def test_read_retries_once_then_logs_failure(tmp_path):
    corpus(tmp_path, ["img001.jpg", "img002.jpg"])
    bad = Runner("garbage")
    assert read_slides(tmp_path, None, run=bad) == (0, 2)
    assert bad.count == 4
    assert len((tmp_path / "edgar/failures.jsonl").read_text().splitlines()) == 2


def test_read_skips_exhibits_without_images(tmp_path):
    corpus(tmp_path, [])
    run = Runner(GOOD)
    assert read_slides(tmp_path, None, run=run) == (0, 0) and run.count == 0


def test_claude_runner_locks_down_tools_and_settings(monkeypatch, tmp_path):
    import subprocess
    from firm_memory import reader
    seen = {}

    def fake_run(cmd, **kw):
        seen["cmd"] = cmd
        return subprocess.CompletedProcess(cmd, 0, '{"result": "ok"}', "")

    monkeypatch.setattr(reader.subprocess, "run", fake_run)
    assert reader.claude_runner(tmp_path / "img001.jpg") == "ok"
    cmd = seen["cmd"]
    assert cmd[cmd.index("--tools") + 1] == "Read"
    assert "--strict-mcp-config" in cmd
    assert cmd[cmd.index("--setting-sources") + 1] == ""
