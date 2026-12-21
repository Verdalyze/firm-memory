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
                     load=lambda root: tasks, size_fn=lambda real: (1280, 960))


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


def test_candidate_rendered_at_real_aspect_ratio(tmp_path):
    prompts, sizes = [], []
    (tmp_path / "bench" / "tasks").mkdir(parents=True)

    def render_fn(html, png, size):
        sizes.append(size)
        png.write_bytes(b"x")

    run_bench(tmp_path, "m", None, gen=lambda prompt, cwd: prompts.append(prompt) or HTML, render_fn=render_fn,
              match_fn=lambda p, r, o: o.write_bytes(b"j"), load=lambda root: [TASK], size_fn=lambda real: (1280, 960))
    assert sizes == [(1600, 1200)]
    assert "1600x1200" in prompts[0] and "1600x900" not in prompts[0] and "16:9" not in prompts[0]


def test_build_prompt_size_param():
    assert "1600x900" in build_prompt(TASK, None)
    assert "1600x1200" in build_prompt(TASK, None, size=(1600, 1200))


def test_default_gen_runs_without_tools(tmp_path, monkeypatch):
    from firm_memory import llm
    seen = {}
    monkeypatch.setattr(llm, "ask", lambda prompt, cwd, model, **kw: seen.update(kw) or HTML)
    (tmp_path / "bench" / "tasks").mkdir(parents=True)
    run_bench(tmp_path, "m", None, render_fn=lambda h, p, s: p.write_bytes(b"x"),
              match_fn=lambda p, r, o: o.write_bytes(b"j"), load=lambda root: [TASK], size_fn=lambda real: (1600, 900))
    assert seen["tools"] == ""


def test_run_bench_missing_pack_leaves_no_empty_run(tmp_path):
    import pytest
    with pytest.raises(FileNotFoundError):
        run_bench(tmp_path, "m", __import__("pathlib").Path("no-such-pack"), load=lambda r: [])
    assert not (tmp_path / "bench" / "runs").exists() or not any((tmp_path / "bench" / "runs").iterdir())


def test_run_bench_only_runs_the_listed_task_set(tmp_path):
    import pytest
    (tmp_path / "bench" / "tasks").mkdir(parents=True)
    ids = tmp_path / "set.txt"
    ids.write_text("a-2\n\n")
    tasks = [TASK, {**TASK, "id": "a-2"}]
    w = lambda *a: a[1].write_bytes(b"x")
    kw = dict(gen=lambda prompt, cwd: f"```html\n{HTML}\n```", render_fn=w, match_fn=lambda p, r, o: o.write_bytes(b"j"),
              load=lambda root: tasks, size_fn=lambda real: (1280, 960))
    run = run_bench(tmp_path, "m", None, task_ids=ids, **kw)
    assert json.loads((tmp_path / "bench" / "runs" / run / "run.json").read_text())["tasks"] == ["a-2"]
    ids.write_text("a-2\nmissing\n")
    with pytest.raises(ValueError, match="missing"):  # a frozen set that no longer matches must not run silently
        run_bench(tmp_path, "m", None, task_ids=ids, **kw)


def test_native_route_writes_spec_pptx_text_and_image(tmp_path):
    (tmp_path / "bench" / "tasks").mkdir(parents=True)
    spec = {"spec": 1, "deck": {}, "slides": [{"layout": "tables", "title": "Revenue 100", "panels": [],
                                               "footnotes": ["EBITDA 20"], "source": "Proxy"}], "receipts": []}
    drawn = []
    run = run_bench(tmp_path, "m", None, route="native", gen=lambda p, cwd=None: json.dumps(spec),
                    load=lambda root: [TASK], size_fn=lambda real: (1280, 960),
                    native_fn=lambda s, pptx, size: drawn.append(size) or pptx.write_bytes(b"P"),
                    png_fn=lambda pptx, png: png.write_bytes(b"x"),
                    match_fn=lambda p, r, o: o.write_bytes(b"j"))
    d = tmp_path / "bench" / "runs" / run
    assert "native" in run and drawn == [(1600, 1200)]
    assert json.loads((d / "a-1.spec.json").read_text())["slides"][0]["title"] == "Revenue 100"
    assert (d / "a-1.pptx").exists() and (d / "a-1.jpg").exists()
    assert "Revenue 100" in (d / "a-1.html").read_text() and "EBITDA 20" in (d / "a-1.html").read_text()  # words for flaws/100


def test_native_route_logs_a_spec_that_fails_its_checks(tmp_path):
    (tmp_path / "bench" / "tasks").mkdir(parents=True)
    bad = {"spec": 1, "slides": [{"layout": "tables", "title": "Invented $77.77", "panels": []}], "receipts": []}
    run = run_bench(tmp_path, "m", None, route="native", gen=lambda p, cwd=None: json.dumps(bad),
                    load=lambda root: [TASK], size_fn=lambda real: (1280, 960),
                    native_fn=lambda *a: None, png_fn=lambda *a: None, match_fn=lambda *a: None)
    d = tmp_path / "bench" / "runs" / run
    fail = json.loads((d / "failures.jsonl").read_text())
    assert fail["task"] == "a-1" and "77.77" in fail["error"] and not (d / "a-1.jpg").exists()


def test_resume_attempts_only_tasks_without_an_image_or_a_recorded_failure(tmp_path):
    (tmp_path / "bench" / "tasks").mkdir(parents=True)
    tasks = [dict(TASK, id=i) for i in ("done", "failed", "todo")]
    run = "m-nopack-20260101000000"
    d = tmp_path / "bench" / "runs" / run
    d.mkdir(parents=True)
    (d / "run.json").write_text(json.dumps({"run": run, "model": "m", "pack": None, "route": "html",
                                            "tasks": ["done", "failed", "todo"]}))
    (d / "done.jpg").write_bytes(b"j")
    (d / "failures.jsonl").write_text(json.dumps({"task": "failed", "error": "ValueError: bad reply"}) + "\n")
    asked = []
    out = run_bench(tmp_path, "ignored", None, resume=run, gen=lambda p, cwd=None: asked.append(p) or HTML,
                    render_fn=lambda *a: a[1].write_bytes(b"x"), match_fn=lambda p, r, o: o.write_bytes(b"j"),
                    load=lambda root: tasks, size_fn=lambda real: (1280, 960))
    assert out == run and len(asked) == 1 and (d / "todo.jpg").exists()
    assert json.loads((d / "run.json").read_text())["tasks"] == ["done", "failed", "todo"]  # the block's task list is kept


def test_resume_refuses_a_run_that_does_not_exist(tmp_path):
    import pytest
    with pytest.raises(FileNotFoundError):
        run_bench(tmp_path, "m", None, resume="nope", load=lambda root: [TASK])
