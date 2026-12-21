import subprocess
import json
import pytest
from scripts import h25_chatgpt as h
from firm_memory.llm import ModelCallError


def test_blind_image_order_and_final_only(monkeypatch, tmp_path):
    for name in ("B.jpg", "A.jpg"):
        (tmp_path / name).write_bytes(b"example")

    def run(cmd, **kw):
        assert cmd[:2] == ["codex", "exec"]
        assert [cmd[i+1] for i, arg in enumerate(cmd) if arg == "-i"] == ["A.jpg", "B.jpg"]
        assert "A.jpg" in kw["input"]
        events = [{"type": "item.completed", "item": {"type": "agent_message", "phase": phase, "text": phase}}
                  for phase in ("commentary", "final_answer")]
        return subprocess.CompletedProcess(cmd, 0, "\n".join(map(json.dumps, events + [{"type": "turn.completed"}])))

    monkeypatch.setattr(subprocess, "run", run)
    assert h.ask("judge", tmp_path, h.MODEL) == "final_answer"


def test_no_fallback_on_limit(monkeypatch, tmp_path):
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 1, "limit"))
    with pytest.raises(ModelCallError):
        h.ask("judge", tmp_path, h.MODEL)


def test_two_independent_passes_resume_without_calls(tmp_path, monkeypatch):
    root = tmp_path / "experiment"
    root.mkdir()
    monkeypatch.setattr(h, "ROOT", root)
    monkeypatch.setattr(h, "RUNS", root / "bench/runs")
    monkeypatch.setattr(h, "PACK", tmp_path / "pack.md")
    h.PACK.write_text("pack")
    (root / "real.jpg").write_bytes(b"real")
    task = dict(id="t", slide="real.jpg", audience="board", company="Example",
                slide_type="comps", facts="100", approved=True, rubric=["Sales"])
    calls = []

    def fake(prompt, cwd, model):
        calls.append(prompt)
        if not list(h.Path(cwd).glob("*.jpg")):
            return "<html>Sales 100</html>"
        return '{"verdict":"A","p_ai":0.3,"tells":[],"met":[true],"flaws":[]}'

    monkeypatch.setattr(h, "ask", fake)
    run = h.generate.run_bench
    monkeypatch.setattr(h.generate, "run_bench", lambda *a, **k: run(
        *a, **k, size_fn=lambda _: (100, 100), render_fn=lambda *args: None,
        match_fn=lambda png, real, jpg: jpg.write_bytes(b"candidate")))
    passes = h.condition(0, "html", [task])
    assert len(calls) == 15
    assert h.condition(0, "html", [task]) == passes
    assert len(calls) == 15
    for name in passes:
        assert h.analysis.per_task(root, name, h.MODEL)["t"]["ai_candidate"] == 0.3


def test_retry_connection_only(monkeypatch, tmp_path):
    events = [{"type": "item.completed", "item": {"type": "agent_message", "text": "ok"}},
              {"type": "turn.completed"}]
    replies = iter([subprocess.CompletedProcess([], 1, "", "connection lost"),
                    subprocess.CompletedProcess([], 0, "\n".join(map(json.dumps, events)))])
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: next(replies))
    monkeypatch.setattr("time.sleep", lambda delay: None)
    assert h.ask("judge", tmp_path, h.MODEL) == "ok"
