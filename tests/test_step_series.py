import xml.etree.ElementTree as ET
from zipfile import ZipFile

import pytest

from firm_memory.collide import collisions
from firm_memory.step_series import render_series


ROWS = [["Date", "North", "South"], ["2025-01-01", "0.75", "0.68"],
        ["2025-01-02", "0.74", "0.73"], ["2025-01-05", "0.78", "0.78"]]


def chart(tmp_path, rows, units):
    out = tmp_path / "series.pptx"
    render_series(rows, units, "Consensus estimates", out)
    with ZipFile(out) as z:
        xml = z.read("ppt/slides/slide1.xml")
    assert not collisions(xml)
    return ET.fromstring(xml)


def test_native_steps_use_calendar_time_and_label_both_tied_endpoints(tmp_path):
    root = chart(tmp_path, ROWS, "fraction")
    labels = [e.text for e in root.findall(".//{*}t")]
    assert "North  75%" in labels and "South  68%" in labels
    assert "North  78%" in labels and "South  78%" in labels
    assert not root.findall(".//{*}pic")
    paths = root.findall(".//{*}path")
    assert len(paths) == 2
    points = [(int(p.get("x")), int(p.get("y"))) for p in paths[0].findall(".//{*}pt")]
    assert len(points) == 5
    assert points[1][0] == pytest.approx(points[-1][0] / 4, abs=1)
    assert points[0][1] == points[1][1] and points[1][0] == points[2][0]


@pytest.mark.parametrize("units,expected", [("usd_m", "$1,234.5"), ("number", "1234.50")])
def test_three_flat_tied_series(tmp_path, units, expected):
    rows = [["Date", "A", "B", "C"], ["2025-01-01"] + ["1234.50"] * 3,
            ["2025-05-12"] + ["1234.50"] * 3]
    root = chart(tmp_path, rows, units)
    assert sum(e.text == "C  " + expected for e in root.findall(".//{*}t")) == 2


@pytest.mark.parametrize("row", [["2025-01-02", "1", "2"], ["2024-01-01", "1", "2"],
                                 ["2025-02-30", "1", "2"], ["2025-02-01", "", "1"],
                                 ["2025-02-01", "NaN", "2"], ["2025-02-01", "1"]])
def test_bad_rows_fail_before_writing(tmp_path, row):
    out = tmp_path / "invalid.pptx"
    with pytest.raises(ValueError):
        render_series(ROWS[:3] + [row], "number", "Forecast", out)
    assert not out.exists()


def test_scientific_excel_numbers_are_scaled_once(tmp_path):
    rows = [["Date", "A", "B"], ["2025-01-01", "7.5E-1", "-0.005"], ["2025-02-01", "0", ".68"]]
    root = chart(tmp_path, rows, "fraction")
    labels = [e.text for e in root.findall(".//{*}t")]
    assert "A  75%" in labels and "B  -0.5%" in labels


@pytest.mark.parametrize("header", [["Date", "A", "a"], ["Date", "A", " "], ["ID", "A", "B"]])
def test_bad_headers(tmp_path, header):
    with pytest.raises(ValueError):
        render_series([header, *ROWS[1:]], "number", "Forecast", tmp_path / "out.pptx")


def test_fraction_table_samples_dates_and_computes_net_basis_points(tmp_path):
    rows = [["Date", "A", "B"], ["2025-01-01", "0.75", "0.68"],
            ["2025-01-02", "0.60", "0.61"], ["2025-04-01", "0.5600000000000001", "0.7"],
            ["2025-07-01", "0.71", "0.70125"]]
    root = chart(tmp_path, rows, "fraction")
    table = [[c.find(".//{*}t").text for c in row.findall("{*}tc")] for row in root.findall(".//{*}tr")]
    assert table == [["Series", "2025-01-01", "2025-04-01", "2025-07-01", "Net (bp)"],
                     ["A", "75%", "56%", "71%", "-400"], ["B", "68%", "70%", "70.125%", "+212.5"]]
    assert len(root.find(".//{*}path").findall(".//{*}pt")) == 7
    assert not chart(tmp_path, rows, "number").findall(".//{*}tbl")


@pytest.mark.parametrize("unit", ["fraction", "usd_m", "number"])
def test_shared_intervals_are_marked_without_moving_values(tmp_path, unit):
    data = [ROWS[0], ROWS[1], ["2025-01-02", "0.73", "0.73"], ROWS[-1]]
    root = chart(tmp_path, data, unit)
    marks = [s for s in root.findall(".//{*}cNvPr") if s.get("name") == "Shared interval"]
    assert len(marks) == 1
    assert "overlap" in "".join(root.itertext())
    assert "overlap" not in "".join(chart(tmp_path, ROWS, unit).itertext())


def test_snapshot_dates_never_imply_persistence(tmp_path):
    out = tmp_path / "snapshots.pptx"
    render_series(ROWS, "fraction", "Snapshot estimates", out, timing="snapshot")
    with ZipFile(out) as z:
        xml = z.read("ppt/slides/slide1.xml")
    root = ET.fromstring(xml)
    assert not root.findall(".//{*}path")
    assert b"Shared interval" not in xml
    assert b"2025-01-02" in xml
    assert xml.count(b'name="Observation') == 2
    assert not collisions(xml)
    with pytest.raises(ValueError):
        render_series(ROWS, "fraction", "Broker reports", out, timing="publication")
