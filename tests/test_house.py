import json
import shutil

import pytest

from firm_memory import house
from test_compose import MS19_LIKE, cp_strings
from test_style_extract import _bmp, _page

SPEC = {"spec": 2, "deck": {"company": "Target Co", "firm": "Kestrel Lane Advisory", "date": "", "status": ""},
        "slides": [dict(MS19_LIKE, footnotes=[], source="", panels=[dict(p, row=1 + (i > 1)) for i, p in enumerate(MS19_LIKE["panels"])])]}
FACTS = " ".join(cp_strings(MS19_LIKE))
TASK = {"audience": "board", "company": "Target Co", "slide_type": "precedent transactions", "facts": FACTS}


def _refs(tmp_path):
    return [_bmp(tmp_path / f"r{i}.bmp", lambda px, t=t: _page(px, t)) for i, t in enumerate((80, 80, 81))]


def test_spec_naming_a_real_bank_is_sent_back_for_repair(tmp_path):
    named = json.loads(json.dumps(SPEC))
    named["slides"][0]["subtitle"] = "Big Bank analysis"
    replies = [json.dumps(named), json.dumps(SPEC)]
    asked = []
    res = house.variants(TASK, _refs(tmp_path), 2, lambda p: asked.append(p) or replies[len(asked) - 1],
                         out=tmp_path / "out", forbid=["Big Bank"], render_png=False)
    assert len(asked) == 2 and "Big Bank" in asked[1]
    assert not res["problems"]
    assert res["profile"]["title"]["color"] == "002878"  # measured from the reference pages, not a bundled profile


@pytest.mark.skipif(not (shutil.which("soffice") or shutil.os.path.exists("/opt/homebrew/bin/soffice")),
                    reason="LibreOffice not installed")
def test_variants_are_rendered_scored_and_ranked(tmp_path):
    refs = _refs(tmp_path)
    floor = [house.fd.features(_bmp(tmp_path / "f.bmp", lambda px: None))]
    res = house.variants(TASK, refs, 3, lambda p: json.dumps(SPEC), out=tmp_path / "out", floor=floor)
    vs = res["variants"]
    assert 1 <= len(vs) <= 3
    for v in vs:
        assert v["png"].exists() and v["pptx"].exists()
        assert isinstance(v["style_pct"], float) and 0 <= v["gap"] <= 1
        assert v["numbers"] == vs[0]["numbers"] > 40
    assert [v["rank_key"] for v in vs] == sorted((v["rank_key"] for v in vs), reverse=True)


def test_unrenderable_subtitle_is_repaired_or_reported(tmp_path, monkeypatch):
    refs = _refs(tmp_path)
    profile = house.se.renderable(house.se.extract(refs), base="neutral")
    profile.pop("subtitle", None)
    monkeypatch.setattr(house.se, "renderable", lambda *args, **kwargs: profile)
    missing = house.variants(TASK, refs, 1, None, out=tmp_path / "empty", spec={"spec": 2}, render_png=False)
    assert missing["problems"] and not missing["variants"]
    draft = json.loads(json.dumps(SPEC))
    draft["slides"][0]["subtitle"] = "Includes contingent consideration"
    saved = house.variants(TASK, refs, 1, None, out=tmp_path / "saved", spec=draft, render_png=False)
    assert not saved["variants"] and "subtitle" in saved["problems"][0]
    prompts = []
    repaired = json.loads(json.dumps(SPEC))
    repaired["slides"][0].pop("subtitle", None)
    repaired["slides"][0]["panels"][0]["title"] = "Includes contingent consideration"
    answers = iter([draft, repaired])
    result = house.variants(TASK, refs, 1, lambda p: prompts.append(p) or json.dumps(next(answers)),
                            out=tmp_path / "retry", render_png=False)
    assert "no subtitle" in prompts[0] and "no subtitle" in prompts[1]
    assert not result["problems"] and result["variants"]
    import zipfile
    with zipfile.ZipFile(result["variants"][0]["pptx"]) as deck:
        assert b"Includes contingent consideration" in deck.read("ppt/slides/slide1.xml")


def test_light_chart_accent_is_not_reused_for_small_headings(tmp_path, monkeypatch):
    refs = _refs(tmp_path)
    profile = house.se.renderable(house.se.extract(refs), base="neutral")
    profile["palette"] = {"accent": "9EBEFF", "text": "181818"}
    monkeypatch.setattr(house.se, "renderable", lambda *args, **kwargs: profile)
    result = house.variants(TASK, refs, 1, None, out=tmp_path / "out", spec=SPEC, render_png=False)
    assert result["profile"]["panel_title"]["color"] == "181818"
    assert result["profile"]["palette"]["accent"] == "9EBEFF"
