import json
from datetime import date

import pytest

from firm_memory import cli, library
from test_pack import make_corpus


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch):
    class FixedDate(date):
        @classmethod
        def today(cls):
            return cls(2026, 12, 23)
    monkeypatch.setattr(library, "date", FixedDate)


def reviewed(root):
    def slide(name):
        return ("DCF", name != "A", name != "A", "very long obsolete text" if name == "A" else "short", [name])

    make_corpus(root, [{"acc": name, "cik": name, "bank": bank, "slides": [slide(name)] * 3}
                       for name, bank in zip("ABC", ["Moelis", "Evercore", "Barclays"])])
    manifest = root / "edgar/manifest.jsonl"
    rows = list(map(json.loads, manifest.read_text().splitlines()))
    for row, day in zip(rows, [29, 28, 27]):
        row["date"] = f"2026-10-{day}"
        for img in row["images"]:
            file = manifest.parent / row["accession"] / "ex99c" / img
            file.write_text(row["accession"] + img)
            data = json.loads(file.with_suffix(".json").read_text())
            data["layout"] = "Layout " + row["accession"]
            file.with_suffix(".json").write_text(json.dumps(data))
    manifest.write_text("\n".join(map(json.dumps, rows)))
    reviews = list(library.review_candidates(root))
    assert len(reviews) == 9 and all(x["decision"] == "pending" and not x["book_date"] for x in reviews)
    for r in reviews:
        r.update(decision="include", book_date={"A": "2026-01", "B": "2026-07", "C": "2026-10-02"}[r["accession"]])
    return reviews


def build(root, reviews, since=date(2026, 7, 1), as_of=date(2026, 10, 28), **kw):
    path = root / "reviews.jsonl"
    path.write_text("\n".join(map(json.dumps, reviews)))
    return library.build_library(root, kw.pop("pack", None), root / f"out-{len(list(root.glob('out-*.json')))}.json", reviews=path,
                                 since=since, as_of=as_of, **kw)


def test_whole_entry_uses_reviewed_book_dates_and_publication_time(tmp_path):
    rows = reviewed(tmp_path)
    e, = build(tmp_path, rows, as_of=date(2026, 10, 30))["entries"]
    assert e["layouts"] == ["Layout C", "Layout B"]  # The newest filing contains the oldest book.
    assert e["slides"] == 6 and e["banks"] == 2 and e["chart_types"] == ["B", "C"]
    assert e["action_title_share"] == e["footnote_share"] == 1 and e["median_words"] == 1
    assert not build(tmp_path, rows, as_of=date(2026, 10, 27))["entries"]  # B still unpublished.
    assert not build(tmp_path, rows, since=date(2026, 7, 2))["entries"]  # No assumed July day.
    assert len(build(tmp_path, rows)["entries"]) == 1


def test_unreviewed_and_excluded_never_refill_a_sparse_type(tmp_path):
    rows = reviewed(tmp_path)
    rows[-1]["decision"] = "pending"
    assert build(tmp_path, rows)["entries"][0]["slides"] == 5
    rows[-2]["decision"] = "exclude"
    assert not build(tmp_path, rows)["entries"]
    assert not build(tmp_path, rows[:-3])["entries"]


@pytest.mark.parametrize("bad", ["", "2026-07-32", "2026-10-30", "20261011", "2026-W10-2", None])
def test_no_invented_or_impossible_book_dates(tmp_path, bad):
    rows = reviewed(tmp_path)
    for row in rows[-3:]:
        row["book_date"] = bad
    with pytest.raises(ValueError):
        build(tmp_path, rows)


def test_conflicting_decisions_dates_or_unscoped_recipes_stop_the_build(tmp_path):
    rows = reviewed(tmp_path)
    with pytest.raises(ValueError):
        build(tmp_path, rows + [dict(rows[-1], decision="exclude")])
    with pytest.raises(ValueError):
        build(tmp_path, rows, since=date(2026, 11, 1))
    with pytest.raises(ValueError):
        build(tmp_path, rows, pack=tmp_path / "external.md")
    with pytest.raises(ValueError):
        build(tmp_path, rows, curated=False)
    rows[-1]["book_date"] = "2026-10-01"
    with pytest.raises(ValueError):
        build(tmp_path, rows)


@pytest.mark.parametrize("changed", ["img000.jpg", "img001.jpg", "img001.json"])
def test_changed_cover_image_or_reading_invalidates_approved_evidence(tmp_path, changed):
    rows = reviewed(tmp_path)
    file = tmp_path / "edgar/C/ex99c" / changed
    file.write_bytes(file.read_bytes().replace(b"short", b"changed") if file.suffix == ".json" else b"revised")
    with pytest.raises(ValueError, match="changed"):
        build(tmp_path, rows)


def test_image_repeats_and_benchmark_books_do_not_get_a_vote(tmp_path):
    reviewed(tmp_path)
    image = tmp_path / "edgar/C/ex99c/img001.jpg"
    image.write_bytes((tmp_path / "edgar/B/ex99c/img002.jpg").read_bytes())
    reviews = [dict(r, decision="include", book_date="2026-10-01") for r in library.review_candidates(tmp_path)]
    assert build(tmp_path, reviews)["entries"][0]["slides"] == 5
    (tmp_path / "bench/tasks").mkdir(parents=True)
    (tmp_path / "bench/tasks/task.json").write_text(json.dumps({"id": "t1", "accession": "B"}))
    assert not build(tmp_path, reviews)["entries"]


def test_existing_adviser_and_template_exclusions_apply_before_aggregation(tmp_path):
    reviewed(tmp_path)
    for path in (tmp_path / "edgar/B/ex99c").glob("*.json"):
        data = json.loads(path.read_text())
        data.update(design_series="my-series", design_issue="2025-Q3")
        path.write_text(json.dumps(data))
    p = tmp_path / "edgar/A/ex99c/img000.json"
    p.write_text(json.dumps(dict(json.loads(p.read_text()), bank="Evercore and Unapproved Advisor")))
    reviews = [dict(r, decision="include", book_date="2026-10-01") for r in library.review_candidates(tmp_path)]
    assert {r["accession"] for r in reviews} == {"B", "C"}
    assert not build(tmp_path, reviews, design_starts={"my-series": "2026-Q1"})["entries"]


def test_excluded_evidence_is_not_required_for_fresh_build(tmp_path):
    rows = [r for r in reviewed(tmp_path) if r["accession"] != "A"]
    (tmp_path / "edgar/A/ex99c/img001.jpg").rename(tmp_path / "quarantined.jpg")
    assert build(tmp_path, rows)["entries"][0]["slides"] == 6


def test_ambiguous_identity_fails_closed(tmp_path):
    rows = reviewed(tmp_path)
    rows[-1]["image"] = ["img002.jpg"]
    with pytest.raises(ValueError):
        build(tmp_path, rows)


def test_cli_review_copy_and_scoped_build(tmp_path):
    reviewed(tmp_path)
    path = tmp_path / "local/reviews.jsonl"
    generate = ["library", "review", "--root", str(tmp_path), "--out", str(path)]
    cli.main(generate)
    records = list(map(json.loads, path.read_text().splitlines()))
    assert len(records) == 9 and all(r["decision"] == "pending" for r in records)
    decisions = "\n".join(json.dumps(dict(r, decision="include", book_date="2026-07")) for r in records)
    path.write_text(decisions)
    with pytest.raises(SystemExit):
        cli.main(generate)
    assert path.read_text() == decisions
    out = tmp_path / "fresh.json"
    args = ["library", "build", "--root", str(tmp_path), "--reviews", str(path),
            "--since", "2026-07-01", "--as-of", "2026-10-28", "--out"]
    cli.main(args + [str(out)])
    lib = json.loads(out.read_text())
    assert lib["reviewed"] == {"since": "2026-07-01", "as_of": "2026-10-28"}
    assert lib["entries"][0]["slides"] == 6
    assert "sha256" not in out.read_text() and "accession" not in out.read_text()
    with pytest.raises(SystemExit):
        cli.main(args + [str(path)])
    assert path.read_text() == decisions


@pytest.mark.parametrize("options", [["--since", "2026-06-01"], ["--reviews", "missing.jsonl"],
                                     ["--as-of", "2026-06-01"], ["--since", "invalid", "--reviews", "unused"]])
def test_cli_rejects_ambiguous_window(tmp_path, options):
    reviewed(tmp_path)
    with pytest.raises(SystemExit):
        cli.main(["library", "build", "--root", str(tmp_path), "--out", str(tmp_path / "bad.json"), *options])
    assert not (tmp_path / "bad.json").exists()


def test_joint_filing_has_one_decision_and_all_filers_are_bound(tmp_path):
    reviewed(tmp_path)
    manifest = tmp_path / "edgar/manifest.jsonl"
    raw = manifest.read_text()
    joint = dict(json.loads(raw.splitlines()[-1]), cik="D")
    manifest.write_text(raw + "\n" + json.dumps(joint))
    rows = list(library.review_candidates(tmp_path))
    assert len(rows) == 9
    assert not build(tmp_path, rows)["entries"]
    approvals = [dict(r, decision="include", book_date="2026-08") for r in rows]
    assert build(tmp_path, approvals)["entries"][0]["slides"] == 6
    manifest.write_text(raw)
    with pytest.raises(ValueError, match="changed"):
        build(tmp_path, approvals)


def test_date_removed_after_review_is_a_validation_error(tmp_path):
    rows = reviewed(tmp_path)
    manifest = tmp_path / "edgar/manifest.jsonl"
    filings = list(map(json.loads, manifest.read_text().splitlines()))
    del filings[-1]["date"]
    manifest.write_text("\n".join(map(json.dumps, filings)))
    with pytest.raises(ValueError):
        build(tmp_path, rows)


@pytest.mark.parametrize("day", ["2026-W01-1", "20260101", "2099-01-01"])
def test_cli_requires_calendar_dates_and_no_future_window(tmp_path, day):
    reviews = tmp_path / "reviews.jsonl"
    reviews.write_text("\n".join(map(json.dumps, reviewed(tmp_path))))
    with pytest.raises(SystemExit):
        cli.main(["library", "build", "--root", str(tmp_path), "--out", str(tmp_path / "lib.json"),
                  "--reviews", str(reviews), "--since", "2025-01-01", "--as-of", day])


def test_reviewed_output_never_overwrites_a_source_or_previous_build(tmp_path):
    reviews = tmp_path / "reviews.jsonl"
    reviews.write_text("\n".join(map(json.dumps, reviewed(tmp_path))))
    for path in [tmp_path / "edgar/manifest.jsonl", reviews, tmp_path / "edgar/C/ex99c/img001.jpg"]:
        before = path.read_bytes()
        with pytest.raises((ValueError, FileExistsError)):
            library.build_library(tmp_path, None, path, reviews=reviews, since=date(2026, 1, 1))
        assert path.read_bytes() == before
