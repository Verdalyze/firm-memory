import pytest

from firm_memory import cli, growth, landscape


@pytest.mark.parametrize("start,end,rate,status", [
    ("$1.3", "$2.0", "+27%", "rounding possible"),
    ("$1.30", "$2.00", "+27%", "conflict"),
    ("$5,848", "$4,920", "(8.3%)", "consistent"),
    ("$5,848", "$4,920", "8.3%", "conflict"),
    ("100", "121", "10%", "consistent"),
    ("100", "121", "10.4%", "rounding possible"),
    ("100", "121", "11%", "rounding possible"),
])
def test_printed_precision(start,end,rate,status):
    assert growth.compare(start,end,rate,2) == status


@pytest.mark.parametrize("args", [
    ("1","2","4%",0), ("1","2","4%",51), ("0","2","4%",2),
    ("$1","€2","4%",2), ("1,23","2","4%",2), ("1","2","4",2),
    ("1","2","(-4%)",2), ("1","2","-101%",2), ("1","2","nan%",2),
])
def test_ambiguous_or_invalid(args):
    with pytest.raises(ValueError):
        growth.compare(*args)


def test_check_written_table(tmp_path,capsys):
    source = tmp_path/'test.csv'
    out = tmp_path/'demo.pptx'
    source.write_text("name,group,source,2023A,2025A,Growth\nSecret,A,Q,100,121,10%\nTwo,B,Q,100,121,8%\n")
    landscape.build(source,out,"Growth")
    with pytest.raises(SystemExit) as error:
        cli.main(["check-growth",str(out),"--start","2023A","--end","2025A","--rate","Growth"])
    assert error.value.code == 1
    text = capsys.readouterr().out
    assert "Secret" not in text and "row 1 consistent" in text and "row 2 conflict" in text


@pytest.mark.parametrize("a,b", [("H1 2025","2026"),("2025","2024"),("2025","2025E"),("FY25","FY26")])
def test_no_guessing_periods(a,b):
    with pytest.raises(ValueError):
        growth.years(a,b)
