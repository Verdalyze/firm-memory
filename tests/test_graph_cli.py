import json

import pytest

from firm_memory import cli, graph
from test_sync import _graph

ARGS = ["graph", "sync", "--firm", "acme", "--tenant", "T", "--client-id", "C",
        "--site", "host.sharepoint.com:/sites/Firm", "--folder", "Matters"]


@pytest.fixture
def fake(monkeypatch):
    logins = []
    monkeypatch.setattr(graph, "device_login", lambda *a, **k: logins.append(a) or "tok")
    monkeypatch.setattr(graph, "Graph", lambda token, **k: _graph())
    return logins


def test_graph_sync_prints_counts_only(fake, tmp_path, capsys):
    cli.main(ARGS + ["--store", str(tmp_path)])
    out = capsys.readouterr().out
    assert fake[0][2] == "Files.Read.All Sites.Read.All"
    assert "versions" in out and "downloaded" in out
    for leak in ("Oak", "Deck", "Ann", "Cy", "tok"):
        assert leak not in out
    assert not (tmp_path / "edits.jsonl").exists()


def test_graph_sync_ingest_writes_edits(fake, tmp_path, capsys):
    cli.main(ARGS + ["--store", str(tmp_path), "--ingest"])
    out = capsys.readouterr().out
    assert "edits" in out and "Deck" not in out
    assert (tmp_path / "edits.jsonl").is_file()


def test_graph_sync_refuses_repo_store_before_login(fake, capsys):
    with pytest.raises(SystemExit):
        cli.main(ARGS + ["--store", str(cli.Path(__file__).parent)])
    assert fake == []


def test_graph_sync_env_fallback(fake, tmp_path, monkeypatch):
    monkeypatch.setenv("FIRM_MEMORY_TENANT", "ET")
    monkeypatch.setenv("FIRM_MEMORY_CLIENT_ID", "EC")
    a = [x for x in ARGS if x not in ("T", "C", "--tenant", "--client-id")]
    cli.main(a + ["--store", str(tmp_path)])
    assert fake[0][:2] == ("ET", "EC")


def test_graph_sync_failure_prints_type_only(monkeypatch, tmp_path):
    class Boom:
        def get_json(self, url):
            raise FileNotFoundError(2, "no such", "/secret/Client Matters")
    monkeypatch.setattr(graph, "device_login", lambda *a, **k: "tok")
    monkeypatch.setattr(graph, "Graph", lambda token, **k: Boom())
    with pytest.raises(SystemExit) as e:
        cli.main(ARGS[:-1] + ["Client Matters", "--store", str(tmp_path)])
    assert e.value.code == "error: FileNotFoundError"
