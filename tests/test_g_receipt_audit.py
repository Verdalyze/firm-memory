from copy import deepcopy

import pytest

from scripts.g_receipt_audit import audit

TABLE = [
    ["", "2026E(1)", "2027E"],
    ["Company Case: Total Revenue", "$1,000", "900"],
    ["% growth", "n.a.", "(10.0%)"],
    ["EBITDA (1)", "300", "360"],
    ["% margin", "30.0%", "40.0%"],
    ["Special Committee Case: Total Revenue", "1,000", "1,200"],
    ["EBITDA (1)", "300", "600"],
    ["% margin", "30.0%", "50.0%"],
]
GROWTH = dict(note="Company Case 2027E", formula="(900/1000-1)*100", value="(10.0%)")
MARGIN = dict(note="SC 2027E margin", formula="600/1200*100", value="50.0%")


def test_dates_and_cases_bind_without_relying_on_receipt_order():
    assert audit(TABLE, [MARGIN, GROWTH]) == ["explicit", "formula"]
    shared = dict(note="2026E EBITDA margin", formula="300/1000*100", value="30.0%")
    assert audit(TABLE, [shared]) == ["ambiguous"]


@pytest.mark.parametrize("a,b", [(0, 0), (4, 7), (2, 7)])
def test_swapped_dates_cases_or_roles_fail_even_with_same_values(a, b):
    table = deepcopy(TABLE)
    if a == 0:
        table[0][1:] = reversed(table[0][1:])
    else:
        table[a][2], table[b][2] = table[b][2], table[a][2]
    assert "mismatch" in audit(table, [MARGIN, GROWTH])


def test_formula_must_use_right_inputs_even_when_ratio_is_unchanged():
    assert audit(TABLE, [dict(MARGIN, formula="60/120*100")]) == ["mismatch"]
    assert audit(TABLE, [dict(MARGIN, note="SC 2027E revenue growth")]) == ["mismatch"]


def test_repeated_receipt_cannot_claim_extra_coverage():
    assert audit(TABLE, [MARGIN, MARGIN]) == ["explicit", "duplicate"]


def test_native_wrapped_label_and_split_runs(tmp_path):
    from zipfile import ZipFile
    from scripts.g_receipt_audit import projection

    path = tmp_path / "sample.pptx"
    with ZipFile(path, "w") as ppt:
        ppt.writestr("ppt/slides/slide1.xml", """<slide><tbl>
          <tr><tc><p><t>Total Revenue</t></p></tc></tr>
          <tr><tc><p><t>Adjusted</t></p><p><t>EBITDA</t><t>(2)</t></p></tc></tr>
        </tbl></slide>""")
    assert projection(path)[1][0] == "Adjusted EBITDA(2)"


def test_adjusted_margin_is_bound_to_single_case():
    table = [["", "2026E(1)"], ["Total Revenue", "$1,000"], ["Adjusted EBITDA(2)", "300"], ["% margin", "30.0%"]]
    receipt = dict(note="2026E Adjusted EBITDA margin", formula="300/1000*100", value="30.0%")
    assert audit(table, [receipt]) == ["explicit"]
    table[-1][1] = "30.1%"
    assert audit(table, [receipt]) == ["mismatch"]


@pytest.mark.parametrize("bad", ["10.0%", "($10.0)", "(10.0)", "(10.0x)"])
def test_formula_rejects_sign_and_unit_changes_even_when_receipt_matches_cell(bad):
    table = deepcopy(TABLE)
    table[2][2] = bad
    assert audit(table, [dict(GROWTH, value=bad)]) == ["mismatch"]


@pytest.mark.parametrize("bad", ["600%", "(600)", "-600", "$$600", "6,00", "6_00"])
def test_ebitda_input_must_be_a_well_formed_amount(bad):
    table = deepcopy(TABLE)
    table[6][2] = bad
    assert audit(table, [MARGIN]) == ["mismatch"]


def test_malformed_formula_cannot_be_repaired_into_valid_evidence():
    for formula in ("60 0/1200*100", "6,00/1200*100"):
        assert audit(TABLE, [dict(MARGIN, formula=formula)]) == ["unsupported"]
    assert audit(TABLE, [dict(MARGIN, formula="600 / 1,200 * 100")]) == ["explicit"]


def test_adjusted_and_plain_ebitda_are_not_interchangeable():
    assert audit(TABLE, [dict(MARGIN, note="SC 2027E Adjusted EBITDA margin")]) == ["mismatch"]
    adjusted = [["", "2027E"], ["Total Revenue", "1200"], ["Adjusted EBITDA", "600"], ["% margin", "50.0%"]]
    assert audit(adjusted, [dict(MARGIN, note="2027E EBITDA margin")]) == ["mismatch"]


def test_a_corrupted_case_does_not_resolve_an_unlabelled_receipt():
    shared = dict(note="2026E EBITDA margin", formula="300/1000*100", value="30.0%")
    table = deepcopy(TABLE)
    for row in (4, 7):
        table[row][1] = "$30.0"
        assert audit(table, [MARGIN, shared, GROWTH])[1] == "ambiguous"
        table[row][1] = "30.0%"


def test_generic_margin_abstains_when_two_ebitda_rows_exist():
    table = deepcopy(TABLE)
    table.insert(7, ["Adjusted EBITDA", "300", "600"])
    assert audit(table, [MARGIN]) == ["ambiguous"]
