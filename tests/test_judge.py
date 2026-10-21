import json
import os
import subprocess

from firm_memory import judge

TASK = {"id": "t1", "slide": "edgar/a/x/img1.jpg", "rubric": ["r one", "r two"], "approved": True}


def make_root(tmp_path, task=TASK):
    run = tmp_path / "bench" / "runs" / "r1"
    run.mkdir(parents=True)
    (run / "run.json").write_text(json.dumps({"run": "r1", "tasks": [task["id"]]}))
    (run / f"{task['id']}.jpg").write_bytes(b"cand")
    real = tmp_path / task["slide"]
    real.parent.mkdir(parents=True)
    real.write_bytes(b"real")
    return run


def lines(run):
    return [json.loads(l) for l in (run / "judgements.jsonl").read_text().splitlines()]


def fake(prompt, cwd, model, timeout=300):
    if "verdict" in prompt:
        return 'ok {"verdict": "A"}'
    if "p_ai" in prompt:
        return '{"p_ai": 0.4, "tells": ["x"]}'
    if '"met"' in prompt:
        return '{"met": [true, false]}'
    return '{"flaws": []}'


def test_map_pair_both_orders():
    assert judge.map_pair("A", "CR") == "better" and judge.map_pair("B", "CR") == "worse"
    assert judge.map_pair("A", "RC") == "worse" and judge.map_pair("B", "RC") == "better"
    assert judge.map_pair("same", "CR") == judge.map_pair("same", "RC") == "same"


def test_jobs_skip_content_when_unapproved(tmp_path):
    run = make_root(tmp_path)
    kinds = [j["kind"] for j in judge.jobs(TASK, run)]
    assert sorted(kinds) == ["ai", "ai", "content", "flaws", "flaws", "pair", "pair"]
    assert "content" not in [j["kind"] for j in judge.jobs({**TASK, "approved": False}, run)]


def test_judge_run_resumes(tmp_path):
    run = make_root(tmp_path)
    assert judge.judge_run(tmp_path, "r1", ask=fake, tasks=[TASK]) == 7
    assert judge.judge_run(tmp_path, "r1", ask=fake, tasks=[TASK]) == 0
    got = lines(run)
    assert len(got) == 7
    pairs = {l["order"]: l["result"]["verdict"] for l in got if l["kind"] == "pair"}
    assert pairs == {"CR": "better", "RC": "worse"}


def test_judge_run_hides_filenames(tmp_path):
    make_root(tmp_path)
    seen = []

    def spy(prompt, cwd, model, timeout=300):
        seen.append((prompt, sorted(os.listdir(cwd))))
        return fake(prompt, cwd, model)

    judge.judge_run(tmp_path, "r1", ask=spy, tasks=[TASK])
    assert seen
    for prompt, names in seen:
        assert names in (["A.jpg", "B.jpg"], ["S.jpg"])
        assert "img1" not in prompt and "t1.jpg" not in prompt


def test_content_length_mismatch_is_failure(tmp_path):
    run = make_root(tmp_path)

    def bad(prompt, cwd, model, timeout=300):
        return '{"met": [true]}' if '"met"' in prompt else fake(prompt, cwd, model)

    assert judge.judge_run(tmp_path, "r1", ask=bad, tasks=[TASK]) == 6
    assert "content" not in {l["kind"] for l in lines(run)}
    assert (run / "judge_failures.jsonl").read_text().count("\n") == 1


def test_rerun_with_other_judge_is_not_skipped(tmp_path):
    make_root(tmp_path)
    assert judge.judge_run(tmp_path, "r1", judge="sonnet", ask=fake, tasks=[TASK]) == 7
    assert judge.judge_run(tmp_path, "r1", judge="opus", ask=fake, tasks=[TASK]) == 7
    assert judge.judge_run(tmp_path, "r1", judge="opus", ask=fake, tasks=[TASK]) == 0


def test_pair_image_order(tmp_path):
    make_root(tmp_path)
    seen = {}

    def spy(prompt, cwd, model, timeout=300):
        if "verdict" in prompt:
            seen[(cwd / "A.jpg").read_bytes()] = (cwd / "B.jpg").read_bytes()
        return fake(prompt, cwd, model)

    judge.judge_run(tmp_path, "r1", ask=spy, tasks=[TASK])
    # CR: A=candidate, B=real; RC: reversed
    assert seen == {b"cand": b"real", b"real": b"cand"}


def test_truncated_line_and_malformed_task(tmp_path):
    run = make_root(tmp_path)
    (run / "judgements.jsonl").write_text('{"run": "r1", "task": "t1", "ki\n')
    bad = {"id": "t1", "slide": TASK["slide"], "approved": True}  # no rubric
    assert judge.judge_run(tmp_path, "r1", ask=fake, tasks=[bad]) == 0
    assert "jobs" in (run / "judge_failures.jsonl").read_text()
    assert judge.judge_run(tmp_path, "r1", ask=fake, tasks=[TASK]) == 7


def test_ask_errors_do_not_sink_batch(tmp_path):
    run = make_root(tmp_path)
    for exc in (ValueError("boom"), subprocess.TimeoutExpired("claude", 1)):
        (run / "judgements.jsonl").unlink(missing_ok=True)
        (run / "judge_failures.jsonl").unlink(missing_ok=True)

        def flaky(prompt, cwd, model, timeout=300, exc=exc):
            if "p_ai" in prompt:
                raise exc
            return fake(prompt, cwd, model)

        assert judge.judge_run(tmp_path, "r1", ask=flaky, tasks=[TASK]) == 5
        assert "ai" not in {l["kind"] for l in lines(run)}
        assert (run / "judge_failures.jsonl").read_text().count("\n") == 2


def test_unknown_flaw_categories_dropped(tmp_path):
    run = make_root(tmp_path)
    reply = '{"flaws": [{"category": "Cluttered Layout", "note": "a"}, {"category": "Ugly", "note": "b"}]}'
    ask = lambda prompt, cwd, model, timeout=300: reply if "design flaws" in prompt else fake(prompt, cwd, model)
    judge.judge_run(tmp_path, "r1", "sonnet", ask=ask, tasks=[TASK])
    fl = [l for l in lines(run) if l["kind"] == "flaws"]
    assert fl and all([f["category"] for f in l["result"]["flaws"]] == ["Cluttered Layout"] for l in fl)


def test_missing_candidate_gets_no_jobs(tmp_path):
    run = make_root(tmp_path)
    (run / "t1.jpg").unlink()
    assert judge.jobs(TASK, run) == []
