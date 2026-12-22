import pytest

from firm_memory.llm import extract_html, extract_json, lockdown_cmd


def test_lockdown_cmd_has_flags():
    cmd = lockdown_cmd("hi", "haiku")
    assert cmd[:3] == ["claude", "-p", "hi"]
    assert cmd[cmd.index("--model") + 1] == "haiku"
    assert cmd[cmd.index("--tools") + 1] == "Read"
    assert cmd[cmd.index("--allowedTools") + 1] == "Read"
    assert "--strict-mcp-config" in cmd
    assert cmd[cmd.index("--setting-sources") + 1] == ""
    assert cmd[cmd.index("--output-format") + 1] == "json"


def test_extract_json_ignores_prose():
    assert extract_json('Sure! {"a": {"b": 1}} hope that helps') == {"a": {"b": 1}}


@pytest.mark.parametrize("text", ["no braces", "{not json}", "} {"])
def test_extract_json_raises(text):
    with pytest.raises(ValueError):
        extract_json(text)


def test_extract_html_strips_fences():
    text = "Here:\n```html\n<!doctype html>\n<html><body>x</body></HTML>\n```\nDone"
    assert extract_html(text) == "<!doctype html>\n<html><body>x</body></HTML>"
    assert extract_html("<HTML>y</html> trailing") == "<HTML>y</html>"


def test_extract_html_raises():
    with pytest.raises(ValueError):
        extract_html("<html>never closed")
    with pytest.raises(ValueError):
        extract_html("just prose")


def test_lockdown_cmd_no_tools():
    cmd = lockdown_cmd("hi", "haiku", tools="")
    assert cmd[cmd.index("--tools") + 1] == ""
    assert "--allowedTools" not in cmd
    assert "--strict-mcp-config" in cmd and cmd[cmd.index("--setting-sources") + 1] == ""


def test_ask_retries_while_claude_is_being_updated(monkeypatch, tmp_path):
    from firm_memory import llm
    import errno, subprocess, types
    calls = []

    def run(*a, **k):
        calls.append(1)
        if len(calls) == 1:
            raise FileNotFoundError(errno.ENOENT, "No such file", "claude")
        if len(calls) == 2:
            raise OSError(errno.ENOEXEC, "Exec format error", "claude")
        return types.SimpleNamespace(stdout='{"result": "ok"}', stderr="")

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    assert llm.ask("p", tmp_path, "haiku") == "ok"
    assert len(calls) == 3


@pytest.mark.parametrize('stdout,returncode', [
    ('{"is_error": true, "result": "usage limit"}', 0),
    ('{"subtype": "error_during_execution", "result": "failed"}', 0),
    ('', 1),
    ("You've hit your weekly limit · resets Dec 25", 0),
])
def test_ask_refuses_cli_errors(monkeypatch, tmp_path, stdout, returncode):
    from firm_memory import llm
    from types import SimpleNamespace
    monkeypatch.setattr(llm.subprocess, 'run', lambda *a, **k: SimpleNamespace(
        stdout=stdout, stderr='', returncode=returncode))
    with pytest.raises(RuntimeError, match='Claude'):
        llm.ask('p', tmp_path, 'sonnet')


def test_benchmark_aborts_on_model_error(tmp_path):
    from firm_memory import llm
    from firm_memory.generate import run_bench
    calls = []
    def unavailable(*a, **k):
        calls.append(1)
        raise llm.ModelCallError('Claude unavailable')
    tasks = [{'id': str(i), 'slide': 'real.jpg', 'audience': 'board',
              'company': 'Example', 'slide_type': 'comps', 'facts': '100'} for i in range(5)]
    with pytest.raises(RuntimeError, match='Claude'):
        run_bench(tmp_path, 'sonnet', None, gen=unavailable, workers=1,
                  load=lambda root: tasks, size_fn=lambda p: (1600, 900))
    assert len(calls) == 1


def test_judging_aborts_on_model_error(tmp_path):
    import json
    from firm_memory import llm, judge
    run = tmp_path / 'bench/runs/run'
    run.mkdir(parents=True)
    (run / 'run.json').write_text(json.dumps({'tasks': ['t']}))
    (run / 't.jpg').write_bytes(b'candidate')
    (tmp_path / 'real.jpg').write_bytes(b'real')
    calls = []
    def unavailable(*a, **k):
        calls.append(1)
        raise llm.ModelCallError('Claude unavailable')
    with pytest.raises(RuntimeError, match='Claude'):
        judge.judge_run(tmp_path, 'run', ask=unavailable, workers=1,
                        tasks=[{'id': 't', 'slide': 'real.jpg', 'approved': False}])
    assert len(calls) == 1
    assert not (run / 'judgements.jsonl').exists()


def _fake_cli(monkeypatch, used):
    import json, subprocess, types
    out = json.dumps({"result": "ok", "modelUsage": {m: {} for m in used}})
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: types.SimpleNamespace(stdout=out, stderr="", returncode=0))


def test_a_pinned_model_must_be_the_model_that_answered(monkeypatch, tmp_path):
    from firm_memory import llm
    _fake_cli(monkeypatch, ["claude-sonnet-5-6"])
    with pytest.raises(llm.ModelCallError, match="claude-sonnet-5-5"):
        llm.ask("hi", tmp_path, "claude-sonnet-5-5")
    _fake_cli(monkeypatch, ["claude-sonnet-5-5"])
    assert llm.ask("hi", tmp_path, "claude-sonnet-5-5") == "ok"
    _fake_cli(monkeypatch, ["claude-sonnet-5-6"])  # an alias pins nothing
    assert llm.ask("hi", tmp_path, "sonnet") == "ok"


def test_extract_html_takes_the_last_complete_document_when_the_reply_repeats_it():
    from firm_memory.llm import extract_html
    reply = ("<!DOCTYPE html><html><body>draft</body></html>\n"
             "The file write didn't come back with a result. I'll write it again.\n"
             "<!DOCTYPE html><html><body>final</body></html>")
    assert extract_html(reply) == "<!DOCTYPE html><html><body>final</body></html>"


def test_ask_accepts_the_fable_id_and_reports_usage_when_asked(monkeypatch, tmp_path):
    import json, subprocess, types
    from firm_memory import llm
    out = json.dumps({"result": "ok", "modelUsage": {"claude-fable-5-2": {}}, "total_cost_usd": 0.5,
                      "usage": {"input_tokens": 10, "output_tokens": 20, "cache_read_input_tokens": 3}})
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: types.SimpleNamespace(stdout=out, stderr="", returncode=0))
    used = []
    assert llm.ask("hi", tmp_path, "claude-fable-5-2", usage=used) == "ok"
    assert used == [{"model": "claude-fable-5-2", "input_tokens": 10, "output_tokens": 20,
                     "cache_read_input_tokens": 3, "cache_creation_input_tokens": 0, "cost_usd": 0.5}]
    assert llm.ask("hi", tmp_path, "claude-fable-5-2") == "ok"  # default path unchanged
