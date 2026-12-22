import pytest
from test_pack import make_corpus

from firm_memory import library, pack
from firm_memory.reference_firms import FIRMS, identify


def test_cap_and_aliases():
    assert len(FIRMS) == 30
    assert all(identify(name) == {name} for name in FIRMS)
    assert identify("Goldman Sachs & Co., J.P.Morgan") == {"Goldman Sachs", "JPMorgan"}
    assert identify("BofA Securities / Bank of America") == {"BofA Securities"}
    assert identify("Center View Partners; Moelis & Company LLC") == {
        "Centerview Partners",
        "Moelis",
    }
    assert identify("Rothschild & Co") == {"Rothschild & Co"}
    assert identify("Keefe, Bruyette & Woods") == {"Stifel / KBW"}


@pytest.mark.parametrize(
    "label",
    [
        None,
        "",
        "Goldman Sachs / Other",
        "Morgan Stanley Partners XYZ",
        "Kroll",
        "CIBC",
        "Centerview Partners and TD Cowen",
    ],
)
def test_exclude_unknown_and_mixed_labels(label):
    assert identify(label) == set()


def test_references_only_filter_design_inputs(tmp_path):
    slide = ("Trading comps", False, True, "data", ["bar"])
    names = ["Goldman Sachs", "Morgan Stanley", "Kroll", None, "Citi / CIBC"]
    make_corpus(
        tmp_path,
        [
            {"acc": f"A{i}", "cik": str(i), "bank": b, "slides": [slide] * 3}
            for i, b in enumerate(names)
        ],
    )
    assert len(pack.train_slides(tmp_path, set())) == 15
    out = library.build_library(tmp_path, None, tmp_path / "out.json")
    assert out["entries"][0]["slides"] == 6
    assert out["entries"][0]["banks"] == 2
    assert len(pack.design_slides(tmp_path, set())) == 6
    assert len(pack.design_slides(tmp_path, {"0"})) == 3
    assert (
        library.build_library(tmp_path, None, tmp_path / "full.json", curated=False)[
            "entries"
        ][0]["slides"]
        == 15
    )


def test_public_layout_keeps_geometry_when_it_mentions_an_adviser():
    raw = "The Morgan\nStanley wordmark sits above two aligned columns and a thin rule."
    assert (
        library._layout(raw, ["Morgan Stanley"])
        == "The adviser wordmark sits above two aligned columns and a thin rule."
    )


def test_pack_uses_approved_pages_and_canonical_counts(tmp_path):
    import json

    names = ["Moelis", "Moelis & Company LLC", "Goldman Sachs", "Kroll"]
    make_corpus(
        tmp_path,
        [
            {
                "acc": f"A{i}",
                "cik": str(i),
                "bank": b,
                "slides": [("DCF", False, True, f"source-{i}", ["bar"])],
            }
            for i, b in enumerate(names)
        ],
    )

    def fake(prompt, cwd):
        assert "source-3" not in prompt
        return "\n".join(f"Rule {i}" for i in range(45))

    path = pack.build_pack(tmp_path, "check", ask=fake)
    info = json.loads(path.with_suffix(".json").read_text())
    assert info["banks_count"] == 2
    assert info["train_accessions"] == ["A0", "A1", "A2"]
    assert info["reference_firms"] == sorted(FIRMS)


def test_legacy_pack_recipes_require_explicit_replay(tmp_path):
    make_corpus(tmp_path, [{"acc": "A1", "cik": "1", "bank": "Moelis", "slides": []}])
    pack_md = tmp_path / "old.md"
    pack_md.write_text("# Earlier research")
    pack_md.with_suffix(".json").write_text('{"train_accessions": ["A1"]}')
    with pytest.raises(ValueError, match="reference"):
        library.build_library(tmp_path, pack_md, tmp_path / "out.json")
    assert (
        library.build_library(tmp_path, pack_md, tmp_path / "out.json", curated=False)[
            "pack"
        ]
        == "old.md"
    )


def test_partial_page_credit_cannot_hide_outside_coadviser(tmp_path):
    import json

    slide = ("Trading comps", False, True, "data", ["bar"])
    make_corpus(
        tmp_path,
        [
            {
                "acc": "A",
                "cik": "1",
                "bank": "Centerview Partners",
                "slides": [slide] * 4,
            },
            {"acc": "B", "cik": "2", "bank": "Moelis", "slides": [slide] * 4},
        ],
    )
    path = tmp_path / "edgar/A/ex99c/img003.json"
    data = json.loads(path.read_text())
    data["bank"] = "Centerview Partners / TD Cowen"
    path.write_text(json.dumps(data))
    assert len(pack.design_slides(tmp_path, set())) == 4
    assert library.build_library(tmp_path, None, tmp_path / "out.json")["entries"] == []
