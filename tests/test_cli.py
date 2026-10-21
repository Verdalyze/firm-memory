import os
import time
from pathlib import Path

from firm_memory import cli, generate, judge, page, proxy, report, tasks


def test_cli_parses_all_subcommands(monkeypatch, tmp_path, capsys):
    calls = []
    monkeypatch.setattr(proxy, "fetch_proxy", lambda root, deals, fetch: calls.append(("proxy", root, deals)) or 2)
    monkeypatch.setattr(tasks, "new_task", lambda root, slide, start, end: calls.append(("new", root, slide, start, end)) or {"id": "t1", "facts": "\nHEAD line\nmiddle\nTAIL line\n\n"})
    monkeypatch.setattr(tasks, "approve", lambda root, tid: calls.append(("approve", root, tid)))
    monkeypatch.setattr(generate, "run_bench", lambda root, model, pack, limit=None: calls.append(("run", root, model, pack, limit)) or "r9")
    monkeypatch.setattr(judge, "judge_run", lambda root, run, judge="sonnet": calls.append(("judge", root, run, judge)) or 4)
    monkeypatch.setattr(report, "summarise", lambda root: [])
    monkeypatch.setattr(report, "format_table", lambda rows: "TABLE")
    monkeypatch.setattr(report, "agreement", lambda root: {"n": 3})

    class Srv:
        server_address = ("127.0.0.1", 9999)
        def serve_forever(self): raise KeyboardInterrupt
        def server_close(self): calls.append(("closed",))
    monkeypatch.setattr(page, "make_server", lambda root, run, port=8765: calls.append(("page", root, run, port)) or Srv())

    r = ["--root", str(tmp_path)]
    cli.main(["proxy", "--deals", "2", *r])
    cli.main(["task", "new", "--slide", "s.json", "--start", "A", "--end", "B", *r])
    cli.main(["task", "approve", "t1", *r])
    cli.main(["bench", "run", "--model", "opus", "--pack", "p.md", "--limit", "5", *r])
    cli.main(["bench", "run", "--model", "opus", *r])
    cli.main(["bench", "judge", "r9", "--judge", "haiku", *r])
    cli.main(["report", *r])
    (tmp_path / "bench/runs/old").mkdir(parents=True)
    (tmp_path / "bench/runs/new").mkdir()
    os.utime(tmp_path / "bench/runs/old", (time.time() + 99,) * 2)  # newest by mtime, not name
    cli.main(["judge", "--port", "1234", *r])
    cli.main(["judge", "--run", "x", *r])

    assert calls == [
        ("proxy", tmp_path, 2),
        ("new", tmp_path, Path("s.json"), "A", "B"),
        ("approve", tmp_path, "t1"),
        ("run", tmp_path, "opus", Path("p.md"), 5),
        ("run", tmp_path, "opus", None, None),
        ("judge", tmp_path, "r9", "haiku"),
        ("page", tmp_path, "old", 1234), ("closed",),
        ("page", tmp_path, "x", 8765), ("closed",),
    ]
    out = capsys.readouterr().out
    assert "TABLE" in out and "4 judgements written" in out and "HEAD line" in out and "TAIL line" in out and "middle" not in out and "29 chars" in out and "n: 3" in out and "http://127.0.0.1:9999" in out


def test_judge_without_runs_exits_1(tmp_path, capsys):
    import pytest
    with pytest.raises(SystemExit) as e:
        cli.main(["judge", "--root", str(tmp_path)])
    assert e.value.code == 1
    assert "no runs yet" in capsys.readouterr().out
