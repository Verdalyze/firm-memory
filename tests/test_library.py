import json
import re

import pytest

from firm_memory import library
from test_pack import make_corpus

PACK = """# Pack
## 3. Recipes
### 3.1 Football field
Bars of ranges.
1. Rule one
### 3.2 Process timeline
Dates.
## 4. Other
"""


def corpus(tmp_path, n=3):
    s = lambda typ: (typ, True, True, "a b c", ["bar"])
    ds = [{"acc": f"A{i}", "cik": str(i), "bank": b, "slides": [s("Football Field")] * 2 + [s("Rare")]}
          for i, b in enumerate(["Moelis", "Evercore", "Moelis"][:n], 1)]
    make_corpus(tmp_path, ds)
    return ds


def test_entries_threshold_and_fields(tmp_path):
    corpus(tmp_path)
    lib = library.build_library(tmp_path, None, tmp_path / "lib.json")
    assert [e["id"] for e in lib["entries"]] == ["football-field"]  # Rare: 3 slides
    e = lib["entries"][0]
    assert e["slides"] == 6 and e["banks"] == 2 and e["chart_types"] == ["bar"]
    assert e["footnote_share"] == 1 and e["median_words"] == 3 and e["source"] == "public board books"
    assert json.loads((tmp_path / "lib.json").read_text()) == lib


def test_test_deals_excluded(tmp_path):
    corpus(tmp_path)
    (tmp_path / "bench/tasks").mkdir(parents=True)
    (tmp_path / "bench/tasks/t1.json").write_text(json.dumps({"id": "t1", "accession": "A2"}))
    assert library.build_library(tmp_path, None, tmp_path / "l.json")["entries"] == []  # only Moelis left


def test_bank_names_scrubbed_from_layouts(tmp_path):
    corpus(tmp_path)
    for p in tmp_path.glob("edgar/A*/ex99c/*.json"):
        d = json.loads(p.read_text())
        d["layout"] = "Moelis logo top right\nBar chart left"
        p.write_text(json.dumps(d))
    e = library.build_library(tmp_path, None, tmp_path / "l.json")["entries"][0]
    assert e["layouts"] == ["Bar chart left"]


def test_recipe_matched(tmp_path):
    assert library.recipe_for(PACK, "football field").startswith("### 3.1 Football field")
    assert "Rule one" in library.recipe_for(PACK, "Football field")
    assert "Dates" not in library.recipe_for(PACK, "football field")
    assert library.recipe_for(PACK, "dcf") is None
    assert library.slug("Football Field / DCF") == "football-field-dcf"
    corpus(tmp_path)
    (tmp_path / "p.md").write_text(PACK)
    assert "Bars" in library.build_library(tmp_path, tmp_path / "p.md", tmp_path / "l.json")["entries"][0]["recipe"]


@pytest.mark.parametrize("name", ["Morgan\nStanley", "J.P.\nMorgan", "Bank of\nAmerica"])
def test_split_bank_names_never_survive(tmp_path, name):
    corpus(tmp_path)
    for p in tmp_path.glob("edgar/A*/ex99c/*.json"):
        d = json.loads(p.read_text())
        d["layout"] = f"Advised by {name}\nBar chart left"
        p.write_text(json.dumps(d))
    (tmp_path / "p.md").write_text(PACK.replace("Bars of ranges.", f"Bars per {name} ranges.\nKeep."))
    lib = library.build_library(tmp_path, tmp_path / "p.md", tmp_path / "l.json")
    e = lib["entries"][0]
    flat = re.sub(r"\s+", " ", " ".join([*e["layouts"], e["recipe"]]))
    assert not re.search(r"Morgan|Bank of America", flat) and "Bar chart left" in e["layouts"]


def test_recipe_match_is_exact_or_whole_word():
    assert library.recipe_for(PACK, "football field detail") is None
    assert library.recipe_for(PACK, "foot") is None and library.recipe_for(PACK, "a") is None
    assert library.recipe_for("### 1.1 Football field detail\nFD\n", "football field").startswith("### 1.1 Football field detail")
    got = library.recipe_for("### 1.1 Football field\nX\n### 1.2 Football field detail\nFD\n", "Football Field")
    assert "FD" not in got


@pytest.mark.parametrize("last,expected", [
    ("2026-01-02", ["A2-0", "A3-0", "A1-0"]),
    ("2027-03-20", ["A2-0", "A1-0", "A2-1"]),
    (None, ["A2-0", "A1-0", "A2-1"]),
    ("broken", ["A2-0", "A1-0", "A2-1"]),
])
def test_layout_vintage_only(tmp_path, last, expected):
    from datetime import date

    corpus(tmp_path)
    manifest = tmp_path / "edgar/manifest.jsonl"
    rows = list(map(json.loads, manifest.read_text().splitlines()))
    for row, day in zip(rows, ["2026-01-01", "2026-02-01", last], strict=True):
        row["date"] = day
        for j in range(2):
            p = manifest.parent / row["accession"] / "ex99c" / f"img{j:03d}.json"
            d = json.loads(p.read_text())
            d["layout"] = f"{row['accession']}-{j}"
            p.write_text(json.dumps(d))
    manifest.write_text("\n".join(map(json.dumps, rows)))
    new = library.build_library(tmp_path, None, tmp_path / "new.json", as_of=date(2026, 2, 1))
    old = library.build_library(tmp_path, None, tmp_path / "old.json", recent_layouts=False)
    assert new["entries"][0].pop("layouts") == expected
    assert old["entries"][0].pop("layouts") == ["A1-0", "A1-1", "A2-0"]
    assert new == old


def test_old_template_and_future_issue_cannot_refill_layouts(tmp_path):
    from datetime import date

    corpus(tmp_path)
    manifest = tmp_path / "edgar/manifest.jsonl"
    rows = list(map(json.loads, manifest.read_text().splitlines()))
    for row, issue in zip(rows, ["2024-Q4", "2025-Q1", "2027-Q1"], strict=True):
        row["date"] = issue[:4]+"-03-31"
        for p in (manifest.parent / row["accession"] / "ex99c").glob("*.json"):
            d = json.loads(p.read_text())
            d.update(layout=row["accession"], design_series="series", design_issue=issue)
            p.write_text(json.dumps(d))
    manifest.write_text("\n".join(map(json.dumps,rows)))
    entry = library.build_library(tmp_path, None, tmp_path/"current.json", as_of=date(2026,12,22),
                                  design_starts={"series":"2025-Q1"})["entries"][0]
    assert entry["layouts"] == ["A2"]
    assert entry["slides"] == 6


@pytest.mark.parametrize("series,prior,first", [
    ("hl-cyber-dashboard", "2024-Q4", "2025-Q1"),
    ("lincoln-chemicals-valuation", "2024-Q3", "2024-Q4"),
    ("db-fixed-income-ratings-liquidity", "2024-Q2", "2024-Q3"),
    ("bip-investor-day-interior", "2024-Q3", "2025-Q3"),
])
def test_template_boundary_uses_issue_even_when_uploaded_later(series, prior, first):
    from datetime import date

    group = [({"date": "2026-11-15", "cik": "1"},
              {"layout": str(issue), "design_series": series, "design_issue": issue})
             for issue in [prior, first, None, "2027-Q3"]]
    group.append(({"date": "2024-02-12", "cik": "2"}, {"layout": "unrelated"}))
    assert library._recent_layouts(group, ["Bank"], date(2026, 12, 22), library.DESIGN_STARTS) == [first, "unrelated"]
