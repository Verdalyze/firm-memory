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
    assert r["preflight"] == out / "preflight.json"
    assert r["status"] == json.loads(r["preflight"].read_text())["status"] == "failed"
    t = json.loads((out / "timing.json").read_text())
    assert len(t["slides"]) == 5 and t["total_seconds"] >= 0 and r["pdf"] == out / "deck.pdf"


def test_deck_refuses_a_non_empty_output_folder(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "x").write_text("keep me")
    with pytest.raises(ValueError, match="not empty"):
        build_deck(_root(tmp_path), "A1", "START", "END", None, out, gen=lambda p, cwd: "", render_fn=None, pdf_fn=None)
    assert (out / "x").read_text() == "keep me"


def test_deck_pdf_keeps_failed_conversion_separate_and_requests_local_arial(tmp_path, monkeypatch):
    from firm_memory import render_pptx
    from firm_memory.deck import pptx_pdf

    pdf = tmp_path / "deck.pdf"
    pdf.write_bytes(b"earlier")

    def broken(pptx, outdir, *, prefer_installed):
        assert prefer_installed == ("Arial",)
        (outdir / pdf.name).write_bytes(b"partial")
        raise RuntimeError("failed")

    monkeypatch.setattr(render_pptx, "to_pdf", broken)
    with pytest.raises(RuntimeError):
        pptx_pdf(tmp_path / "deck.pptx", pdf)
    assert pdf.read_bytes() == b"earlier"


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
    assert {i["code"] for i in json.loads(r["preflight"].read_text())["issues"]} == {"invalid_pdf", "invalid_pptx"}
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


def _native_gen(prompts=None):
    spec = {"spec": 1, "deck": {}, "slides": [{"layout": "tables", "title": "T", "panels": []}], "receipts": []}
    return lambda p, cwd: (prompts is not None and prompts.append(p)) or "```json\n" + json.dumps(spec) + "\n```"


def test_native_deck_falls_back_to_opt_in_layouts_then_the_letter_page_when_a_table_does_not_fit(tmp_path):
    calls = []

    def draw(spec, pptx, size, **opts):
        calls.append((size, opts))
        if len(calls) < 3:
            raise ValueError("table 'x' does not fit its panel (16 rows, 5 columns)")
        pptx.write_bytes(b"P")
    build_deck(_root(tmp_path), "A1", "START", "END", None, tmp_path / "out", gen=_native_gen(), route="native",
               native_fn=draw, pdf_fn=lambda *a: None)
    assert calls[0] == ((1600, 900), {})
    assert calls[1] == ((1600, 900), {"horizontal_bands": True, "column_fallback": True})
    assert calls[2] == ((1056, 816), {"horizontal_bands": True, "column_fallback": True})
    t = json.loads((tmp_path / "out" / "timing.json").read_text())
    assert t["layout"] == "letter landscape, opt-in layouts" and t["page"] == [1056, 816]


def test_native_deck_facts_carry_the_merger_consideration_sentence_from_outside_the_section(tmp_path):
    root = _root(tmp_path)
    p = root / "edgar" / "A1" / "proxy.txt"
    p.write_text("Each share will be converted into the right to receive $9.00 in cash, without interest. "
                 + p.read_text())
    prompts = []
    build_deck(root, "A1", "START", "END", None, tmp_path / "out", gen=_native_gen(prompts), route="native",
               native_fn=lambda s, pptx, size, **o: None, pdf_fn=lambda *a: None)
    assert all("right to receive $9.00 in cash" in x and "EBITDA 20" in x for x in prompts)


def test_deal_terms_keeps_decimals_inside_a_sentence_and_ignores_award_payouts():
    from firm_memory.deck import deal_terms
    proxy = ("Each share of common stock, par value $0.01 per share, will be converted into the right to receive "
             "$9.00 in cash. Each SAR will be converted into the right to receive a cash payment equal to the excess.")
    assert deal_terms(proxy) == ("Each share of common stock, par value $0.01 per share, will be converted into the "
                                 "right to receive $9.00 in cash.")


def test_deal_terms_keeps_the_price_of_a_very_long_consideration_sentence():
    from firm_memory.deck import deal_terms
    proxy = "Each share " + "subject to exceptions " * 70 + "will convert into the right to receive $11.45 in cash plus one DAP right" + ", and further terms" * 150 + "."
    t = deal_terms(proxy)
    assert "right to receive $11.45 in cash plus one DAP right" in t and len(t) <= 1200
