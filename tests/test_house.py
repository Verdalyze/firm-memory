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
