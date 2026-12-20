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


def test_native_deck_writes_one_pptx_from_checked_specs(tmp_path):
    def gen(prompt, cwd=None):
        n = next(i for i, s in enumerate(SLIDES) if s in prompt) + 1
        return json.dumps({"spec": 1, "deck": {"company": "Acme Corp"}, "receipts": [],
                           "slides": [{"layout": "tables", "title": f"Slide {n}", "panels": [], "footnotes": ["Offer $9.00"]}]})
    drawn = {}
    r = build_deck(_root(tmp_path), "A1", "START", "END", "PACK", tmp_path / "out", gen=gen, route="native",
                   native_fn=lambda spec, pptx, size: drawn.update(spec=spec) or pptx.write_bytes(b"P"),
                   pdf_fn=lambda pptx, pdf: pdf.write_bytes(b"%PDF"))
    assert [s["title"] for s in drawn["spec"]["slides"]] == [f"Slide {i}" for i in range(1, 6)]
    assert drawn["spec"]["deck"]["firm"] == "Kestrel Lane Advisory"
    out = tmp_path / "out"
    assert (out / "deck.pptx").exists() and r["pdf"] == out / "deck.pdf"
    assert json.loads((out / "deck.spec.json").read_text())["slides"][0]["title"] == "Slide 1"


def test_native_deck_stops_on_a_number_without_receipt(tmp_path):
    bad = json.dumps({"spec": 1, "receipts": [], "slides": [{"layout": "tables", "title": "Offer $77.77", "panels": []}]})
    with pytest.raises(ValueError, match="77.77"):
        build_deck(_root(tmp_path), "A1", "START", "END", None, tmp_path / "out", gen=lambda p, cwd=None: bad,
                   route="native", native_fn=lambda *a: None, pdf_fn=lambda *a: None)


def test_native_deck_gives_a_failing_slide_one_fresh_attempt(tmp_path):
    bad = json.dumps({"spec": 1, "receipts": [], "slides": [{"layout": "tables", "title": "Offer $77.77", "panels": []}]})
    good = json.dumps({"spec": 1, "receipts": [], "slides": [{"layout": "tables", "title": "Offer $9.00", "panels": []}]})
    calls = {}

    def gen(prompt, cwd=None):
        n = next(i for i, s in enumerate(SLIDES) if s in prompt)
        calls[n] = calls.get(n, 0) + 1
        return bad if n == 0 and calls[n] <= 2 else good  # slide 1: initial + repair fail, fresh attempt passes
    build_deck(_root(tmp_path), "A1", "START", "END", None, tmp_path / "out", gen=gen, route="native",
               native_fn=lambda *a: None, pdf_fn=lambda *a: None)
    assert calls[0] == 3
