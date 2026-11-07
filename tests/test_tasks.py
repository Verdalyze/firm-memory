import json

import pytest

from firm_memory.tasks import approve, load_tasks, new_task

PROXY = "Contents\nSummary of Analyses ... 5\nSummary of Analyses\nEV/EBITDA 8x to 10x\nNEXTHEAD\nrest"


def _corpus(tmp_path):
    d = tmp_path / "edgar" / "0001-24-000001"
    (d / "ex99").mkdir(parents=True)
    (tmp_path / "edgar" / "manifest.jsonl").write_text(json.dumps(
        {"accession": "0001-24-000001", "company": "Acme Corp", "exhibit": "ex99.htm", "images": ["img001.jpg"]}) + "\n")
    (d / "proxy.txt").write_text(PROXY)
    (d / "proxy.json").write_text(json.dumps({"url": "http://sec/proxy", "form": "DEFM14A", "accession": "0001-24-000001"}))
    (d / "ex99" / "img001.jpg").write_bytes(b"x")
    slide = d / "ex99" / "img001.json"
    slide.write_text(json.dumps({"title": "SECRETTITLE", "slide_type": "football field", "bank": "Goldman", "text": "t"}))
    return slide


def _run(n):
    return lambda prompt, cwd: json.dumps({"rubric": [f"criterion {i}" for i in range(n)]})


def test_new_task_writes_unapproved(tmp_path):
    slide = _corpus(tmp_path)
    t = new_task(tmp_path, slide, "Summary of Analyses", "NEXTHEAD", run=_run(12))
    on_disk = json.loads((tmp_path / "bench" / "tasks" / "0001-24-000001-img001.json").read_text())
    assert on_disk == t and t["approved"] is False and len(t["rubric"]) == 12
    assert t["company"] == "Acme Corp" and t["bank"] == "Goldman" and t["facts_source"] == "http://sec/proxy"
    assert t["slide"] == "edgar/0001-24-000001/ex99/img001.jpg" and t["audience"] == "board"


def test_new_task_rejects_short_rubric(tmp_path):
    slide = _corpus(tmp_path)
    for n in (9, 16):
        with pytest.raises(ValueError):
            new_task(tmp_path, slide, "Summary of Analyses", "NEXTHEAD", run=_run(n))
    assert not (tmp_path / "bench" / "tasks").exists() or not list((tmp_path / "bench" / "tasks").iterdir())


def test_approve_sets_flag(tmp_path):
    slide = _corpus(tmp_path)
    new_task(tmp_path, slide, "Summary of Analyses", "NEXTHEAD", run=_run(10))
    approve(tmp_path, "0001-24-000001-img001")
    assert [t["approved"] for t in load_tasks(tmp_path)] == [True]


def test_task_has_no_answer_text(tmp_path):
    slide = _corpus(tmp_path)
    prompts = []
    t = new_task(tmp_path, slide, "Summary of Analyses", "NEXTHEAD", run=lambda p, cwd: prompts.append(p) or _run(10)(p, cwd))
    assert t["facts"] == "Summary of Analyses\nEV/EBITDA 8x to 10x\n" and t["slide_type"] == "football field"
    assert "SECRETTITLE" not in json.dumps({k: v for k, v in t.items() if k != "rubric"})
    assert "SECRETTITLE" not in prompts[0] and "img001.jpg" in prompts[0] and "EV/EBITDA 8x to 10x" in prompts[0]
