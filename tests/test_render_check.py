from pathlib import Path

import pytest

from firm_memory import render_check


def word(x, value="secret", y=20):
    return f'<word xMin="{x}" xMax="{x+20}" yMin="{y}" yMax="{y+10}">{value}</word>'


@pytest.fixture
def check(monkeypatch):
    def run(*pages, fonts=(), face="AAAAAA+HelveticaNeue-Bold", count=None, pixels=None):
        xml = "".join(f'<page width="100" height="100">{p}</page>' for p in pages)
        data = {"pdftotext": f"<doc>{xml}</doc>".encode(),
                "pdffonts": f"name  type\n----  ----\n{face}  TrueType".encode(),
                "pdftoppm": b"".join(b"P5\n2 1\n255\n" + (pixels if pixels is not None else
                              b"\x00\xff" if page else b"\xff\xff") for page in pages)}
        monkeypatch.setattr(render_check, "_run", lambda tool, *args: data[tool])
        result = render_check.check_render(Path("private.pdf"), pages=count, fonts=fonts)
        assert result["pages"] == len(pages)
        assert "secret" not in str(result) and "private" not in str(result)
        return [(i["page"], i["code"], i["severity"]) for i in result["issues"]]
    return run


def test_ticks_collide_but_not_adjacent_lines_or_exact_repaint(check):
    assert check(word(10) + word(31) + word(10, y=29) + word(10), fonts=("Helvetica Neue",)) == []
    ticks = "".join(word(5+i*4, f"12:{i*5:02}") for i in range(5))
    assert check(word(10), ticks) == [(2, "text_overlap", "error")]
    assert check(word(10) + word(10, "different")) == [(1, "text_overlap", "review")]


def test_partial_box_contact_is_review_only_even_in_a_chain(check):
    words = word(5, "a") + word(15, "b", 24.1) + word(25, "c", 29.1)
    assert check(words) == [(1, "partial_text_overlap", "review")]
    assert check(word(5) + word(15, "b", 25.1)) == []
    assert check(word(5) + word(18, "b", 24.1)) == []


def test_light_contact_does_not_complete_a_severe_cluster(check):
    pair = word(5, "a") + word(14, "b")
    assert check(pair + word(23, "c", 25)) == [(1, "text_overlap", "review")]
    assert check(pair + word(23, "c", 23)) == [(1, "text_overlap", "error")]


def test_illegal_pdf_control_keeps_geometry_on_other_pages(check):
    assert check(word(3, "secret\x07\x0b"), word(89)) == [
        (None, "text_controls", "review"), (2, "text_overflow", "error")]
    assert check(word(3, "secret\t\n\r")) == []


def test_font_aliases_and_substitutions(check):
    assert not check(word(10), face="Arial-BoldMT", fonts=("Arial",))
    assert check(word(10), fonts=("Helvetica",)) == [(None, "missing_font", "error")]
    assert check(word(10), face="LinuxLibertineG", fonts=("Helvetica Neue",)) == [
        (None, "missing_font", "error")]


def test_blank_overflow_and_unreadable_image(check):
    assert set(check("", word(88), count=3)) == {
        (None, "page_count", "error"), (1, "blank_page", "error"), (2, "text_overflow", "error")}
    assert check("", pixels=b"\x00\xff") == [(1, "no_native_text", "review")]


def test_unavailable_tool_is_explicit(monkeypatch):
    monkeypatch.setenv("PATH", "")
    result = render_check.check_render(Path("private.pdf"))
    assert result == {"pages": None, "issues": [
        {"page": None, "code": "text_check_unavailable", "severity": "review"}]}


def test_individual_tools_unavailable(monkeypatch):
    def run(tool, *args):
        if tool == "pdftotext":
            return b'<doc><page width="120" height="80"/></doc>'
        raise FileNotFoundError("private")
    monkeypatch.setattr(render_check, "_run", run)
    result = render_check.check_render(Path("private.pdf"), fonts=("Arial",))
    assert result["issues"] == [
        {"page": 1, "code": "blank_check_unavailable", "severity": "review"},
        {"page": None, "code": "font_check_unavailable", "severity": "review"}]


def test_common_postscript_suffixes_do_not_change_family(check):
    assert not check(word(10), face="TimesNewRomanPSMT", fonts=("Times New Roman",))
    assert not check(word(10), face="HelveticaNeueLTStd-Bd", fonts=("Helvetica Neue LT Std",))
    assert check(word(10), face="ArialNarrow-Bold", fonts=("Arial",))
    assert not check(word(10), face="WorkSansRoman-Bold", fonts=("Work Sans",))
    assert check(word(10), face="TimesNewRomanPSMT", fonts=("Times New",))


def test_repaint_and_disconnected_pairs_are_review_only(check):
    # Parallel text layers, including one token whose extraction differs.
    layers = "".join(word(x, v) + word(x + 1, v, 21.37)
                     for x, v in [(5, "alpha"), (35, "beta"), (65, "gamma")])
    assert check(layers + word(5, "1", 60) + word(6, "11", 61)) == [
        (1, "text_overlap", "review")]
    assert check(word(5, "a") + word(6, "b") + word(50, "c") + word(52, "d")) == [
        (1, "text_overlap", "review")]
    assert check(word(5, "a") + word(6, "b") + word(7, "a")) == [(1, "text_overlap", "review")]


@pytest.mark.parametrize("x", ["nan", "inf", "-inf", "32", "31", "oops"])
def test_unusable_geometry_is_not_a_pass(check, x):
    assert check(word(11).replace('xMin="11"', f'xMin="{x}"')) == [
        (1, "geometry_unavailable", "review")]


def test_pathological_density_is_explicit(check):
    assert check("".join(word(5, str(i)) for i in range(5000))) == [
        (1, "geometry_limit", "review")]


def test_collision_budget_keeps_confirmed_error(check):
    assert set(check("".join(word(5, str(i)) for i in range(1200)))) == {
        (1, "geometry_limit", "review"), (1, "text_overlap", "error")}


@pytest.mark.parametrize("angle, severity", [(0, "error"), (90, "review"), (270, "review")])
def test_rotated_page_coordinates(monkeypatch, angle, severity):
    def run(tool, *args):
        if tool == "pdftoppm":
            return b"P5\n2 1\n255\n\x00\xff"
        if tool == "pdfinfo":
            return f"Page    1 rot:  {angle}\n".encode()
        return f'<doc><page width="500" height="300">{word(210, y=350)}</page></doc>'.encode()
    monkeypatch.setattr(render_check, "_run", run)
    result = render_check.check_render(Path("private.pdf"))
    assert result["issues"] == [
        {"page": 1, "code": "text_overflow", "severity": severity, "count": 1}]


def test_blank_with_extractable_words(check):
    assert check(word(5), pixels=b"\xff\xff") == [(1, "blank_page", "error")]
    assert check(word(5), pixels=b"\xff") == [(1, "blank_check_unavailable", "review")]


def test_mixed_size_binary_stream(monkeypatch):
    calls = []

    def run(tool, *args):
        calls.append(tool)
        if tool == "pdftoppm":
            return b"P5\n3 1\n255\n\nP5P5\n2 2\n255\n\xff\xff\xff\xffP5\n1 2\n255\n\x01\x02"
        page = f'<page width="100" height="100">{word(5)}</page>'
        return f"<doc>{page * 3}</doc>".encode()

    monkeypatch.setattr(render_check, "_run", run)
    result = render_check.check_render(Path("private.pdf"))
    assert result["issues"] == [{"page": 2, "code": "blank_page", "severity": "error"}]
    assert calls.count("pdftoppm") == 1


def test_failed_batch_is_reviewed_without_losing_other_pages(monkeypatch):
    def run(tool, *args):
        if tool == "pdftoppm":
            if args[args.index("-f") + 1] == "129":
                raise FileNotFoundError
            assert args[args.index("-l") + 1] == "128"
            return b"P5\n2 1\n255\n\x00\xff" * 128
        page = f'<page width="100" height="100">{word(5)}</page>'
        return f"<doc>{page * 129}</doc>".encode()

    monkeypatch.setattr(render_check, "_run", run)
    result = render_check.check_render(Path("private.pdf"))
    assert result["issues"] == [
        {"page": 129, "code": "blank_check_unavailable", "severity": "review"}]
