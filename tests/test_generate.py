import json

from firm_memory.generate import build_prompt, run_bench

TASK = {
    "id": "a-1", "accession": "a", "company": "Acme Corp", "bank": "Goldman", "slide": "edgar/a/x/1.jpg",
    "slide_type": "football field", "audience": "board", "facts": "Revenue 100; EBITDA 20",
    "facts_source": "http://x", "start": 1, "end": 2,
    "rubric": ["Shows SECRETTITLE range"], "title": "SECRETTITLE", "text": "SECRETBODY",
}
HTML = "<!DOCTYPE html><html><body>hi</body></html>"


def test_prompt_has_no_answer_text():
    p = build_prompt(TASK, None)
    assert "SECRETTITLE" not in p and "SECRETBODY" not in p and "Goldman" not in p
    assert "Revenue 100; EBITDA 20" in p and "football field" in p and "Acme Corp" in p


def test_prompt_includes_pack():
    assert "PACKTEXT" in build_prompt(TASK, "PACKTEXT")


def _bench(tmp_path, gen, tasks):
    (tmp_path / "bench" / "tasks").mkdir(parents=True)
    w = lambda *a: a[1].write_bytes(b"x")
    return run_bench(tmp_path, "m", None, gen=gen, render_fn=w, match_fn=lambda p, r, o: o.write_bytes(b"j"),
                     load=lambda root: tasks, size_fn=lambda real: (1280, 960))


def test_run_bench_writes_run_json_and_outputs(tmp_path):
    tasks = [TASK, {**TASK, "id": "a-2"}]
    run = _bench(tmp_path, lambda prompt, cwd: f"Sure!\n```html\n{HTML}\n```", tasks)
    d = tmp_path / "bench" / "runs" / run
    meta = json.loads((d / "run.json").read_text())
    assert meta["run"] == run and meta["model"] == "m" and meta["pack"] is None
    assert meta["tasks"] == ["a-1", "a-2"]
    for t in ("a-1", "a-2"):
        assert (d / f"{t}.html").read_text() == HTML
        assert (d / f"{t}.png").exists() and (d / f"{t}.jpg").exists()


def test_run_bench_logs_failure(tmp_path):
    def gen(prompt, cwd):
        return "no html here" if "BADCO" in prompt else HTML

    run = _bench(tmp_path, gen, [TASK, {**TASK, "id": "a-2", "company": "BADCO"}])
    d = tmp_path / "bench" / "runs" / run
    lines = (d / "failures.jsonl").read_text().splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["task"] == "a-2"
    assert (d / "a-1.jpg").exists() and not (d / "a-2.jpg").exists()


def test_parse_sips_size():
    from firm_memory.generate import parse_sips_size
    out = "/x/1.jpg\n  pixelWidth: 1280\n  pixelHeight: 720\n"
    assert parse_sips_size(out) == (1280, 720)


def test_candidate_rendered_at_real_aspect_ratio(tmp_path):
    prompts, sizes = [], []
    (tmp_path / "bench" / "tasks").mkdir(parents=True)

    def render_fn(html, png, size):
        sizes.append(size)
        png.write_bytes(b"x")

    run_bench(tmp_path, "m", None, gen=lambda prompt, cwd: prompts.append(prompt) or HTML, render_fn=render_fn,
              match_fn=lambda p, r, o: o.write_bytes(b"j"), load=lambda root: [TASK], size_fn=lambda real: (1280, 960))
    assert sizes == [(1600, 1200)]
    assert "1600x1200" in prompts[0] and "1600x900" not in prompts[0] and "16:9" not in prompts[0]


def test_build_prompt_size_param():
    assert "1600x900" in build_prompt(TASK, None)
    assert "1600x1200" in build_prompt(TASK, None, size=(1600, 1200))


def test_default_gen_runs_without_tools(tmp_path, monkeypatch):
    from firm_memory import llm
    seen = {}
    monkeypatch.setattr(llm, "ask", lambda prompt, cwd, model, **kw: seen.update(kw) or HTML)
    (tmp_path / "bench" / "tasks").mkdir(parents=True)
    run_bench(tmp_path, "m", None, render_fn=lambda h, p, s: p.write_bytes(b"x"),
              match_fn=lambda p, r, o: o.write_bytes(b"j"), load=lambda root: [TASK], size_fn=lambda real: (1600, 900))
    assert seen["tools"] == ""


def test_run_bench_missing_pack_leaves_no_empty_run(tmp_path):
    import pytest
    with pytest.raises(FileNotFoundError):
        run_bench(tmp_path, "m", __import__("pathlib").Path("no-such-pack"), load=lambda r: [])
    assert not (tmp_path / "bench" / "runs").exists() or not any((tmp_path / "bench" / "runs").iterdir())


def test_run_bench_only_runs_the_listed_task_set(tmp_path):
    import pytest
    (tmp_path / "bench" / "tasks").mkdir(parents=True)
    ids = tmp_path / "set.txt"
    ids.write_text("a-2\n\n")
    tasks = [TASK, {**TASK, "id": "a-2"}]
    w = lambda *a: a[1].write_bytes(b"x")
    kw = dict(gen=lambda prompt, cwd: f"```html\n{HTML}\n```", render_fn=w, match_fn=lambda p, r, o: o.write_bytes(b"j"),
              load=lambda root: tasks, size_fn=lambda real: (1280, 960))
    run = run_bench(tmp_path, "m", None, task_ids=ids, **kw)
    assert json.loads((tmp_path / "bench" / "runs" / run / "run.json").read_text())["tasks"] == ["a-2"]
    ids.write_text("a-2\nmissing\n")
    with pytest.raises(ValueError, match="missing"):  # a frozen set that no longer matches must not run silently
        run_bench(tmp_path, "m", None, task_ids=ids, **kw)


def test_native_route_writes_spec_pptx_text_and_image(tmp_path):
    (tmp_path / "bench" / "tasks").mkdir(parents=True)
    spec = {"spec": 1, "deck": {}, "slides": [{"layout": "tables", "title": "Revenue 100", "panels": [],
                                               "footnotes": ["EBITDA 20"], "source": "Proxy"}], "receipts": []}
    drawn = []
    run = run_bench(tmp_path, "m", None, route="native", gen=lambda p, cwd=None: json.dumps(spec),
                    load=lambda root: [TASK], size_fn=lambda real: (1280, 960),
                    native_fn=lambda s, pptx, size: drawn.append(size) or pptx.write_bytes(b"P"),
                    png_fn=lambda pptx, png: png.write_bytes(b"x"),
                    match_fn=lambda p, r, o: o.write_bytes(b"j"))
    d = tmp_path / "bench" / "runs" / run
    assert "native" in run and drawn == [(1600, 1200)]
    assert json.loads((d / "a-1.spec.json").read_text())["slides"][0]["title"] == "Revenue 100"
    assert (d / "a-1.pptx").exists() and (d / "a-1.jpg").exists()
    assert "Revenue 100" in (d / "a-1.html").read_text() and "EBITDA 20" in (d / "a-1.html").read_text()  # words for flaws/100


def test_native_route_logs_a_spec_that_fails_its_checks(tmp_path):
    (tmp_path / "bench" / "tasks").mkdir(parents=True)
    bad = {"spec": 1, "slides": [{"layout": "tables", "title": "Invented $77.77", "panels": []}], "receipts": []}
    run = run_bench(tmp_path, "m", None, route="native", gen=lambda p, cwd=None: json.dumps(bad),
                    load=lambda root: [TASK], size_fn=lambda real: (1280, 960),
                    native_fn=lambda *a: None, png_fn=lambda *a: None, match_fn=lambda *a: None)
    d = tmp_path / "bench" / "runs" / run
    fail = json.loads((d / "failures.jsonl").read_text())
    assert fail["task"] == "a-1" and "77.77" in fail["error"] and not (d / "a-1.jpg").exists()


def test_resume_attempts_only_tasks_without_an_image_or_a_recorded_failure(tmp_path):
    (tmp_path / "bench" / "tasks").mkdir(parents=True)
    tasks = [dict(TASK, id=i) for i in ("done", "failed", "todo")]
    run = "m-nopack-20260101000000"
    d = tmp_path / "bench" / "runs" / run
    d.mkdir(parents=True)
    (d / "run.json").write_text(json.dumps({"run": run, "model": "m", "pack": None, "route": "html",
                                            "tasks": ["done", "failed", "todo"]}))
    (d / "done.jpg").write_bytes(b"j")
    (d / "failures.jsonl").write_text(json.dumps({"task": "failed", "error": "ValueError: bad reply"}) + "\n")
    asked = []
    out = run_bench(tmp_path, "ignored", None, resume=run, gen=lambda p, cwd=None: asked.append(p) or HTML,
                    render_fn=lambda *a: a[1].write_bytes(b"x"), match_fn=lambda p, r, o: o.write_bytes(b"j"),
                    load=lambda root: tasks, size_fn=lambda real: (1280, 960))
    assert out == run and len(asked) == 1 and (d / "todo.jpg").exists()
    assert json.loads((d / "run.json").read_text())["tasks"] == ["done", "failed", "todo"]  # the block's task list is kept


def test_resume_refuses_a_run_that_does_not_exist(tmp_path):
    import pytest
    with pytest.raises(FileNotFoundError):
        run_bench(tmp_path, "m", None, resume="nope", load=lambda root: [TASK])


# --- HOR-r1 fill: source-backed additions for short pages --------------------------------------------------------
FACTS = ("Morgan Stanley applied a range of multiples of 10.5x to 12.5x to the Company's 2026E EBITDA. "
         "The discount rate range of 9.5% to 11.0% was based on the Company's estimated WACC. "
         "Selected transactions were all-cash deals announced since 2015 with values above $500 million.")
SLIDE = {"layout": "tables", "title": "Discounted Cash Flow Analysis", "footnotes": ["Valuation as of June 30, 2025."],
         "source": "Source: proxy statement.",
         "panels": [{"title": "DCF", "kind": "table", "columns": ["Item", "Value"], "rows": [{"cells": ["EV", "1,000"]}]}]}
FILL = {"commentary_title": "Methodology", "commentary": [
            {"text": "Multiples of 10.5x to 12.5x applied to 2026E EBITDA",
             "quote": "applied a range of multiples of 10.5x to 12.5x to the Company's 2026E EBITDA"},
            {"text": "Discount rates of 9.5% to 11.0% reflect estimated WACC",
             "quote": "The discount rate range of 9.5% to 11.0% was based on the Company's estimated WACC"}],
        "assumptions_title": "Selection criteria", "assumptions": [
            {"label": "Consideration", "value": "All cash", "quote": "Selected transactions were all-cash deals"},
            {"label": "Deal value", "value": "Above $500 million", "quote": "with values above $500 million"}],
        "footnotes": [{"text": "Transactions announced since 2015.", "quote": "announced since 2015"}]}


def test_check_fill_accepts_quoted_source_facts():
    from firm_memory.generate import check_fill
    assert check_fill(FILL, FACTS, SLIDE) == []


def test_check_fill_rejects_number_not_in_its_quote():
    import copy
    from firm_memory.generate import check_fill
    f = copy.deepcopy(FILL)
    f["commentary"][0]["text"] = "Multiples of 10.5x to 13.0x applied to 2026E EBITDA"
    assert any("13" in p for p in check_fill(f, FACTS, SLIDE))


def test_check_fill_rejects_quote_not_in_facts():
    import copy
    from firm_memory.generate import check_fill
    f = copy.deepcopy(FILL)
    f["footnotes"][0]["quote"] = "announced since 2012"
    assert any("quote" in p for p in check_fill(f, FACTS, SLIDE))


def test_check_fill_rejects_duplicates_restatements_and_takeaways():
    import copy
    from firm_memory.generate import check_fill
    f = copy.deepcopy(FILL)
    f["commentary"].append(dict(f["commentary"][0]))
    assert any("repeats" in p for p in check_fill(f, FACTS, SLIDE))
    f = copy.deepcopy(FILL)
    f["footnotes"] = [{"text": "Valuation as of June 30, 2025.", "quote": "announced since 2015"}]
    assert any("already on the slide" in p for p in check_fill(f, FACTS + " June 30, 2025.", SLIDE))
    f = copy.deepcopy(FILL)
    f["commentary_title"] = "Key takeaways"
    assert any("takeaway" in p for p in check_fill(f, FACTS, SLIDE))


def test_quote_match_ignores_whitespace_and_curly_quotes():
    from firm_memory.generate import check_fill
    f = {"footnotes": [{"text": "Based on WACC.", "quote": "the  Company’s estimated\nWACC"}]}
    assert check_fill(f, FACTS, SLIDE) == []


def test_add_fill_uses_existing_spec_fields_and_keeps_source():
    from firm_memory.generate import add_fill
    out = add_fill(SLIDE, FILL)
    kinds = [p["kind"] for p in out["panels"]]
    assert kinds == ["table", "labelled", "bullets"]
    assert out["panels"][2]["rows"][0]["cells"] == ["Multiples of 10.5x to 12.5x applied to 2026E EBITDA"]
    assert out["panels"][1]["rows"][1]["cells"] == ["Deal value", "Above $500 million"]
    assert out["footnotes"] == ["Valuation as of June 30, 2025.", "Transactions announced since 2015."]
    assert out["source"] == SLIDE["source"] and len(SLIDE["panels"]) == 1  # input untouched
    assert "quote" not in json.dumps(out)


def test_add_fill_football_field_gets_a_side_column_only_when_free():
    from firm_memory.generate import add_fill
    ff = {"layout": "football_field", "title": "Summary", "groups": [{"name": "A", "rows": []}]}
    out = add_fill(ff, FILL)
    assert out["side"]["panels"][0]["kind"] == "bullets" and out["side"]["at"] == "right"
    assert "panels" not in out
    out = add_fill(dict(ff, strip={"values": []}), FILL)
    assert "side" not in out and len(out["footnotes"]) == 1


def test_make_fill_repairs_once_and_logs():
    from firm_memory.generate import make_fill
    bad = dict(FILL, footnotes=[{"text": "Since 2012.", "quote": "since 2012"}])
    replies = iter([json.dumps(bad), json.dumps(FILL)])
    prompts = []
    fill, probs = make_fill(SLIDE, FACTS, lambda p: (prompts.append(p), next(replies))[1])
    assert probs == [] and fill == FILL and len(prompts) == 2 and "since 2012" in prompts[1]


# --- HOR-r2 clean copy: machine-copy tells and their repair ------------------------------------------------------
TELLS = {"layout": "tables", "title": "Transaction Overview",
         "subtitle": "n.a. – the Per Share Price is not stated in the source; premiums as calculated by the Advisor",
         "footnotes": ["Note: n.a. denotes a value not given in the source.",
                       "(1) Projections are inherently uncertain and have not been audited.",
                       "(2) Unaffected price of $6.38 is not separately stated in the source materials."],
         "source": "Source: summary of the Advisor financial analyses.",
         "panels": [
             {"title": "Key terms", "kind": "labelled", "row": 1,
              "rows": [{"cells": ["Offer price", "n.a."]}, {"cells": ["Enterprise value", "$1,200"]},
                       {"cells": ["Advisor", "Party A"]}]},
             {"title": "Premiums", "kind": "table", "row": 1, "columns": ["Reference", "Price", "Premium", "Note"],
              "align": ["left", "right", "right", "left"],
              "spanners": [{"label": "Paid", "from": 1, "to": 2}, {"label": "Memo", "from": 3, "to": 3}],
              "rows": [{"cells": ["Unaffected", "$6.38", "30%", "n.a."]}, {"cells": ["Current", "n.a.", "n.a.", "n.m."]},
                       {"cells": ["30-day", "$7.00", "n.a.", "NA"]}]},
             {"title": "Basis", "kind": "labelled", "row": 2, "rows": [{"cells": ["Share basis", "Diluted"]}]},
             {"title": "Method", "kind": "bullets", "row": 2,
              "rows": [{"cells": ["The Advisor applied premiums using professional judgment."]},
                       {"cells": ["Premiums measured to the unaffected date."]}]}]}


def test_copy_check_lists_each_registered_tell():
    from firm_memory.generate import copy_check
    kinds = [t["tell"] for t in copy_check(TELLS)]
    assert kinds.count("na-field") == 1          # Offer price n.a.
    assert kinds.count("na-line") == 2           # the Note column and the Current row are all n.a.
    assert kinds.count("na-cell") == 1           # 30-day premium n.a. among filled cells (secondary)
    assert kinds.count("placeholder") == 4       # subtitle, source, bullet ("the Advisor"), "Party A"
    assert kinds.count("admits") == 3            # subtitle, n.a. note, (2)
    assert kinds.count("boilerplate") == 2       # (1) and the professional-judgment bullet
    assert kinds.count("one-row box") == 1       # Basis
    assert copy_check({"slides": [TELLS]}) == copy_check(TELLS)  # a spec or a slide


def test_copy_check_passes_bank_register_copy():
    from firm_memory.generate import copy_check
    clean = {"layout": "tables", "title": "Premiums Paid", "footnotes": ["Note: NM = not meaningful.",
             "Source: Company filings; Kestrel Lane Advisory analysis. None is directly comparable to the Company."],
             "panels": [{"title": "Premiums", "kind": "table", "columns": ["Reference", "Premium"],
                         "rows": [{"cells": ["1-day", "30%"]}, {"cells": ["30-day", "–"]}]}]}
    assert copy_check(clean) == []


def test_copy_repair_drops_na_lines_fields_one_row_boxes_and_names_the_firm():
    import copy
    from firm_memory.generate import copy_check, copy_repair
    before = copy.deepcopy(TELLS)
    out = copy_repair(TELLS, firm="Kestrel Lane Advisory")
    assert TELLS == before  # input untouched
    terms, prem = out["panels"][0], out["panels"][1]
    assert [r["cells"][0] for r in terms["rows"]] == ["Enterprise value", "Advisor"]
    assert prem["columns"] == ["Reference", "Price", "Premium"] and prem["align"] == ["left", "right", "right"]
    assert prem["spanners"] == [{"label": "Paid", "from": 1, "to": 2}]
    assert [r["cells"][0] for r in prem["rows"]] == ["Unaffected", "30-day"]
    assert [p["title"] for p in out["panels"]] == ["Key terms", "Premiums", "Method"]  # one-row Basis box dropped
    assert out["source"] == "Source: summary of Kestrel Lane Advisory financial analyses."
    assert out["panels"][2]["rows"][0]["cells"][0].startswith("Kestrel Lane Advisory applied")
    # number-free admission and boilerplate notes go; a note that carries a number is left for the model
    assert out["footnotes"] == ["(2) Unaffected price of $6.38 is not separately stated in the source materials."]
    left = {t["tell"] for t in copy_check(out)}
    assert left == {"admits", "placeholder", "boilerplate", "na-cell"}  # subtitle, (2), Party A, bullet, 30-day cell


def test_copy_repair_never_empties_a_slide_or_a_panel_kind_it_cannot_shrink():
    from firm_memory.generate import copy_repair
    one = {"layout": "tables", "title": "T", "panels": [{"title": "Only", "kind": "labelled",
                                                         "rows": [{"cells": ["Basis", "Diluted"]}]}]}
    assert copy_repair(one)["panels"] == one["panels"]  # the only panel stays
    grid = {"layout": "tables", "title": "T", "panels": [
        {"title": "S", "kind": "grid", "columns": ["2.0%", "3.0%"], "base": [1, 1],
         "rows": [{"label": "9%", "cells": ["n.a.", "n.a."]}, {"label": "10%", "cells": ["$5", "$6"]}]},
        {"title": "B", "kind": "table", "columns": ["A", "B"], "rows": [{"cells": ["x", "$1"]}, {"cells": ["y", "$2"]}]}]}
    g = copy_repair(grid)["panels"][0]
    assert [r["label"] for r in g["rows"]] == ["10%"] and g["base"] == [0, 1]


def test_copy_guard_rejects_new_numbers_and_lost_panels():
    import copy
    from firm_memory.generate import copy_guard, copy_repair
    base = copy_repair(TELLS)
    ok = copy.deepcopy(base)
    ok["subtitle"] = "Premiums as calculated by Kestrel Lane Advisory"
    assert copy_guard(base, ok) == []
    bad = copy.deepcopy(ok)
    bad["panels"][0]["rows"][0]["cells"][1] = "$1,250"
    assert any("1,250" in p or "1250" in p for p in copy_guard(base, bad))
    gone = copy.deepcopy(ok)
    gone["panels"].pop(1)
    assert any("Premiums" in p for p in copy_guard(base, gone))


def test_clean_copy_asks_once_with_findings_and_keeps_the_repair_when_the_reply_fails():
    import copy
    from firm_memory.generate import clean_copy, copy_check, copy_repair
    fixed = copy.deepcopy(copy_repair(TELLS))
    fixed["subtitle"] = "Premiums as calculated by Kestrel Lane Advisory"
    fixed["footnotes"] = ["(2) Unaffected price of $6.38 derived from the implied value."]
    fixed["panels"][0]["rows"][1]["cells"] = ["Advisor", "Kestrel Lane Advisory"]
    fixed["panels"][2]["rows"][0]["cells"] = ["Kestrel Lane Advisory applied premiums to the unaffected price."]
    asked = []
    out, log = clean_copy(TELLS, lambda p: (asked.append(p), json.dumps(fixed))[1])
    assert len(asked) == 1 and "not stated in the source" in asked[0] and "Party A" in asked[0]
    assert out == fixed and log["asked"] and log["guard"] == []
    assert [t["tell"] for t in copy_check(out)] == ["na-cell"]
    bad = copy.deepcopy(fixed)
    bad["footnotes"] = ["(2) Unaffected price of $6.40."]
    out, log = clean_copy(TELLS, lambda p: json.dumps(bad))
    assert out == copy_repair(TELLS) and log["guard"]
    calls = []
    out, log = clean_copy({"layout": "tables", "title": "T", "panels": [TELLS["panels"][1]]}, lambda p: calls.append(p))
    assert calls == [] and not log["asked"]  # only a secondary n.a. cell is left: no call


def test_clean_fill_drops_admissions_boilerplate_and_one_row_boxes():
    from firm_memory.generate import clean_fill
    fill = {"commentary": [{"text": "Projections are inherently uncertain.", "quote": "q"},
                           {"text": "Premiums measured to the unaffected date.", "quote": "q"}],
            "assumptions": [{"label": "Share basis", "value": "Diluted", "quote": "q"}],
            "footnotes": [{"text": "The offer price is not stated in the source.", "quote": "q"},
                          {"text": "Selected deals since 2015.", "quote": "q"}]}
    out = clean_fill(fill)
    assert [c["text"] for c in out["commentary"]] == ["Premiums measured to the unaffected date."]
    assert out["assumptions"] == [] and [f["text"] for f in out["footnotes"]] == ["Selected deals since 2015."]
    assert len(fill["commentary"]) == 2  # input untouched


# --- HOR-r3 dense compose: fill beside a strip or reference group; re-plan after a copy removal ------------------
def test_add_fill_side_puts_commentary_and_assumptions_beside_a_strip_or_reference_group():
    from firm_memory.generate import add_fill
    for extra in ({"strip": {"values": []}}, {"groups": [{"name": "Ref", "reference": True, "rows": []}]}):
        ff = dict({"layout": "football_field", "title": "Summary", "groups": [{"name": "A", "rows": []}]}, **extra)
        assert "side" not in add_fill(ff, FILL)  # default unchanged
        out = add_fill(ff, FILL, side=True)
        kinds = [(p["kind"], p["row"]) for p in out["side"]["panels"]]
        assert kinds == [("bullets", 1), ("labelled", 2)] and out["side"]["at"] == "right"
        assert out["side"]["panels"][1]["rows"][0]["cells"] == ["Consideration", "All cash"]
    own = {"layout": "football_field", "title": "S", "groups": [], "side": {"at": "right", "width": 0.3, "panels": [
        {"title": "Notes", "kind": "bullets", "rows": [{"cells": ["x"]}], "row": 1}]}}
    out = add_fill(own, FILL, side=True)  # an own column is kept, the fill stacks under it
    assert [p["title"] for p in out["side"]["panels"]] == ["Notes", "Methodology", "Selection criteria"]


def test_short_firm_only_in_source_and_notes():
    from firm_memory.generate import short_firm
    sl = {"layout": "tables", "title": "Kestrel Lane Advisory analysis", "source": "Source: Kestrel Lane Advisory analysis",
          "footnotes": ["Kestrel Lane Advisory estimates."], "panels": []}
    out = short_firm(sl)
    assert out["source"] == "Source: Kestrel Lane analysis" and out["footnotes"] == ["Kestrel Lane estimates."]
    assert out["title"] == sl["title"] and sl["source"].endswith("Advisory analysis")
    assert short_firm({"layout": "tables", "panels": []}) == {"layout": "tables", "panels": []}


def test_replan_tries_layouts_in_order_until_enough_picks():
    from firm_memory.generate import replan
    runs = []

    def compose(sl):
        runs.append(sl["t"])
        return {"picked": [0] * sl["n"]}
    opts = [("clean", {"t": "a", "n": 0}), ("short name", {"t": "b", "n": 1}), ("fill", {"t": "c", "n": 3}),
            ("never", {"t": "d", "n": 4})]
    tag, res = replan(opts, compose, need=2)
    assert (tag, len(res["picked"]), runs) == ("fill", 3, ["a", "b", "c"])
    runs.clear()
    tag, res = replan(opts[:2], compose, need=2)  # none reaches 2: the most picks, earliest on ties
    assert (tag, len(res["picked"])) == ("short name", 1)
    tag, res = replan([("x", {"t": "x", "n": 0})], compose)
    assert tag == "x" and res["picked"] == []
