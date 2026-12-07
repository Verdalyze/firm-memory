import json

from firm_memory.analysis import auc, judge_checks, paired, per_task, sign_test


def _write(root, run, lines):
    d = root / "bench/runs" / run
    d.mkdir(parents=True)
    (d / "judgements.jsonl").write_text("".join(json.dumps(l) + "\n" for l in lines))


def _j(task, kind, result, order=None, subject=None):
    return {"run": "r", "task": task, "kind": kind, "judge": "opus", "order": order, "subject": subject, "result": result}


def test_per_task_pair_consistency_and_scores(tmp_path):
    _write(tmp_path, "r", [
        _j("t1", "pair", {"verdict": "better"}, "CR"), _j("t1", "pair", {"verdict": "better"}, "RC"),
        _j("t2", "pair", {"verdict": "better"}, "CR"), _j("t2", "pair", {"verdict": "worse"}, "RC"),
        _j("t1", "ai", {"p_ai": 0.7, "tells": []}, subject="candidate"),
        _j("t1", "ai", {"p_ai": 0.1, "tells": []}, subject="real"),
        _j("t1", "flaws", {"flaws": [{}, {}]}, subject="candidate"),
        _j("t1", "content", {"met": [True, False, True, True]})])
    rows = per_task(tmp_path, "r")
    assert rows["t1"]["pair"] == 1 and rows["t1"]["consistent"]
    assert rows["t2"]["pair"] == 0 and not rows["t2"]["consistent"]
    assert rows["t1"]["ai_candidate"] == 0.7 and rows["t1"]["flaws_candidate"] == 2 and rows["t1"]["content"] == 0.75
    assert judge_checks(rows)["position_consistency"] == 0.5


def test_sign_test_exact():
    assert sign_test([1] * 10) == 2 / 1024
    assert sign_test([1, -1]) == 1.0
    assert sign_test([0, 0]) == 1.0


def test_paired_difference():
    a = {"t1": {"m": 0.5}, "t2": {"m": 0.5}, "t3": {"m": 0.5}}
    b = {"t1": {"m": 0.4}, "t2": {"m": 0.3}, "t3": {"m": 0.5}, "t4": {"m": 0.0}}
    r = paired(a, b, "m")
    assert r["n"] == 3 and abs(r["mean_diff"] + 0.1) < 1e-9 and r["down"] == 2 and r["up"] == 0


def test_auc():
    assert auc([0.9, 0.8], [0.1, 0.2]) == 1.0
    assert auc([0.5], [0.5]) == 0.5


def test_spearman_and_power():
    from firm_memory.analysis import power, spearman
    assert abs(spearman([1, 2, 3, 4], [10, 20, 30, 40]) - 1) < 1e-9
    assert abs(spearman([1, 2, 3, 4], [4, 3, 2, 1]) + 1) < 1e-9
    assert abs(spearman([1, 2, 2, 3], [1, 2, 3, 4]) - 0.9487) < 1e-3  # ties use average ranks
    assert power([-0.2] * 20, 10) == 1.0  # every resample is 10/10 down → p = 0.002
    assert power([0.1, -0.1], 10) < 0.2


def test_hier_paired_widens_with_run_noise():
    from firm_memory.analysis import hier_paired
    t = [f"t{i}" for i in range(20)]
    a = [{k: {"m": 0.5} for k in t}, {k: {"m": 0.5} for k in t}]
    b_quiet = [{k: {"m": 0.4} for k in t}, {k: {"m": 0.4} for k in t}]
    b_noisy = [{k: {"m": 0.1} for k in t}, {k: {"m": 0.7} for k in t}]  # same mean, runs disagree
    q, n = hier_paired(a, b_quiet, "m"), hier_paired(a, b_noisy, "m")
    assert q["n"] == 20 and abs(q["mean_diff"] + 0.1) < 1e-9 and q["ci"][1] < 0
    assert abs(n["mean_diff"] + 0.1) < 1e-9 and n["ci"][0] < -0.2 and n["ci"][1] > 0  # run noise is not hidden


def test_per_task_flaws_per_100_words(tmp_path):
    _write(tmp_path, "r", [_j("t1", "flaws", {"flaws": [{}, {}, {}]}, subject="candidate")])
    (tmp_path / "bench/runs/r/t1.html").write_text("<style>a{b:1}</style><p>" + "w " * 60 + "</p>")
    assert per_task(tmp_path, "r")["t1"]["flaws_per100"] == 5.0


def test_calibrated_content_scores_only_items_the_real_slide_meets(tmp_path):
    from firm_memory.analysis import calibrated
    _write(tmp_path, "r", [_j("t1", "content", {"met": [True, True, False, True]}),
                           _j("t2", "content", {"met": [True, False]})])
    real = {"t1": [True, False, False, True], "t2": [False, False]}
    rows = calibrated(per_task(tmp_path, "r"), tmp_path, "r", real)
    assert rows["t1"]["content_cal"] == 1.0  # meets both items the real slide meets (1 and 4)
    assert "content_cal" not in rows["t2"]  # real slide meets nothing: undefined, not 0


def test_mean_rows_averages_judge_passes_per_task_and_metric():
    from firm_memory.analysis import mean_rows
    a = {"t1": {"m": 0.2, "k": 1}, "t2": {"m": 0.4}}
    b = {"t1": {"m": 0.6}, "t3": {"m": 1.0}}
    out = mean_rows(a, b)
    assert abs(out["t1"]["m"] - 0.4) < 1e-9 and out["t1"]["k"] == 1  # a metric only one pass has keeps that value
    assert out["t2"]["m"] == 0.4 and out["t3"]["m"] == 1.0


def test_hier_paired_deal_clusters_widen_when_one_deal_dominates():
    from firm_memory.analysis import hier_paired
    # deal X: 10 tasks that all moved by -0.5; deals Y1..Y5: 1 task each, no effect
    tasks = {f"x{i}": "X" for i in range(10)} | {f"y{i}": f"Y{i}" for i in range(5)}
    a = [{t: {"m": 0.5} for t in tasks}]
    b = [{t: {"m": 0.0 if d == "X" else 0.5} for t, d in tasks.items()}]
    flat, clus = hier_paired(a, b, "m"), hier_paired(a, b, "m", clusters=tasks)
    assert flat["mean_diff"] == clus["mean_diff"]  # the point estimate is unchanged
    assert clus["ci"][1] - clus["ci"][0] > 1.5 * (flat["ci"][1] - flat["ci"][0])
    assert clus["deals"] == 6
