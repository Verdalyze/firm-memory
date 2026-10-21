import json

from firm_memory.generate import build_prompt, run_bench

TASK = {
    "id": "a-1", "accession": "a", "company": "Acme Corp", "bank": "Goldman", "slide": "edgar/a/x/1.jpg",
    "slide_type": "football field", "audience": "board", "facts": "Revenue 100; EBITDA 20",
    "facts_source": "http://x", "start": 1, "end": 2,
    "rubric": ["Shows SECRETTITLE range"], "title": "SECRETTITLE", "text": "SECRETBODY",
}
HTML = "<!DOCTYPE html><html><body>hi</body></html>"


def test_prompt_has_no_answer_text():
    p = build_prompt(TASK, None)
    assert "SECRETTITLE" not in p and "SECRETBODY" not in p and "Goldman" not in p
    assert "Revenue 100; EBITDA 20" in p and "football field" in p and "Acme Corp" in p


def test_prompt_includes_pack():
    assert "PACKTEXT" in build_prompt(TASK, "PACKTEXT")


def _bench(tmp_path, gen, tasks):
    (tmp_path / "bench" / "tasks").mkdir(parents=True)
    w = lambda *a: a[1].write_bytes(b"x")
    return run_bench(tmp_path, "m", None, gen=gen, render_fn=w, match_fn=lambda p, r, o: o.write_bytes(b"j"),
                     load=lambda root: tasks)


def test_run_bench_writes_run_json_and_outputs(tmp_path):
    tasks = [TASK, {**TASK, "id": "a-2"}]
    run = _bench(tmp_path, lambda prompt, cwd: f"Sure!\n```html\n{HTML}\n```", tasks)
    d = tmp_path / "bench" / "runs" / run
    meta = json.loads((d / "run.json").read_text())
    assert meta["run"] == run and meta["model"] == "m" and meta["pack"] is None
    assert meta["tasks"] == ["a-1", "a-2"]
    for t in ("a-1", "a-2"):
        assert (d / f"{t}.html").read_text() == HTML
        assert (d / f"{t}.png").exists() and (d / f"{t}.jpg").exists()


def test_run_bench_logs_failure(tmp_path):
    def gen(prompt, cwd):
        return "no html here" if "BADCO" in prompt else HTML

    run = _bench(tmp_path, gen, [TASK, {**TASK, "id": "a-2", "company": "BADCO"}])
    d = tmp_path / "bench" / "runs" / run
    lines = (d / "failures.jsonl").read_text().splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["task"] == "a-2"
    assert (d / "a-1.jpg").exists() and not (d / "a-2.jpg").exists()


def test_parse_sips_size():
    from firm_memory.generate import parse_sips_size
    out = "/x/1.jpg\n  pixelWidth: 1280\n  pixelHeight: 720\n"
    assert parse_sips_size(out) == (1280, 720)
