"""House typefaces: the real family is declared in the pptx, an open substitute is drawn only by our LibreOffice render
(docs/research/2026-12-23-wave3-n-type.md)."""
import copy
import re
import shutil
import subprocess
import zipfile

import pytest

from firm_memory import render_pptx as rp
from firm_memory.render_pptx import render, to_png
from test_render_pptx import EXAMPLE, STYLE

SOFFICE = shutil.which("soffice") or shutil.os.path.exists("/opt/homebrew/bin/soffice")


def _xml(out, name):
    with zipfile.ZipFile(out) as z:
        return z.read(name).decode() if name in z.namelist() else None


def _faced(**font):
    st = copy.deepcopy(STYLE)
    st["font"] = font
    return st


def test_profile_font_declares_the_real_families_in_runs_and_theme(tmp_path):
    out = tmp_path / "f.pptx"
    render(EXAMPLE, out, style=_faced(title="Calibri Light", body="Calibri", render_substitute="Carlito"))
    sl, theme = _xml(out, "ppt/slides/slide1.xml"), _xml(out, "ppt/theme/theme1.xml")
    title = re.search(r'name="Title".*?</p:sp>', sl, re.S).group(0)
    assert 'typeface="Calibri Light"' in title and 'typeface="Calibri"' not in title
    assert 'typeface="Calibri"' in sl.replace(title, "")
    assert "Carlito" not in sl and "Arial" not in sl            # the substitute never reaches the slide
    assert '<a:majorFont><a:latin typeface="Calibri Light"' in theme
    assert '<a:minorFont><a:latin typeface="Calibri"' in theme
    assert 'pitchFamily="34"' in sl                            # Office falls back to a sans face if Calibri is missing


def test_substitute_is_recorded_for_the_renderer_and_written_as_a_libreoffice_replacement(tmp_path):
    out = tmp_path / "f.pptx"
    render(EXAMPLE, out, style=_faced(title="Calibri Light", body="Calibri", render_substitute="Carlito"))
    assert rp.render_substitutes(out) == {"Calibri Light": "Carlito", "Calibri": "Carlito"}
    xcu = rp._replacement_xcu(rp.render_substitutes(out))
    assert xcu.count("<node ") == 2 and "<value>Calibri Light</value>" in xcu and "<value>Carlito</value>" in xcu
    plain = tmp_path / "p.pptx"
    render(EXAMPLE, plain)
    assert rp.render_substitutes(plain) == {} and _xml(plain, "docProps/custom.xml") is None


def test_per_family_substitutes_and_no_substitute(tmp_path):
    out = tmp_path / "f.pptx"
    render(EXAMPLE, out, style=_faced(title="Gill Sans MT", body="Arial", render_substitute={"Gill Sans MT": "Cabin"}))
    assert rp.render_substitutes(out) == {"Gill Sans MT": "Cabin"}
    render(EXAMPLE, out, style=_faced(title="Arial", body="Arial"))
    assert rp.render_substitutes(out) == {}


def test_widths_follow_the_drawn_face(tmp_path):
    words = "Discounted Cash Flow Analysis of the Company"
    arial = rp.text_w(words, 10)
    saved = rp._use_style(_faced(body="Calibri", render_substitute="Carlito"), rp.H)
    try:
        narrow = rp.text_w(words, 10)
    finally:
        vars(rp).update(saved)
    assert narrow < 0.92 * arial                               # Carlito (Calibri metrics) is much narrower than Arial
    assert rp.text_w(words, 10) == arial                       # restored
    saved = rp._use_style(_faced(body="Calibri", render_substitute="Carlito", width_scale=1.1), rp.H)
    try:
        assert abs(rp.text_w(words, 10) - 1.1 * narrow) < 1
    finally:
        vars(rp).update(saved)


def test_an_unknown_face_measures_as_arial_and_still_renders(tmp_path):
    words = "Summary of Financial Analyses"
    arial = rp.text_w(words, 10)
    saved = rp._use_style(_faced(body="No Such Face", render_substitute="Also Missing"), rp.H)
    try:
        assert rp.text_w(words, 10) == arial
    finally:
        vars(rp).update(saved)
    render(EXAMPLE, tmp_path / "x.pptx", style=_faced(body="No Such Face", render_substitute="Also Missing"))


def test_legacy_string_font_still_works(tmp_path):
    out = tmp_path / "f.pptx"
    render(EXAMPLE, out, style=dict(STYLE, font="Helvetica"))
    sl = _xml(out, "ppt/slides/slide1.xml")
    assert 'typeface="Helvetica"' in sl and "pitchFamily" not in sl


@pytest.mark.skipif(not SOFFICE or not shutil.which("pdffonts"), reason="LibreOffice and pdffonts needed")
def test_to_png_draws_the_substitute_and_a_missing_one_degrades(tmp_path):
    out = tmp_path / "f.pptx"
    render(EXAMPLE, out, style=_faced(title="Frutiger Imaginary", body="Frutiger Imaginary",
                                      render_substitute="Carlito"))  # LibreOffice ships Carlito
    pdf = rp.to_pdf(out, tmp_path)
    fonts = subprocess.run(["pdffonts", str(pdf)], capture_output=True, text=True).stdout
    assert "Carlito" in fonts and "Frutiger" not in fonts
    render(EXAMPLE, out, style=_faced(body="Frutiger Imaginary", render_substitute="Also Missing Face"))
    assert to_png(out, tmp_path / "png", width=400)            # LibreOffice falls back; the render does not fail



def test_private_delivery_profile_can_load_a_specific_installed_twin(tmp_path, monkeypatch):
    out = tmp_path / "deck.pptx"
    render(EXAMPLE, out, style=dict(STYLE, font="Arial"))
    calls = []
    monkeypatch.setattr(rp, "_font_files", lambda choices: calls.append(choices) or [])
    rp._profile(tmp_path / "control", out)
    rp._profile(tmp_path / "delivery", out, prefer_installed=("Arial",))
    assert "Arial" not in calls[0] and calls[1] == calls[0] | {"Arial"}


def _has_family(name):
    fc = shutil.which("fc-list")
    return bool(fc) and name.lower() in subprocess.run([fc, ":", "family"], capture_output=True, text=True).stdout.lower()


@pytest.mark.skipif(not SOFFICE or not shutil.which("pdffonts") or not _has_family("Lato"),
                    reason="LibreOffice, pdffonts and an installed Lato needed")
def test_an_installed_substitute_outside_libreoffice_is_drawn(tmp_path):
    # LibreOffice here sees only its bundled faces; the profile must carry the installed substitute's files
    out = tmp_path / "f.pptx"
    render(EXAMPLE, out, style=_faced(title="Frutiger Imaginary", body="Frutiger Imaginary", render_substitute="Lato"))
    fonts = subprocess.run(["pdffonts", str(rp.to_pdf(out, tmp_path))], capture_output=True, text=True).stdout
    assert "Lato" in fonts and "Libertine" not in fonts


@pytest.mark.skipif(not SOFFICE or not shutil.which("pdffonts") or not _has_family("Lato"),
                    reason="LibreOffice, pdffonts and an installed Lato needed")
def test_an_installed_face_named_directly_is_drawn(tmp_path):
    out = tmp_path / "f.pptx"
    render(EXAMPLE, out, style=dict(STYLE, font="Lato"))
    fonts = subprocess.run(["pdffonts", str(rp.to_pdf(out, tmp_path))], capture_output=True, text=True).stdout
    assert "Lato" in fonts and "Libertine" not in fonts
