from firm_memory import compact


def _table(columns, rows, **kw):
    return {"layout": "tables", "title": "Discounted Cash Flow Analysis", "subtitle": "($ in millions)",
            "footnotes": ["Source: filings."],
            "panels": [dict({"kind": "table", "title": "", "columns": columns,
                             "rows": [{"cells": r} for r in rows]}, **kw)]}


def test_abbreviate_labels_not_title_or_values():
    sl = _table(["($ in millions)", "2027E"], [["Depreciation & Amortization", "(81)"],
                                                ["Unlevered Free Cash Flow", "Enterprise Value"]])
    out, log = compact.abbreviate(sl)
    p = out["panels"][0]
    assert out["title"] == sl["title"]
    assert p["columns"][0] == "($mm)"
    assert [r["cells"][0] for r in p["rows"]] == ["D&A", "UFCF"]
    assert p["rows"][1]["cells"][1] == "Enterprise Value"  # a value cell is never touched
    assert out["subtitle"] == "($mm)" and log
    assert sl["panels"][0]["columns"][0] == "($ in millions)"  # input not mutated


def test_units_follow_the_frame():
    sl = _table(["Item", "Value"], [["Shares (millions)", "195.1MM"]])
    out, _ = compact.abbreviate(sl)
    assert out["panels"][0]["rows"][0]["cells"][0] == "Shares (MM)"


def test_qualifiers_to_one_note_and_ambiguity_kept():
    sl = _table(["Item", "2027E"], [["Ownership % (Fully Diluted) (3)", "62.4%"],
                                    ["UFCF (Class A)", "$38"], ["UFCF (Class B)", "$40"], ["(-) Taxes", "(8)"]])
    out, log = compact.qualify(sl)
    labels = [r["cells"][0] for r in out["panels"][0]["rows"]]
    assert labels[0] == "Ownership % (3)"            # footnote marker stays
    assert labels[1:3] == ["UFCF (Class A)", "UFCF (Class B)"]  # would collide: kept
    assert labels[3] == "(-) Taxes"
    assert out["footnotes"][-1] == "Label qualifications: Ownership % (3): Fully Diluted."
    assert compact.kept(sl, out)[0]


def test_spanner_repeating_subtitle_goes():
    sl = _table(["Item", "2027E"], [["Sales", "1"]], spanners=[{"label": "($ in millions)", "from": 1, "to": 1}])
    out, log = compact.qualify(sl)
    assert out["panels"][0]["spanners"] == []


def test_columns_empty_and_constant_with_note_and_spanner_remap():
    sl = _table(["Item", "A", "B", "C"], [["x", "1", "n.a.", "5%"], ["y", "2", "--", "5%"]],
                spanners=[{"label": "S", "from": 1, "to": 2}], align=["left", "right", "right", "right"])
    out, log = compact.columns(sl)
    p = out["panels"][0]
    assert p["columns"] == ["Item", "A"]
    assert p["rows"][0]["cells"] == ["x", "1"] and p["align"] == ["left", "right"]
    assert p["spanners"] == [{"label": "S", "from": 1, "to": 1}]
    assert out["footnotes"][-1] == "Not shown (no values): B; C: 5% for all rows."
    ok, lost, words = compact.kept(sl, out)
    assert ok and lost == {"5": 1} and words == []  # a repeat collapsed into a disclosed note


def test_columns_text_is_a_value():
    sl = _table(["Target", "Acquiror", "EV"], [["A", "B", "1"], ["C", "D", "2"]])
    assert compact.columns(sl)[1] == []


def test_columns_keep_two():
    sl = _table(["Item", "A"], [["x", "n.a."], ["y", "n.a."]])
    assert compact.columns(sl)[1] == []


def test_heading_only_on_heading_error():
    sl = _table(["Item", "A"], [["x", "1"]])
    sl["title"], sl["subtitle"] = "Comparable Companies Analysis – Eight Companies", "For the Fiscal Year Ending 2025"
    assert compact.heading(sl, None)[1] == []
    out, _ = compact.heading(sl, "text does not fit 9in x 0.3in: 'For the Fiscal Year Ending 2025'")
    assert out["subtitle"] == "" and out["footnotes"][-1] == "Basis: For the Fiscal Year Ending 2025"
    out, _ = compact.heading(sl, "text does not fit: 'Comparable Companies Analysis – Eight'")
    assert (out["title"], out["subtitle"]) == ("Comparable Companies Analysis", "Eight Companies")
    assert compact.kept(sl, out)[0]


def test_ladder_cumulative_and_kept_catches_a_lost_number():
    sl = _table(["Item", "A", "B"], [["Depreciation & Amortization (incl. leases)", "1", "--"], ["y", "2", "n.a."]])
    rungs = list(compact.ladder(sl))
    assert [r for r, _, _ in rungs] == ["abbreviate", "qualify", "columns"]
    last = rungs[-1][1]
    assert last["panels"][0]["rows"][0]["cells"] == ["D&A", "1"]
    assert compact.kept(sl, last)[0]
    bad = _table(["Item", "A", "B"], [["y", "2", "n.a."]])
    ok, lost, _ = compact.kept(sl, bad)
    assert not ok and lost == {"1": 1}


def test_signs_units_and_plain_labels_stay():
    sl = _table(["Item", "A"], [["Plus / (Less): Change in NWC", "1"], ["Implied EV (RMB mm)", "2"],
                                ["  % Margin", "3%"], ["Shares (in millions)", "4"]])
    out, log = compact.qualify(sl)
    assert out == sl and log == []


def test_us_dollar_units():
    sl = _table(["Item", "A"], [["x", "1"]])
    sl["panels"][0]["title"] = "Selected Transactions (US$ in millions)"
    assert compact.abbreviate(sl)[0]["panels"][0]["title"] == "Selected Transactions (US$mm)"
