import pytest

from scripts import subtitle_endurance as run


def test_joined_prices_and_missing_subtitle():
    assert run.screen("5.88 6.05", "5.886.05", "Forecast") == ["joined", "missing", "subtitle"]
    assert run.screen("5.88 6.05", "Forecast 5.88 6.05", "Forecast") == []
    assert run.screen("12.5 12.5", "12.5", "") == ["missing"]


def test_resume_rejects_changed_protocol_and_corrupt_record(tmp_path):
    run.bind(tmp_path, "abc")
    run.bind(tmp_path, "abc")
    with pytest.raises(ValueError):
        run.bind(tmp_path, "changed")
    with pytest.raises(ValueError):
        run.validate({"case": "other", "digest": "abc"}, "expected", "abc")


def test_pair_count_and_seed_order():
    cases = list(run.jobs(2, 5))
    assert len(cases) == len(set(cases)) == 72
    assert len(list(run.jobs(512, 5))) == 8232
