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
