import csv
import json
from hashlib import sha256

import pytest

from scripts.design_vintage import load_panel, score, select, summarize, trial


def row(issue, face="A", **kwargs):
    return dict(publisher="Firm", series="Earnings", issue=issue, kind="deck", exposure="unseen",
                sha256=sha256(issue.encode()).hexdigest(), signals=[{face: 1}] * 4) | kwargs


def test_forecast_does_not_see_target_pixels_or_other_sources():
    earlier = [row("2024Q1"), row("2024Q2"), row("2024Q3"), row("2025Q4", "B")]
    target = row("2026Q2", "B")
    data = earlier + [target, row("2026Q3", "C"), row("2026Q1", "C", series="Press"),
                      row("2026Q1", "C", publisher="Other"), row("2026Q1", "C", kind="excel")]
    outputs = trial(data, target)
    assert outputs["all"]["score"] == 0 and outputs["older"]["score"] == 0
    assert outputs["q4"]["score"] == 100 and outputs["q2"]["score"] == 100
    assert outputs["q1"]["score"] == 0 and outputs["q1"]["prediction"] is None
    assert outputs["latest"]["prediction"] == "2025Q4"
    assert outputs["q4"] == trial([earlier[-1]], target)["q4"]
    assert outputs == trial(data[::-1], target)
    assert outputs["random"]["score"] == trial(data, target)["random"]["score"]
    assert trial(data, row("2026Q2"))["q4"]["prediction"] == outputs["q4"]["prediction"]


def test_empty_history_failed_targets_and_ties():
    target = row("2026Q1", signals=None)
    assert trial([], target)["all"]["prediction"] is None
    result = trial([row("2025Q1"), row("2025Q4", "B"), row("2025Q3", signals=None)], target)
    assert result["all"]["prediction"] == "2025Q4" and result["q4"]["score"] == 0
    assert select([row("2025Q2"), row("2025Q4", "B")])["issue"] == "2025Q4"


def test_intersection_and_publisher_weighting():
    assert score([{"a": 1.0}] * 4, [{"a": 1.0}] * 3 + [{"b": 1}]) == 75
    assert score([{"a": 1.0}] * 4, [{"a": .2, "b": .8}] * 4) == pytest.approx(20)
    p = [row("2026Q1", publisher="A", series=s) for s in ["1", "2", "3"]]
    p += [row("2026Q2", publisher="A", series="1"), row("2026Q2", publisher="B", series="4")]
    for r, value in zip(p, [0, 0, 0, 60, 100]):
        r["arms"] = {"q4": {"score": value}, "all": {"score": 0}}
    stats = summarize(p, "q4")
    assert stats["gain"] == 55  # A has (30 + 0 + 0) / 3 = 10, B has 100.
    assert stats["loo"] == [10, 100]


def test_panel_integrity(tmp_path):
    p = tmp_path / "sources.csv"
    doc = tmp_path / "document.pdf"
    doc.write_bytes(b"sample")
    entry = row("2026Q1", sha256=sha256(doc.read_bytes()).hexdigest())
    del entry["signals"]
    paths = tmp_path / "paths.json"
    paths.write_text(json.dumps({entry["sha256"]: doc.name}))

    def write(items):
        with p.open("w") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(entry))
            writer.writeheader()
            writer.writerows(items)
        return sha256(p.read_bytes()).hexdigest()

    digest = write([entry])
    assert len(load_panel(p, paths, digest)) == 1
    bad = write([entry, entry])
    with pytest.raises(ValueError, match="manifest"):
        load_panel(p, paths, digest)
    with pytest.raises(ValueError, match="duplicate"):
        load_panel(p, paths, bad)
    write([entry])
    doc.write_bytes(b"replaced")
    with pytest.raises(ValueError, match="source"):
        load_panel(p, paths, digest)


def test_machine_roundoff_cannot_break_an_exact_two_prior_tie():
    from collections import Counter
    from scripts.design_signals import book_profile

    a = row("2024Q2", "other")
    b = row("2025Q1", signals=book_profile([[Counter(a=1, b=6, c=15)] * 4])[0])
    assert select([a, b]) is b
    assert select([b, a]) is b


def test_never_checks_target_or_future_profile_in_candidate_filter():
    class Unavailable:
        def __bool__(self):
            raise AssertionError("future profile accessed")

    earlier = row("2025Q4")
    target = row("2026Q1")
    assert trial([earlier, row("2026Q2", signals=Unavailable())], target)["all"]["score"] == 100
