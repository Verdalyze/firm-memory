from firm_memory import spec


def test_revision_prompt_offers_endpoints_without_changing_other_briefs():
    task = dict(audience="Board", company="Issuer", slide_type="forecast revisions", facts="Only two snapshots")
    prompt = spec.spec_prompt_v2(task, None)
    assert '"direct": true' in prompt and 'two observations' in prompt
    assert 'interpolate' in prompt and 'rounded' in prompt
    assert '"direct": true' not in spec.spec_prompt(task, None)
    assert '"direct": true' not in spec.spec_prompt_v2(dict(task, slide_type="DCF"), None)


def test_typographic_minus_in_small_change_receipts():
    book = {"spec": 2, "slides": [], "receipts": [{"value": "−17", "formula": "113-130"}]}
    assert spec.check(book, "113 130") == []
    book["receipts"][0]["value"] = "−18"
    assert spec.check(book, "113 130")
