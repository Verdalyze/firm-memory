"""Synthetic, offline PowerPoint workflow from local intake to approved MCP replies."""
import io
import json
from pathlib import Path

import pytest

from firm_memory import cli, serve
from firm_memory.pptx_write import make_pptx


def test_private_office_flow(tmp_path, capsys, monkeypatch):
    def offline(*args, **kwargs):
        pytest.fail("Local standard generation must stay offline")

    monkeypatch.setattr(cli, "ASK", offline)
    monkeypatch.setattr("socket.socket", offline)
    monkeypatch.setattr("subprocess.Popen", offline)

    root, store = tmp_path / "input", tmp_path / "store"
    names = tmp_path / "names.txt"
    names.write_text("Fictivox Holdings\n")
    author = "Tivora Mellune"
    body = "Fictivox revenue grew 38.74% per Tivora Mellune at redkite@example.invalid or +1 202-555-0147"
    for matter in ("Zintara", "Mavolyn"):
        folder = root / matter
        folder.mkdir(parents=True)
        props = {"creator": author, "last_modified_by": author, "modified": "2025-01-01T00:00:00Z"}
        make_pptx(folder / "Deck v1.pptx", [{"title": "Fictivox overview", "body": [body]}], props,
                  comments=[{"slide": 1, "author": author, "text": "violetmemo", "date": props["modified"]}])
        make_pptx(folder / "Deck v2.pptx",
                  [{"title": "Fictivox revenue is higher after pricing changes", "body": ["Revenue grew"]}],
                  {**props, "modified": "2025-02-01T00:00:00Z"})

    private = ("Fictivox", "Tivora", "Mellune", "redkite", "example.invalid", "202-555-0147",
               "38.74", "violetmemo", "Zintara", "Mavolyn")

    def check_clean(text):
        for token in private:
            assert token.lower() not in text.lower()

    common = ["--firm", "sample", "--store", str(store)]

    def run(*args):
        cli.main([*args, *common])
        out, err = capsys.readouterr()
        check_clean(out + err)
        return out.strip()

    def served():
        requests = [json.dumps({"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": name}})
                    for i, name in enumerate(("house_standard", "rules", "exemplars"))]
        monkeypatch.setattr("sys.stdin", io.StringIO("\n".join(requests)))
        results = [json.loads(line)["result"] for line in run("serve").splitlines()]
        assert len(results) == 3 and all(not r["isError"] for r in results)
        return [r["content"][0]["text"] for r in results]

    run("ingest", str(root))
    raw = "".join((store / f"{name}.jsonl").read_text() for name in ("edits", "deliverables", "comments"))
    assert all(token in raw for token in private)
    check_clean((store / "summary.json").read_text())

    review, digest = run("standard", "draft", "--model", "none", "--names", str(names)).splitlines()
    draft = Path(review).parent
    assert json.loads((draft / "draft.json").read_text())["model"] == "none"
    assert served() == [serve.NONE] * 3

    run("standard", "approve", draft.name, "--hash", digest.removeprefix("hash: "), "--by", "reviewer",
        "--names", str(names))
    export = store / "exports" / "1"
    for directory in (draft, export):
        for file in directory.rglob("*"):
            if file.is_file():
                check_clean(file.read_text())
    check_clean((store / "exports.jsonl").read_text())
    standard, rules, examples = served()
    assert (export / "standard.md").read_text() in standard
    assert "Reviewers" in rules
    assert json.loads(examples)
    for placeholder in ("[CLIENT]", "[PERSON]", "[EMAIL]", "[PHONE]"):
        assert placeholder in examples
