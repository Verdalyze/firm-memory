import json
import os

import pytest

from firm_memory import cli, firm_store, graph


def test_private_marker_and_repeated_use(tmp_path):
    store = tmp_path / "private"
    firm_store.check_firm(store, "Fictional & Co")
    firm_store.check_firm(store, "Fictional & Co")
    if os.name == "posix":
        assert not (store.stat().st_mode & 0o077)
        assert not ((store / ".firm.json").stat().st_mode & 0o077)
    with pytest.raises(ValueError, match="different firm"):
        cli.standard_draft("Other", store)
    assert not (store / ".salt").exists()


def test_legacy_summary_checked_before_writes(tmp_path):
    (tmp_path / "summary.json").write_text(json.dumps({"firm": "Alpha"}))
    with pytest.raises(ValueError, match="different firm"):
        firm_store.check_firm(tmp_path, "Beta")
    assert not (tmp_path / ".firm.json").exists()
    firm_store.check_firm(tmp_path, "Alpha")


@pytest.mark.parametrize("name", ["", " ", ".", "..", "a/b", "a\\b", "a\nb"])
def test_firm_names_are_single_components(tmp_path, name):
    with pytest.raises(ValueError):
        firm_store.check_firm(tmp_path, name)
    assert not list(tmp_path.iterdir())


def test_fail_closed_on_incomplete_metadata(tmp_path):
    (tmp_path / ".firm.json").write_text("{")
    with pytest.raises(ValueError, match="identity"):
        firm_store.check_firm(tmp_path, "Alpha")


def test_graph_checks_identity_before_login(tmp_path, monkeypatch):
    firm_store.check_firm(tmp_path, "Alpha")
    monkeypatch.setattr(graph, "device_login", lambda *a: pytest.fail("unexpected login"))
    with pytest.raises(SystemExit, match="different firm"):
        cli.main(["graph", "sync", "--tenant", "T", "--client-id", "C", "--site", "S",
                  "--folder", "F", "--store", str(tmp_path), "--firm", "Beta"])


@pytest.mark.skipif(os.name != "posix", reason="POSIX permissions")
def test_store_check_reports_only_counts(tmp_path, capsys):
    store = tmp_path / "PrivateDirectory"
    firm_store.check_firm(store, "Example")
    args = ["check-store", "--store", str(store), "--firm", "Example"]
    cli.main(args)
    assert "passed" in capsys.readouterr().out
    file = store / "PrivateName"
    file.write_text("Sensitive")
    file.chmod(0o644)
    (store / "link").symlink_to(tmp_path)
    with pytest.raises(SystemExit) as exc:
        cli.main(args)
    assert exc.value.code == 1
    out = capsys.readouterr().out
    assert "shared_modes=1" in out and "links=1" in out
    assert "Private" not in out and "Sensitive" not in out
    assert file.stat().st_mode & 0o044


def test_store_check_never_binds_missing_or_legacy_store(tmp_path):
    store = tmp_path / "Absent"
    args = ["check-store", "--store", str(store), "--firm", "Example"]
    with pytest.raises(SystemExit, match="store"):
        cli.main(args)
    assert not store.exists()
    store.mkdir()
    with pytest.raises(SystemExit, match="identity"):
        cli.main(args)
    assert not list(store.iterdir())
