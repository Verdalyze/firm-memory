import json
from pathlib import Path

import pytest

from firm_memory import cli, pack


def make_corpus(root: Path, decks: list[dict]) -> None:
    """decks: {acc, cik, bank, slides: [(slide_type, title_is_action, footnotes, text, chart_types)]}"""
    ed = root / "edgar"
    ed.mkdir(parents=True)
    rows = []
    for d in decks:
        imgs = [f"img{i:03d}.jpg" for i in range(len(d["slides"]))]
        rows.append({"accession": d["acc"], "cik": d["cik"], "exhibit": "ex99c.htm", "images": imgs, "date": "2026-01-01"})
        sd = ed / d["acc"] / "ex99c"
        sd.mkdir(parents=True)
        for img, (typ, act, fn, text, charts) in zip(imgs, d["slides"]):
            (sd / img).write_bytes(b"x")
            (sd / img).with_suffix(".json").write_text(json.dumps({
                "title": "T", "title_is_action_title": act, "slide_type": typ, "chart_types": charts,
                "text": text, "layout": "L", "footnotes": fn, "bank": d["bank"]}))
    (ed / "manifest.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")


def decks():
    s = lambda typ, act=True, fn=True, text="a b c", ch=(): (typ, act, fn, text, list(ch))
    return [
        {"acc": "A1", "cik": "1", "bank": "Alpha", "slides": [s("Cover"), s("DCF ", True, True, "one two three four", ["table"]), s("Football Field", ch=["football field"])]},
        {"acc": "A2", "cik": "2", "bank": "Beta", "slides": [s("cover"), s("dcf", False, False, "one two"), s("football field", ch=["football field"])]},
        {"acc": "A3", "cik": "3", "bank": "Gamma", "slides": [s("cover"), s("dcf", True, False, "one"), s("football field", ch=["bar"])]},
    ]


def test_stats_counts(tmp_path):
    make_corpus(tmp_path, decks())
    st = pack.stats(pack.train_slides(tmp_path, set()))
    assert st["slides"] == 9 and st["banks"] == ["Alpha", "Beta", "Gamma"]
    d = st["by_type"]["dcf"]
    assert d["count"] == 3 and d["banks"] == 3 and d["median_words"] == 2
    assert d["action_title_share"] == pytest.approx(2 / 3) and d["footnote_share"] == pytest.approx(1 / 3)
    assert st["by_type"]["football field"]["chart_types"] == {"football field": 2, "bar": 1}
    assert st["storyline"] == ["cover", "dcf", "football field"]


def test_excluded_ciks_from_tasks(tmp_path):
    make_corpus(tmp_path, decks())
    rows = (tmp_path / "edgar/manifest.jsonl").read_text()
    amended = {"accession": "A1b", "cik": "1", "exhibit": "ex99c.htm", "images": [], "date": "2026-02-01"}
    (tmp_path / "edgar/manifest.jsonl").write_text(rows + json.dumps(amended) + "\n")
    (tmp_path / "bench/tasks").mkdir(parents=True)
    (tmp_path / "bench/tasks/t1.json").write_text(json.dumps({"id": "t1", "accession": "A1"}))
    ex = pack.excluded_ciks(tmp_path)
    assert ex == {"1"}
    slides = pack.train_slides(tmp_path, ex)
    assert len(slides) == 6 and all(row["cik"] != "1" for _, row in slides)


@pytest.mark.parametrize("reverse", [False, True])
def test_shared_accessions_exclude_connected_issuers_only(tmp_path, reverse):
    make_corpus(tmp_path, decks())
    manifest = tmp_path / "edgar/manifest.jsonl"
    rows = list(map(json.loads, manifest.read_text().splitlines()))
    # A1 connects issuers 1 and 2. A2 also connects 2 to 4, leaving 3 independent.
    rows.extend([dict(rows[0], cik="2"), dict(rows[1], cik="4"), dict(rows[1], cik="4")])
    if reverse:
        rows.reverse()
    manifest.write_text("\n".join(map(json.dumps, rows)))
    tasks = tmp_path / "bench/tasks"
    tasks.mkdir(parents=True)
    (tasks / "t1.json").write_text(json.dumps({"id": "t1", "accession": "A1"}))
    excluded = pack.excluded_ciks(tmp_path)
    assert excluded == {"1", "2", "4"}
    assert {row["accession"] for _, row in pack.train_slides(tmp_path, excluded)} == {"A3"}


def test_sample_round_robin_banks(tmp_path):
    make_corpus(tmp_path, decks())
    texts, images = pack.sample(pack.train_slides(tmp_path, set()), per_type=3, images=3)
    ff = [t for t in texts if t["slide_type"] == "football field"]
    assert len(ff) == 3 and all(t["title"] == "T" for t in ff)
    assert not [t for t in texts if t["slide_type"] == "cover"]
    assert len(images) == 3 and len({p.parent.parent.name for p in images}) == 3  # one per bank first


def test_scrub_word_boundary():
    clean, removed = pack.scrub("Citizens agree\nCiti did it\ngoldman said\nMorgan Stanley led\nJPM too\nfine", list(pack.BANKS) + ["Alpha"])
    assert clean.splitlines() == ["Citizens agree", "fine"] and len(removed) == 4


def test_scrub_variants():
    names = ["JP Morgan", "J.P.Morgan", "Merrill Lynch", "Merrill", "Perella", "Houlihan", "Allen & Co", "Evercore ISI", "BofA Securities", "Houlihan  Lokey"]
    text = "\n".join(f"{n} did it" for n in names) + "\nfine"
    clean, removed = pack.scrub(text, list(pack.BANKS))
    assert clean == "fine" and len(removed) == len(names)


def test_build_pack_rejects_split_bank_name(tmp_path):
    make_corpus(tmp_path, decks())
    ask, _ = fake_ask([f"rule {i}" for i in range(44)] + ["led by Morgan", "Stanley again"])
    with pytest.raises(ValueError, match="bank"):
        pack.build_pack(tmp_path, "p3", ask=ask, curated=False)
    assert not (tmp_path / "packs/p3.md").exists()


def test_missing_task_accession_raises(tmp_path):
    make_corpus(tmp_path, decks())
    (tmp_path / "bench/tasks").mkdir(parents=True)
    (tmp_path / "bench/tasks/t1.json").write_text(json.dumps({"id": "t1", "accession": "NOPE"}))
    with pytest.raises(ValueError, match="NOPE"):
        pack.excluded_ciks(tmp_path)


def test_bank_counts_normalised(tmp_path):
    ds = decks()
    ds[0]["bank"], ds[1]["bank"], ds[2]["bank"] = "Lazard", "LAZARD Ltd", "Lazard and Evercore Securities"
    make_corpus(tmp_path, ds)
    st = pack.stats(pack.train_slides(tmp_path, set()))
    assert st["by_type"]["dcf"]["banks"] == 2 and st["n_banks"] == 2
    assert {"Lazard", "Evercore Securities"} <= set(st["banks"])


def fake_ask(lines):
    seen = {}

    def ask(prompt, cwd):
        seen["files"] = sorted(p.name for p in Path(cwd).iterdir())
        return "```markdown\n" + "\n".join(lines) + "\n```"
    return ask, seen


def test_build_pack_writes_and_scrubs(tmp_path):
    make_corpus(tmp_path, decks())
    ask, seen = fake_ask([f"rule {i}" for i in range(44)] + ["Morgan Stanley uses navy"])
    md = pack.build_pack(tmp_path, "p1", ask=ask, curated=False)
    assert md == tmp_path / "packs/p1.md" and "Morgan Stanley" not in md.read_text() and "```" not in md.read_text()
    meta = json.loads((tmp_path / "packs/p1.json").read_text())
    assert meta["removed_lines"] == ["Morgan Stanley uses navy"] and meta["name"] == "p1" and meta["banks_count"] == 3
    assert set(meta["train_accessions"]) == {"A1", "A2", "A3"}
    assert seen["files"] and all(n.startswith("s") and n.endswith(".jpg") for n in seen["files"])


def test_build_pack_rejects_short(tmp_path):
    make_corpus(tmp_path, decks())
    ask, _ = fake_ask(["a", "b"])
    with pytest.raises(ValueError):
        pack.build_pack(tmp_path, "p2", ask=ask, curated=False)
    assert not (tmp_path / "packs/p2.md").exists()


def test_cli_pack_build(monkeypatch, tmp_path, capsys):
    calls = []

    def fake(root, name, model="opus"):
        calls.append((root, name, model))
        (root / "packs").mkdir()
        (root / "packs/x.md").write_text("a\nb\n")
        (root / "packs/x.json").write_text(json.dumps({"removed_lines": ["z"]}))
        return root / "packs/x.md"
    monkeypatch.setattr(pack, "build_pack", fake)
    cli.main(["pack", "build", "--name", "x", "--model", "sonnet", "--root", str(tmp_path)])
    assert calls == [(tmp_path, "x", "sonnet")]
    out = capsys.readouterr().out
    assert "x.md" in out and "2 lines" in out and "1 scrubbed" in out


def test_junk_bank_values_ignored(tmp_path):
    ds = decks()
    ds[0]["bank"], ds[1]["bank"], ds[2]["bank"] = "N/A", "Lazard, Ltd", "none"
    make_corpus(tmp_path, ds)
    st = pack.stats(pack.train_slides(tmp_path, set()))
    assert st["banks"] == ["Lazard"] and st["n_banks"] == 1
    clean, removed = pack.scrub("a DCF with a range", [*pack.BANKS, *st["banks"]])
    assert clean == "a DCF with a range" and not removed
