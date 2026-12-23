import json

import pytest

from firm_memory import cli, ingest as ing
from firm_memory.pptx_write import make_pptx


def _store(tmp_path, author="Jane Roe", firm="firm"):
    root = tmp_path / "in"
    for m in ("Alpha", "Beta"):
        (root / m).mkdir(parents=True)
        p = lambda i: {"creator": author, "last_modified_by": author, "modified": f"2026-1{i}-01T10:00:00Z"}
        make_pptx(root / m / "Deck v1.pptx", [{"title": "Acme overview", "body": ["Acme revenue grew 5 percent in the year to date"]}],
                  p(0), comments=[{"slide": 1, "author": author, "text": "Acme is too wordy", "date": "2026-10-02T00:00:00Z"}])
        make_pptx(root / m / "Deck v2.pptx", [{"title": "Acme growth is driven by pricing and volume", "body": ["Revenue up"]}], p(1))
    store = tmp_path / "store"
    ing.ingest(root, firm, store)
    names = tmp_path / "names.txt"
    names.write_text("Acme\n")
    return store, names


def _all_text(d):
    return "".join(p.read_text() for p in d.rglob("*") if p.is_file())


def _draft(store, names, capsys, *extra):
    cli.main(["standard", "draft", "--firm", "firm", "--store", str(store), "--names", str(names), *extra])
    out = capsys.readouterr().out.split("\n")
    return out[0], out[1].split()[-1]


def test_draft_approve_flow(tmp_path, capsys):
    store, names = _store(tmp_path)
    review, h = _draft(store, names, capsys, "--model", "none")
    drafts = store / "drafts"
    text = _all_text(drafts)
    assert "Acme" not in text and "Jane Roe" not in text and "Roe" not in text
    assert review.endswith("review.html") and h in (drafts / review.split("/")[-2] / "review.html").read_text()
    did = review.split("/")[-2]
    args = ["standard", "approve", "--firm", "firm", "--store", str(store), "--names", str(names), did, "--by", "me"]
    with pytest.raises(SystemExit):
        cli.main([*args, "--hash", "0" * 64])
    cli.main([*args, "--hash", h])
    assert (store / "exports/1/SKILL.md").exists()
    assert len((store / "exports.jsonl").read_text().splitlines()) == 1
    cli.main(["standard", "list", "--firm", "firm", "--store", str(store)])
    assert "export 1" in capsys.readouterr().out and did in drafts.iterdir().__next__().name


def test_model_reply_with_client_name_refused(tmp_path, capsys, monkeypatch):
    store, names = _store(tmp_path)
    monkeypatch.setattr(cli, "ASK", lambda prompt: "1. Acme must be mentioned.")
    with pytest.raises(SystemExit, match="leak"):
        cli.main(["standard", "draft", "--firm", "firm", "--store", str(store), "--names", str(names), "--model", "sonnet"])
    assert not (store / "drafts").exists()


def test_model_reply_used_when_clean(tmp_path, capsys, monkeypatch):
    store, names = _store(tmp_path)
    monkeypatch.setattr(cli, "ASK", lambda prompt: "1. write takeaway titles (support 4)")
    review, _ = _draft(store, names, capsys, "--model", "sonnet")
    assert "write takeaway titles" in _all_text(store / "drafts")


def test_approve_requires_names_when_draft_used_them(tmp_path, capsys):
    store, names = _store(tmp_path)
    review, h = _draft(store, names, capsys, "--model", "none")
    did = review.split("/")[-2]
    with pytest.raises(SystemExit, match="names"):
        cli.main(["standard", "approve", "--firm", "firm", "--store", str(store), did, "--by", "me", "--hash", h])
    assert not (store / "exports").exists() or not any((store / "exports").iterdir())


def test_draft_keeps_tool_text_readable(tmp_path, capsys):
    store, names = _store(tmp_path)
    review, _ = _draft(store, names, capsys, "--model", "none")
    std = (store / "drafts" / review.split("/")[-2] / "standard.md").read_text()
    assert std.startswith("# House standard") and "## Rules" in std and "## Exemplars" in std


def test_model_run_needs_names(tmp_path, capsys, monkeypatch):
    store, _ = _store(tmp_path)
    monkeypatch.setattr(cli, "ASK", lambda prompt: "1. ok")
    with pytest.raises(SystemExit, match="a model run needs --names"):
        cli.main(["standard", "draft", "--firm", "firm", "--store", str(store), "--model", "sonnet"])
    assert not (store / "drafts").exists()


@pytest.mark.parametrize("firm,author", [("Roe Partners", "Jane Roe"), ("firm", "Tom House")])
def test_tool_text_not_leak_checked(tmp_path, firm, author):
    store, names = _store(tmp_path, author, firm)
    review, h = cli.standard_draft(firm, store, names, None, "none")
    text = _all_text(review.parent)
    assert author.split()[0] not in text and "Acme" not in text
    out = cli.standard_approve(firm, store, review.parent.name, h, "admin", names)
    assert author.split()[0] not in _all_text(out)


def test_model_reply_is_anonymised(tmp_path, capsys, monkeypatch):
    store, names = _store(tmp_path)
    monkeypatch.setattr(cli, "ASK", lambda prompt: "1. Cut $1.2bn claims; ask x@y.com (support 4)")
    review, _ = _draft(store, names, capsys, "--model", "sonnet")
    std = (store / "drafts" / review.split("/")[-2] / "standard.md").read_text()
    assert "1.2" not in std and "x@y.com" not in std and "$[X.X]bn" in std and "[EMAIL]" in std


def test_standard_draft_is_local_even_with_provider_installed(tmp_path, capsys, monkeypatch):
    store, names = _store(tmp_path)
    monkeypatch.setattr("shutil.which", lambda _: "/mock/provider")
    monkeypatch.setattr(cli, "ASK", lambda _: pytest.fail("implicit provider call"))
    review, _ = _draft(store, names, capsys)
    meta = json.loads((store / "drafts" / review.split("/")[-2] / "draft.json").read_text())
    assert meta["model"] == "none"


def test_final_outbound_prompt_checked_before_dispatch(tmp_path, monkeypatch):
    store, names = _store(tmp_path)
    monkeypatch.setattr(cli.standard, "model_prompt", lambda *args: "Acme")
    monkeypatch.setattr(cli, "ASK", lambda _: pytest.fail("sent blocked prompt"))
    with pytest.raises(ValueError, match="prompt failed"):
        cli.standard_draft("firm", store, names, model="sonnet")
    assert not (store / "drafts").exists()


def test_approval_verifies_names_set_not_only_count(tmp_path):
    store, names = _store(tmp_path)
    names.write_text("Acme\nAlpha\n")
    review, digest = cli.standard_draft("firm", store, names)
    names.write_text("Acme\nBeta\n")
    with pytest.raises(ValueError, match="names"):
        cli.standard_approve("firm", store, review.parent.name, digest, "owner", names)
    assert not (store / "exports.jsonl").exists()
    names.write_text("Alpha\nAcme\n")
    assert cli.standard_approve("firm", store, review.parent.name, digest, "owner", names).is_dir()


def test_review_command_identifies_custom_store(tmp_path):
    import html
    import re
    import shlex

    firm = "Fictional & Partners"
    store, names = _store(tmp_path, firm=firm)
    review, _ = cli.standard_draft(firm, store, names)
    cmd = html.unescape(re.search(r"<h2>Approve</h2><pre>(.*?)</pre>", review.read_text()).group(1))
    args = shlex.split(cmd)
    assert args[args.index("--firm")+1] == firm
    assert args[args.index("--store")+1] == str(store.resolve())
    assert "--names" in args


def test_model_receives_only_known_patterns_and_counts(tmp_path, monkeypatch):
    store, names = _store(tmp_path)
    captured = []
    monkeypatch.setattr(cli, "ASK", lambda p: captured.append(p) or "1. Shorten body copy")
    original = cli.standard.rules_from

    def with_unknown(edits, comments):
        rules = original(edits, comments)
        return rules + [dict(rules[0], pattern="chart: unknownmarker")]

    monkeypatch.setattr(cli.standard, "rules_from", with_unknown)
    cli.standard_draft("firm", store, names, model="stub")
    prompt, = captured
    assert "2 edits" in prompt
    assert all(token not in prompt for token in ("wordy", "pricing", "unknownmarker", "overview"))


@pytest.mark.parametrize("reply", [
    "1. Compare margins.\n2. Label forecasts.",
    "- Compare margins.\n- Label forecasts.",
    "1) Compare margins.\n2) Label forecasts.",
    "Compare margins.\nLabel forecasts.",
    "## Charts\nCompare margins.\n## Notes\nLabel forecasts.",
    "Compare margins.\n1. Label forecasts.",
])
def test_approved_wording_reaches_both_briefs(tmp_path, monkeypatch, reply):
    from firm_memory import serve

    store, names = _store(tmp_path)
    monkeypatch.setattr(cli, "ASK", lambda _: reply)
    review, digest = cli.standard_draft("firm", store, names, model="stub")
    tools = {t["name"]: t["fn"] for t in serve.tools_for(store, None, firm="firm")}
    assert "Compare margins" not in tools["rules"]({})
    cli.standard_approve("firm", store, review.parent.name, digest, "reviewer", names)
    assert "Compare margins." in tools["house_standard"]({})
    assert "Compare margins" in tools["rules"]({"query": "margins"})
    for stage in ("design", "review"):
        for mode in ("house", "enhance", "independent"):
            result = tools["work_brief"]({"topic": "operations", "stage": stage, "mode": mode})
            assert "Compare margins." in result and "Label forecasts." in result
            assert "## Exemplars" not in result


def test_edit_coverage_is_local_review_context(tmp_path):
    store, names = _store(tmp_path)
    with (store / "deliverables.jsonl").open("a") as f:
        for _ in range(2):
            print(json.dumps({"matter": "Third", "deliverable": "Final", "props": {}}), file=f)
    review, digest = cli.standard_draft("firm", store, names)
    assert "2 of 3 deliverables" in review.read_text()
    approved = cli.standard_approve("firm", store, review.parent.name, digest, "reviewer", names)
    assert "2 of 3 deliverables" not in (approved / "standard.md").read_text()
