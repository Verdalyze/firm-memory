import json

from firm_memory.anonymise import FINANCE_WORDS, anonymise, leak_check, load_salt


def anon(t, names=(), people=(), allow=frozenset(), salt="s"):
    return anonymise(t, list(names), list(people), set(allow), salt)


def test_client_names_variants():
    for t in ("Acme Corp", "ACME corp.", "Acme-Corp", "AcmeCorp"):
        assert anon(t, ["Acme Corp"])[0] == "[CLIENT]"
    assert anon("Sold by Acme Corp. Next", ["Acme Corp"])[0] == "Sold by [CLIENT]. Next"


def test_people_replaced():
    out, spans = anon("Comment from Jane Roe today; Roe agreed.", people=["Jane Roe"])
    assert "Roe" not in out and "Jane" not in out and "[PERSON]" in out
    assert {s["kind"] for s in spans} >= {"person"}


def test_figures_keep_shape():
    assert anon("$25.00")[0] == "$[X.XX]"
    assert anon("58.7%")[0] == "[X.X]%"
    assert anon("9.5x")[0] == "[X.X]x"
    assert anon("2,566")[0] == "[X,XXX]"
    out = anon("In FY2025 and 2025, Q3 and Q4")[0]
    assert "FY2025" in out and "2025" in out and "Q3" in out
    assert anon("12 items")[0] == "[X] items"


def test_email_url_phone_date():
    out, _ = anon("mail jo@acme.com see https://acme.com/x or www.acme.io call +44 20 7946 0958 on 12/31/2025, March 3, 2025")
    for bad in ("@acme", "acme.com", "7946", "2025", "March 3"):
        assert bad not in out
    for ph in ("[EMAIL]", "[URL]", "[PHONE]", "[DATE]"):
        assert ph in out


def test_uncertain_capitalised_redacted_unless_allowed_or_finance():
    out, spans = anon("We reviewed Project Titan today. EBITDA and the Board saw Revenue.")
    assert "Titan" not in out and "Project" not in out and out.count("[NAME?]") == 1
    assert "EBITDA" in out and "Board" in out and "Revenue" in out
    assert [s["kind"] for s in spans] == ["uncertain", "uncertain"]
    assert "Titan" in anon("We reviewed Titan today", allow={"Titan"})[0]
    assert anon("Revenue grew. Margin fell.")[0] == "Revenue grew. Margin fell."
    assert anon("Mr. Smith left")[0] == "Mr. [NAME?] left"
    assert anon("See ZORBLAX now")[0] == "See [NAME?] now"
    assert anon("Project Titan")[0] == "[NAME?]"
    assert anon("Keep [CLIENT] and $[X.XX]")[0] == "Keep [CLIENT] and $[X.XX]"


def test_spans_never_hold_original():
    text = "Acme Corp paid Jane Roe $25.00 for Project Titan at zed@acme.com"
    out, spans = anon(text, ["Acme Corp"], ["Jane Roe"])
    blob = json.dumps(spans)
    for orig in ("Acme", "Jane", "Roe", "25.00", "Titan", "zed", "Project"):
        assert orig not in blob and orig not in out


def test_leak_check_reports_kinds_only(tmp_path):
    salt = load_salt(tmp_path)
    assert salt == load_salt(tmp_path) and len(salt) == 32
    _, spans = anonymise("We saw Project Titan", [], [], set(), salt)
    hashes = {s["hash"] for s in spans}
    kinds = leak_check("Acme met Jane and Titan", ["Acme"], ["Jane Roe"], hashes, salt)
    assert kinds == ["client", "person", "uncertain"]
    assert "Acme" not in "".join(kinds)
    assert leak_check("Revenue grew", ["Acme"], ["Jane Roe"], hashes, salt) == []
    assert "revenue" in FINANCE_WORDS and len(FINANCE_WORDS) >= 200


def test_sentence_initial_unknown_word_fails_closed():
    from firm_memory.anonymise import anonymise
    out, _ = anonymise("Titan agreed to the price. Revenue grew.", [], [], set(), "s")
    assert "Titan" not in out and out.startswith("[NAME?]") and "Revenue grew" in out
