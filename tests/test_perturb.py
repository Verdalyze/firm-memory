import re

from firm_memory.perturb import corrupt_figures


def test_figures_change_but_keep_format():
    out = corrupt_figures("<p>Price $25.00, EV 2,566 and 9.5x</p>", seed=1)
    a, b, c = re.findall(r"\$([\d.]+), EV ([\d,]+) and ([\d.]+)x", out)[0]
    assert a != "25.00" and re.fullmatch(r"\d+\.\d\d", a)
    assert b != "2,566" and "," in b and c != "9.5" and re.fullmatch(r"\d+\.\d", c)
    for old, new in ((25.0, float(a)), (2566, float(b.replace(",", ""))), (9.5, float(c))):
        assert 0.6 * old - 0.01 <= new <= 0.8 * old + 0.01 or 1.25 * old - 0.01 <= new <= 1.5 * old + 0.01


def test_css_years_and_footnote_markers_untouched():
    html = "<style>.a{width:1600px;top:12px}</style><p style='width:40px'>FY2025 revenue (1) grew 14.2%</p>"
    out = corrupt_figures(html, seed=3)
    assert "<style>.a{width:1600px;top:12px}</style>" in out and "style='width:40px'" in out
    assert "FY2025" in out and "(1)" in out and "14.2%" not in out


def test_deterministic_per_seed():
    assert corrupt_figures("<b>12.5</b>", 7) == corrupt_figures("<b>12.5</b>", 7)


def test_consistent_mode_maps_equal_figures_equally():
    out = corrupt_figures("<p>$25.00 and again $25.00, but $18.90</p>", seed=2, consistent=True)
    a, b, c = __import__("re").findall(r"\$([\d.]+)", out)
    assert a == b != "25.00" and c != "18.90"


def test_office_css_injected_last_and_content_unchanged():
    from firm_memory.perturb import OFFICE_CSS, office_style
    html = "<html><head><style>p{font-family:Inter}</style></head><body><p>$25.00</p></body></html>"
    out = office_style(html)
    assert out.index(OFFICE_CSS) > out.index("Inter") and "<p>$25.00</p>" in out
    assert office_style("<p>x</p>").startswith("<style>")


def test_rejudge_kind_keeps_html_identical(tmp_path):
    import json
    from firm_memory.perturb import perturb_run
    src = tmp_path / "bench/runs/r"
    src.mkdir(parents=True)
    (src / "run.json").write_text(json.dumps({"run": "r", "model": "m", "pack": None, "date": "d", "tasks": ["t1"]}))
    (src / "t1.html").write_text("<p>$25.00</p>")
    (src / "t1.jpg").write_bytes(b"HTMLJPG")
    (tmp_path / "bench/tasks").mkdir(parents=True)
    (tmp_path / "bench/tasks/t1.json").write_text(json.dumps({"id": "t1", "slide": "s.jpg"}))
    run = perturb_run(tmp_path, "r", kind="rejudge", size_fn=lambda p: (16, 9),
                      render_fn=lambda h, p, s: None, match_fn=lambda a, b, c: None)
    assert run == "r-rejudge" and (tmp_path / "bench/runs/r-rejudge/t1.html").read_text() == "<p>$25.00</p>"


def test_degrade_kind_keeps_html_and_softens_image(tmp_path):
    import json
    from firm_memory.perturb import perturb_run
    src = tmp_path / "bench/runs/r"
    src.mkdir(parents=True)
    (src / "run.json").write_text(json.dumps({"run": "r", "model": "m", "pack": None, "date": "d", "tasks": ["t1"]}))
    (src / "t1.html").write_text("<p>$25.00</p>")
    (tmp_path / "bench/tasks").mkdir(parents=True)
    (tmp_path / "bench/tasks/t1.json").write_text(json.dumps({"id": "t1", "slide": "s.jpg"}))
    degraded = []
    run = perturb_run(tmp_path, "r", kind="degrade", size_fn=lambda p: (16, 9), render_fn=lambda h, p, s: None,
                      match_fn=lambda a, b, c: None, degrade_fn=degraded.append)
    assert (tmp_path / f"bench/runs/{run}/t1.html").read_text() == "<p>$25.00</p>"
    assert degraded == [tmp_path / f"bench/runs/{run}/t1.jpg"]


def test_palette_kinds_take_colours_from_own_deal_or_another_deal(tmp_path):
    import json
    from firm_memory.perturb import perturb_run
    src = tmp_path / "bench/runs/r"
    src.mkdir(parents=True)
    ids = ["a1", "a2", "b1"]  # a1 and a2 share a deal: the control must skip to a different deal
    (src / "run.json").write_text(json.dumps({"run": "r", "model": "m", "pack": None, "date": "d", "tasks": ids}))
    (tmp_path / "bench/tasks").mkdir(parents=True)
    for t in ids:
        (src / f"{t}.html").write_text("<p style='color:#0b2545'>$25.00</p>")
        (tmp_path / f"bench/tasks/{t}.json").write_text(json.dumps({"id": t, "slide": f"{t}.jpg", "accession": t[0]}))
    pal = {"a1.jpg": [(255, 0, 0)], "a2.jpg": [(0, 255, 0)], "b1.jpg": [(0, 0, 255)]}
    kw = dict(size_fn=lambda p: (16, 9), render_fn=lambda h, p, s: None, match_fn=lambda a, b, c: None,
              palette_fn=lambda p: pal[p.name])
    real = perturb_run(tmp_path, "r", kind="palette-real", **kw)
    other = perturb_run(tmp_path, "r", kind="palette-other", **kw)
    got = lambda run, t: (tmp_path / f"bench/runs/{run}/{t}.html").read_text()
    assert [got(real, t) for t in ids] == [f"<p style='color:{c}'>$25.00</p>" for c in ("#ff0000", "#00ff00", "#0000ff")]
    assert [got(other, t) for t in ids] == [f"<p style='color:{c}'>$25.00</p>" for c in ("#0000ff", "#0000ff", "#ff0000")]


def test_rejudge_copies_the_judged_image_so_native_slides_stay_identical(tmp_path):
    import json
    from firm_memory.perturb import perturb_run
    src = tmp_path / "bench/runs/r"
    src.mkdir(parents=True)
    (src / "run.json").write_text(json.dumps({"run": "r", "model": "m", "route": "native", "tasks": ["t1", "failed"]}))
    (src / "t1.html").write_text("<p>words only</p>")
    (src / "t1.jpg").write_bytes(b"NATIVEJPG")
    (src / "failed.html").write_text("words from failed export")
    (tmp_path / "bench/tasks").mkdir(parents=True)
    (tmp_path / "bench/tasks/failed.json").write_text(json.dumps({"id": "failed", "slide": "s.jpg"}))
    (tmp_path / "bench/tasks/t1.json").write_text(json.dumps({"id": "t1", "slide": "s.jpg"}))
    def no_render(*a):
        raise AssertionError("rejudge must not re-render")
    perturb_run(tmp_path, "r", kind="rejudge", size_fn=lambda p: (16, 9), render_fn=no_render, match_fn=no_render)
    assert (tmp_path / "bench/runs/r-rejudge/t1.jpg").read_bytes() == b"NATIVEJPG"
    assert not (tmp_path / "bench/runs/r-rejudge/failed.jpg").exists()
    assert not (tmp_path / "bench/runs/r-rejudge/failed.html").exists()
