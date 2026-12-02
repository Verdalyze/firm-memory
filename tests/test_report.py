import json
import math
from pathlib import Path

from firm_memory import report


def _jl(path: Path, lines: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(x) + "\n" for x in lines))


def _pair(run, task, judge, order, verdict):
    return {"run": run, "task": task, "kind": "pair", "judge": judge, "order": order,
            "subject": None, "result": {"verdict": verdict}}


def _mk_run(root: Path, run="m1-nopack-1", model="m1", pack=None, tasks=("t1", "t2", "t3"), approved=("t1", "t2")):
    d = root / "bench" / "runs" / run
    d.mkdir(parents=True)
    (d / "run.json").write_text(json.dumps({"run": run, "model": model, "pack": pack, "date": "d", "tasks": list(tasks)}))
    (root / "bench" / "tasks").mkdir(parents=True, exist_ok=True)
    for t in tasks:
        (root / "bench" / "tasks" / f"{t}.json").write_text(json.dumps({"id": t, "rubric": ["a", "b"], "approved": t in approved}))
    return run, d


def test_pair_outcome_disagree_is_tie():
    assert report.pair_outcome([_pair("r", "t", "j", "CR", "better"), _pair("r", "t", "j", "RC", "better")]) == "better"
    assert report.pair_outcome([_pair("r", "t", "j", "CR", "better"), _pair("r", "t", "j", "RC", "worse")]) == "same"
    assert report.pair_outcome([_pair("r", "t", "j", "CR", "worse")]) == "same"


def test_bootstrap_ci_brackets_mean():
    vals = [0.0, 1.0, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0]
    lo, hi = report.bootstrap_ci(vals)
    assert lo <= sum(vals) / len(vals) <= hi
    assert all(math.isnan(x) for x in report.bootstrap_ci([]))


def test_summarise_counts_and_pending(tmp_path):
    run, d = _mk_run(tmp_path)
    lines = []
    for t, v in [("t1", "better"), ("t2", "worse"), ("t3", "same")]:
        lines += [_pair(run, t, "j", "CR", v), _pair(run, t, "j", "RC", v)]
        lines.append({"run": run, "task": t, "kind": "content", "judge": "j", "order": None, "subject": None, "result": {"met": [True, False]}})
    lines.append({"run": run, "task": "t1", "kind": "ai", "judge": "j", "order": None, "subject": "candidate", "result": {"p_ai": 0.8, "tells": []}})
    lines.append({"run": run, "task": "t1", "kind": "ai", "judge": "j", "order": None, "subject": "real", "result": {"p_ai": 0.2, "tells": []}})
    lines.append({"run": run, "task": "t1", "kind": "flaws", "judge": "j", "order": None, "subject": "candidate", "result": {"flaws": [{"category": "c", "note": "n"}] * 2}})
    _jl(d / "judgements.jsonl", lines)
    (row,) = report.summarise(tmp_path)
    assert (row["model"], row["pack"]) == ("m1", None)
    assert (row["tasks"], row["wins"], row["ties"], row["losses"]) == (3, 1, 1, 1)
    assert row["win_rate"] == 1 / 3 and row["win_or_tie"] == 2 / 3
    assert row["p_ai_candidate"] == 0.8 and row["p_ai_real"] == 0.2
    assert row["content"] == 0.5  # unapproved t3 excluded
    assert row["pending_rubric"] == 1
    assert row["flaws_candidate"] == 2
    assert "win_rate_ci" in row and len(row["content_ci"]) == 2
    assert "m1" in report.format_table([row])


def test_self_preference_flag(tmp_path):
    run, d = _mk_run(tmp_path)
    _jl(d / "judgements.jsonl", [_pair(run, "t1", "m1", "CR", "better"), _pair(run, "t1", "m1", "RC", "better")])
    assert report.summarise(tmp_path)[0]["self_preference"] is True
    _jl(d / "judgements.jsonl", [_pair(run, "t1", "other", "CR", "better")])
    assert report.summarise(tmp_path)[0]["self_preference"] is False


def test_agreement_codes(tmp_path):
    run, d = _mk_run(tmp_path)
    _jl(d / "judgements.jsonl", [_pair(run, "t1", "j", "CR", "better"), _pair(run, "t1", "j", "RC", "better"),
                                 _pair(run, "t2", "j", "CR", "worse"), _pair(run, "t2", "j", "RC", "worse")])
    h = lambda rater, t, o, v: {"rater": rater, "run": run, "task": t, "kind": "pair", "order": o, "result": {"verdict": v}, "at": "x"}
    _jl(tmp_path / "bench" / "human.jsonl", [
        h("a", "t1", "CR", "better"), h("a", "t1", "RC", "better"),  # agrees: 1
        h("a", "t2", "CR", "better"), h("a", "t2", "RC", "better"),  # worse vs better: 0
        h("b", "t1", "CR", "worse"), h("b", "t1", "RC", "worse"),    # vs a on t1: 0
    ])
    out = report.agreement(tmp_path)
    assert out["judge_vs_human"]["j|a"] == {"agreement": 0.5, "n": 2}
    assert out["judge_vs_human"]["j|b"] == {"agreement": 0.0, "n": 1}
    assert out["human_vs_human"]["a|b"] == {"agreement": 0.0, "n": 1}


def test_agreement_single_order_human(tmp_path):
    run, d = _mk_run(tmp_path)
    _jl(d / "judgements.jsonl", [_pair(run, "t1", "j", "CR", "better"), _pair(run, "t1", "j", "RC", "better"),
                                 _pair(run, "t2", "j", "CR", "better")])  # t2 incomplete: skipped
    h = lambda rater, t, o, v: {"rater": rater, "run": run, "task": t, "kind": "pair", "order": o, "result": {"verdict": v}, "at": "x"}
    _jl(tmp_path / "bench" / "human.jsonl", [h("a", "t1", "CR", "better"), h("b", "t1", "RC", "worse"), h("a", "t2", "CR", "better")])
    out = report.agreement(tmp_path)
    assert out["judge_vs_human"]["j|a"] == {"agreement": 1.0, "n": 1}
    assert out["judge_vs_human"]["j|b"] == {"agreement": 0.0, "n": 1}
    assert out["human_vs_human"]["a|b"] == {"agreement": 0.0, "n": 1}


def test_two_judges_not_pooled_and_truncated_line(tmp_path):
    run, d = _mk_run(tmp_path)
    lines = []
    for judge, v in [("m1", "better"), ("x", "worse")]:
        lines += [_pair(run, "t1", judge, "CR", v), _pair(run, "t1", judge, "RC", v)]
    _jl(d / "judgements.jsonl", lines)
    with open(d / "judgements.jsonl", "a") as f:
        f.write('{"run": "tru')
    rows = report.summarise(tmp_path)
    assert [(r["judge"], r["tasks"], r["self_preference"]) for r in rows] == [("m1", 1, True), ("x", 1, False)]
    assert rows[0]["wins"] == 1 and rows[1]["losses"] == 1


def test_summarise_skips_single_order_pair(tmp_path):
    run, d = _mk_run(tmp_path)
    _jl(d / "judgements.jsonl", [_pair(run, "t1", "j", "CR", "better")])
    assert report.summarise(tmp_path)[0]["tasks"] == 0


def test_agreement_keeps_last_duplicate_human_line(tmp_path):
    run, d = _mk_run(tmp_path)
    _jl(d / "judgements.jsonl", [_pair(run, "t1", "j", "CR", "better"), _pair(run, "t1", "j", "RC", "better")])
    h = lambda v: {"rater": "a", "run": run, "task": "t1", "kind": "pair", "order": "CR", "result": {"verdict": v}, "at": "x"}
    _jl(tmp_path / "bench" / "human.jsonl", [h("worse"), h("better")])  # re-answered after a reload
    assert report.agreement(tmp_path)["judge_vs_human"]["j|a"] == {"agreement": 1.0, "n": 1}


def test_perturbed_runs_not_pooled_and_flaws_per_100_words(tmp_path):
    run, d = _mk_run(tmp_path, tasks=("t1",), approved=("t1",))
    (d / "t1.html").write_text("<style>p{x:1}</style><p>" + "word " * 50 + "</p>")
    fl = lambda r, n: {"run": r, "task": "t1", "kind": "flaws", "judge": "j", "order": None, "subject": "candidate",
                       "result": {"flaws": [{"category": "c", "note": "n"}] * n}}
    _jl(d / "judgements.jsonl", [fl(run, 2)])
    p = tmp_path / "bench/runs/m1-nopack-1-figures"
    p.mkdir()
    (p / "run.json").write_text(json.dumps({"run": p.name, "model": "m1", "pack": None, "date": "d", "tasks": ["t1"],
                                            "perturbation": "figures"}))
    (p / "t1.html").write_text("<p>" + "word " * 50 + "</p>")
    _jl(p / "judgements.jsonl", [fl(p.name, 6)])
    rows = {r["variant"]: r for r in report.summarise(tmp_path)}
    assert rows[None]["flaws_candidate"] == 2 and rows["figures"]["flaws_candidate"] == 6
    assert rows[None]["flaws_per100_candidate"] == 4.0  # 2 flaws / 50 words
    assert "figures" in report.format_table(list(rows.values()))
