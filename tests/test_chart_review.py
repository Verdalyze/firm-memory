import os
import subprocess
import sys

import pytest

from firm_memory.chart_review import capture_review, check_review
from test_chart_range import _book


@pytest.fixture
def args(tmp_path):
    return dict(receipt=tmp_path/"review", path=_book(tmp_path), sheet="Inputs",
                address="B2:C3", units="fraction", timing="snapshot", as_of="2026-08-10")


def test_review_is_private_and_immutable(args, tmp_path):
    capture_review(**args)
    receipt = args["receipt"]
    raw = receipt.read_text()
    assert all(value not in raw for value in ("data.xlsx", "Sales", "0.75", "Inputs", "2026-08-10"))
    if os.name == "posix":
        assert not receipt.stat().st_mode & 0o077
    _book(tmp_path, prior='<row r="1"><c r="Z1"><v>0.1</v></c></row>')
    assert check_review(**args)[1] == ["2025", "0.75"]
    _book(tmp_path, value='<c r="C3"><v>0.74</v></c>')
    with pytest.raises(ValueError):
        check_review(**args)
    with pytest.raises(FileExistsError):
        capture_review(**args)
    assert receipt.read_text() == raw


@pytest.mark.parametrize("change", [dict(sheet="Other"), dict(address="B2:B3"), dict(units="number"),
                                    dict(timing="effective"), dict(as_of="2026-08-11")])
def test_review_binds_context(args, change):
    capture_review(**args)
    with pytest.raises(ValueError):
        check_review(**{**args, **change})


def test_rejects_same_values_in_another_book(args, tmp_path):
    capture_review(**args)
    copy = tmp_path/"copy.xlsx"
    copy.write_bytes(args["path"].read_bytes())
    with pytest.raises(ValueError):
        check_review(**{**args, "path": copy})


@pytest.mark.parametrize("change", [dict(units="percent"), dict(timing="unknown"),
                                    dict(as_of="2026-02-30"), dict(as_of="20260810")])
def test_bad_context_rejected_before_capture(args, change):
    with pytest.raises(ValueError):
        capture_review(**{**args, **change})
    assert not args["receipt"].exists()


def test_receipt_across_processes(args):
    def invoke(action):
        return subprocess.run([sys.executable, "-m", "firm_memory.chart_review", action, args["path"],
                               "--review", args["receipt"], "--sheet", "Inputs", "--range", "B2:C3",
                               "--units", "fraction", "--timing", "snapshot", "--as-of", "2026-08-10"],
                              text=True, capture_output=True)
    assert invoke("capture").returncode == 0
    assert invoke("check").returncode == 0
    args["receipt"].write_text("bad receipt")
    result = invoke("check")
    assert result.returncode != 0 and "data.xlsx" not in result.stderr
