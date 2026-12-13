import json

import pytest

from firm_memory.deck import SLIDES, build_deck


def _root(tmp_path):
    e = tmp_path / "edgar" / "A1"
    e.mkdir(parents=True)
    (tmp_path / "edgar" / "manifest.jsonl").write_text(json.dumps({"accession": "A1", "company": "Acme Corp"}) + "\n")
    (e / "proxy.txt").write_text("intro START facts: EBITDA 20, offer $9.00 END tail")
    return tmp_path


def test_deck_uses_slide_one_as_the_template_for_the_rest(tmp_path):
    prompts = []

    def gen(prompt, cwd):
        prompts.append(prompt)
        n = len(prompts)
        return f"```html\n<html><body><p>slide-{n}</p></body></html>\n```"

    shots = []
    r = build_deck(_root(tmp_path), "A1", "START", "END", "PACK", tmp_path / "out", gen=gen,
                   render_fn=lambda h, p, s: (shots.append(p), p.write_bytes(b"png")),
                   pdf_fn=lambda h, p: p.write_bytes(b"%PDF"), workers=1)
    assert len(prompts) == len(SLIDES) == 5
    assert "slide-1" not in prompts[0] and all("slide-1" in p for p in prompts[1:])  # template = slide 1's HTML
    assert all("PACK" in p and "EBITDA 20" in p and "Acme Corp" in p for p in prompts)
    assert "END tail" not in prompts[0]  # only the cut section, never the rest of the filing
    out = tmp_path / "out"
    assert [p.name for p in shots] == [f"slide{i}.png" for i in range(1, 6)]
    assert (out / "deck.pdf").read_bytes() == b"%PDF"
    t = json.loads((out / "timing.json").read_text())
    assert len(t["slides"]) == 5 and t["total_seconds"] >= 0 and r["pdf"] == out / "deck.pdf"


def test_deck_refuses_a_non_empty_output_folder(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "x").write_text("keep me")
    with pytest.raises(ValueError, match="not empty"):
        build_deck(_root(tmp_path), "A1", "START", "END", None, out, gen=lambda p, cwd: "", render_fn=None, pdf_fn=None)
    assert (out / "x").read_text() == "keep me"
