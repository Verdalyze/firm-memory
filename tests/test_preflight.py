import hashlib
import json
import zipfile

import pytest

from firm_memory import cli, render_check
from firm_memory.office import A, P, PR, R
from firm_memory.preflight import preflight


@pytest.fixture
def pair(tmp_path, monkeypatch):
    pdf = tmp_path / "Confidential.pdf"
    pdf.write_bytes(b"%PDF-1.6\n")
    pptx = pdf.with_suffix(".pptx")
    ns = f'xmlns:a="{A[1:-1]}" xmlns:p="{P[1:-1]}" xmlns:r="{R[1:-1]}"'

    def text(value, face):
        return (f'<a:p><a:r><a:rPr><a:latin typeface="{face}"/></a:rPr>'
                f'<a:t>{value}</a:t></a:r></a:p>')

    with zipfile.ZipFile(pptx, 'w') as z:
        order = "".join(f'<p:sldId r:id="r{i}"/>' for i in [2, 3, 1])
        z.writestr('ppt/presentation.xml',
                   f'<p:presentation {ns}><p:sldIdLst>{order}</p:sldIdLst></p:presentation>')
        links = "".join(f'<Relationship Id="r{i}" Target="slides/{i}.xml" Type="p/slide"/>' for i in (1, 2, 3))
        z.writestr('ppt/_rels/presentation.xml.rels', f'<Relationships xmlns="{PR[1:-1]}">{links}</Relationships>')
        for i, word in enumerate(["Second", "Confidential", "Hidden"], 1):
            shape = f'<p:sp><p:txBody>{text(word, "Arial")}</p:txBody></p:sp>'
            hidden = ('<p:grpSp><p:nvGrpSpPr><p:cNvPr hidden="1"/></p:nvGrpSpPr>'
                      f'<p:sp><p:txBody>{text("ghost", "GhostFont")}</p:txBody></p:sp></p:grpSp>')
            values = text("−10.0%", "Arial") + text("Office", "Arial")
            table = f'<p:graphicFrame><a:tbl><a:tr><a:tc><a:txBody>{values}</a:txBody></a:tc></a:tr></a:tbl></p:graphicFrame>'
            tree = shape + hidden + (table if i == 2 else "")
            z.writestr(f'ppt/slides/{i}.xml', f'<p:sld {ns} show="{int(i != 3)}"><p:cSld>'
                       f'<p:spTree>{tree}</p:spTree></p:cSld></p:sld>')

    state = dict(lines=["Confidential -10.0% Oﬃce", "Second"], face="ABCDEF+ArialMT")

    def run(tool, *args):
        if tool == "pdffonts":
            return f'header\nrule\n{state["face"]}  TrueType\n'.encode()
        if tool == "pdftoppm":
            return b"P5\n2 1\n255\n\x00\xff" * len(state["lines"])
        assert tool == "pdftotext"
        def page(line):
            step = state.get("step", 20)
            body = "".join(f'<word xMin="{i*step}" xMax="{i*step+10}" yMin="10" yMax="20">{t}</word>'
                           for i,t in enumerate(line.split()))
            return f'<page height="60" width="120">{body}</page>'
        return ("<doc>" + "".join(map(page, state["lines"])) + "</doc>").encode()
    monkeypatch.setattr(render_check, "_run", run)
    return pdf, pptx, state


def codes(report):
    return [(i["page"], i["code"]) for i in report["issues"]]


def test_clean_pair_in_presentation_order_hidden_slide_and_group_excluded(pair):
    pdf, pptx, _ = pair
    result = preflight(pdf, pptx)
    assert result["pages"] == result["visible_slides"] == 2
    assert result["charts"] == result["checked"] == 0
    assert result["status"] == "clear" and not result["issues"]
    assert result["pdf_sha256"] == hashlib.sha256(pdf.read_bytes()).hexdigest()
    assert result["pptx_sha256"] == hashlib.sha256(pptx.read_bytes()).hexdigest()
    assert result["inferred_fonts"] == 1
    assert "Confidential" not in json.dumps(result)


@pytest.mark.parametrize("replacement", ["Confidential 10.0% Office", "Confidential -10.0 Office",
                                         "Confidential -11.0% Office", "Confidential -10.0%"])
def test_missing_signed_number_unit_or_word_merits_review(pair, replacement):
    pdf, pptx, state = pair
    state["lines"][0] = replacement
    result = preflight(pdf, pptx)
    assert codes(result) == [(1, "text_difference")]
    assert result["status"] == "review"
    assert "10.0" not in json.dumps(result)


@pytest.mark.parametrize("spacing,pdf_words,good", [
    (300, "D R A F T", True),
    (300, "DRAFT", True),
    (300, "D R A F", False),
    (300, "D R A T F", False),
    (300, "D R A F T S", False),
    (300, "A D R A F T", False),
    (0, "D R A F T", False),
    (100, "D R A F T", False),
    (300, "D R A F T 10.0%", False),
])
def test_tracked_caps_require_order_and_visible_spacing(pair, spacing, pdf_words, good):
    pdf, pptx, state = pair
    with zipfile.ZipFile(pptx) as z:
        parts = {k: z.read(k) for k in z.namelist()}
    k = "ppt/slides/2.xml"
    parts[k] = parts[k].replace(b"Confidential", b"DRAFT").replace(
        b"<a:rPr>", f'<a:rPr spc="{spacing}">'.encode(), 1)
    with zipfile.ZipFile(pptx, "w") as z:
        for path, value in parts.items():
            z.writestr(path, value)
    state["step"] = 13
    state["lines"][0] = pdf_words + (" Office" if "%" in pdf_words else " -10.0% Office")
    result = preflight(pdf, pptx)
    assert codes(result) == ([] if good else [(1, "text_difference")])
    assert "DRAFT" not in json.dumps(result)


def test_letterspacing_cannot_mix_lines_or_use_one_run_twice():
    boxes = [(i*13, 0, i*13+10, 10, char) for i, char in enumerate("DRAFT")]
    tracked = [("DRAFT", 3), ("DRAFT", 3)]
    assert list(render_check._tracked_words(boxes, tracked, {"draft": 2})) == ["draft"]
    boxes[-1] = (52, 1, 62, 11, "T")
    assert not list(render_check._tracked_words(boxes, tracked, {"draft": 2}))


def test_swapped_pages_are_localized_and_count_is_independent(pair):
    pdf, pptx, state = pair
    state["lines"].reverse()
    assert codes(preflight(pdf, pptx)) == [(1, "text_difference"), (2, "text_difference")]
    state["lines"].pop(0)
    assert (None, "page_count") in codes(preflight(pdf, pptx))
    result = preflight(pdf, pptx, pages=1)
    assert result["status"] == "failed" and (None, "slide_count") in codes(result)


def test_auto_font_is_a_warning_but_required_font_is_an_error(pair):
    pdf, pptx, state = pair
    state["face"] = "Wrong"
    report = preflight(pdf, pptx)
    assert report["status"] == "review"
    assert codes(report) == [(None, "substituted_font")]
    report = preflight(pdf, fonts=("SecretFont",))
    assert report["status"] == "failed"
    assert codes(report) == [(None, "missing_font")]
    assert "SecretFont" not in json.dumps(report)


def test_changed_during_check_is_not_clear(pair, monkeypatch):
    pdf, pptx, _ = pair
    run = render_check._run
    def change(tool, *args):
        pdf.write_bytes(b"%PDF-1.4\nchanged")
        return run(tool, *args)
    monkeypatch.setattr(render_check, "_run", change)
    result = preflight(pdf, pptx)
    assert result["status"] == "failed" and (None, "changed_input") in codes(result)


def test_missing_or_invalid_never_looks_clear(tmp_path):
    pdf = tmp_path / "Confidential.pdf"
    for content in (None, b"", b"wrong format"):
        if content is not None:
            pdf.write_bytes(content)
        result = preflight(pdf)
        assert result["status"] == "failed"
        assert "Confidential" not in json.dumps(result)


def test_raster_without_extractable_text_is_review(pair):
    pdf, _, state = pair
    state["lines"] = [""]
    result = preflight(pdf)
    assert result["status"] == "review"
    assert codes(result) == [(1, "no_native_text")]
    assert result["visible_slides"] is None


def test_cli_reports_scoped_outcome_and_exit_code(pair, capsys):
    pdf, pptx, state = pair
    args = ["preflight", str(pdf), "--pptx", str(pptx), "--pages", "2", "--font", "Arial"]
    cli.main(args)
    assert json.loads(capsys.readouterr().out)["status"] == "clear"
    state["lines"].pop()
    with pytest.raises(SystemExit) as exc:
        cli.main(args)
    assert exc.value.code == 1
    assert json.loads(capsys.readouterr().out)["status"] == "failed"


def test_unchanged_chart_numbers_do_not_imply_an_approved_delivery(pair, capsys):
    pdf, pptx, state = pair
    state["lines"][1] = "Changed"
    args = ["preflight", str(pdf), "--pptx", str(pptx), "--strict"]
    with pytest.raises(SystemExit) as exc:
        cli.main(args)
    assert exc.value.code == 1
    assert json.loads(capsys.readouterr().out)["status"] == "review"
