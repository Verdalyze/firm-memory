import pytest

from scripts.subtitle_recovery import choose, diagnostic, lost_word, normalize_tracking

TRACKING = "C O N F I D E N T I A L"


def test_normalization_is_narrow_and_once_only():
    def fix(text, style="jp-morgan", width=1600):
        return normalize_tracking(text, style, width)
    assert fix("Title\n  " + TRACKING + " \n") == "Title\nCONFIDENTIAL\n"
    assert fix(TRACKING + "\n" + TRACKING) == "CONFIDENTIAL\n" + TRACKING
    for text in (TRACKING[:-2], TRACKING + " extra", "body " + TRACKING, "C  " + TRACKING[2:]):
        assert fix(text) == text
    assert fix(TRACKING, width=1056) == TRACKING
    assert fix(TRACKING, style="citi") == TRACKING


def test_missing_letter_word_and_joined_digits_still_fail():
    expected = "CONFIDENTIAL Annual sales 1.3 2.5"
    def run(text):
        return diagnostic(expected, text, "Annual sales", "jp-morgan", 1600)
    clean = run(TRACKING + "\nAnnual sales 1.3 2.5")
    assert clean["raw"] == ["missing"] and clean["normalized"] == []
    assert clean["control"] == "caught"
    assert "missing" in run(TRACKING[:-2] + "\nAnnual sales 1.3 2.5")["normalized"]
    assert "subtitle" in run(TRACKING + "\nAnnual 1.3 2.5")["normalized"]
    assert "joined" in run(TRACKING + "\nAnnual sales 1.32.5")["normalized"]
    assert lost_word("Cash cash paid", "Cash cash") == " cash paid"
    assert lost_word("Cash", "") is None


def test_geometry_priority_and_required_baseline():
    options = dict(repeat="fit", third="clear", layout="clear", both="clear")
    assert choose(options) == "layout"
    options["layout"] = "collision"
    assert choose(options) == "third"
    options["third"] = "fit"
    assert choose(options) == "both"
    options["both"] = "fit"
    assert choose(options) is None
    with pytest.raises(ValueError):
        choose(options | {"repeat": "clear"})
    with pytest.raises(ValueError):
        choose({})


@pytest.mark.parametrize("problem", ["stale", "missing", "multipage", "empty"])
def test_no_success_on_incomplete_or_stale_export(tmp_path, monkeypatch, problem):
    from scripts import subtitle_recovery as r

    exports = tmp_path / "exports"
    exports.mkdir()
    dest = exports / "case.pdf"
    if problem == "stale":
        dest.touch()

    def convert(*args, **kwargs):
        assert problem != "stale"
        if problem != "missing":
            dest.touch()

    def examine(cmd, **kwargs):
        if not cmd[1].exists():
            raise FileNotFoundError
        if cmd[0] == "pdfinfo":
            return b"Pages: 2\n" if problem == "multipage" else b"Pages: 1\n"
        return b" \n"

    monkeypatch.setattr(r.subprocess, "run", convert)
    monkeypatch.setattr(r.subprocess, "check_output", examine)
    row = {"case": "case"}
    with pytest.raises((ValueError, FileNotFoundError)):
        r.export([row], tmp_path, tmp_path)
    assert "raw" not in row


def test_word_loss_prefers_contiguous_subtitle():
    assert lost_word("Cash\nCash paid", "Cash paid") == "Cash\n paid"


def test_reject_malformed_checkpoints():
    from scripts.subtitle_recovery import check_arm

    check_arm({"flags": ["fit"], "reason": "overflow"})
    check_arm({"flags": ["missing", "collision"], "hits": 1, "reused": True})
    for arm in ({"flags": []}, {"flags": ["fit"]}, {"flags": ["fit", "missing"], "reason": "error"},
                {"flags": ["collision"], "hits": 0}, {"flags": ["missing"], "hits": 1}):
        with pytest.raises(ValueError):
            check_arm(arm)
