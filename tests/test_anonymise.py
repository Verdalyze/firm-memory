import json
import os

import pytest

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
    text = "Acme Corp paid Jane Roe $25.00 for Project Titan at zed@example.com"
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


def test_unicode_names_fully_redacted():
    out = anon("Met Müller at Ørsted in Москва with Société Générale", ["L'Oréal"])[0]
    for bad in ("Müller", "üller", "Ørsted", "rsted", "Москва", "осква", "Société", "ociété", "Générale", "énérale"):
        assert bad not in out, (bad, out)
    out = anon("Deal with L’Oréal today", ["L'Oréal"])[0]
    assert "Oréal" not in out and "[CLIENT]" in out
    assert "Oréal" not in anon("Deal with L'Oréal", ["L’Oréal"])[0]
    assert "Oréal" not in anon("Deal with ＬʼＯréal", ["L'Oréal"])[0]  # NFKC + modifier apostrophe
    assert "Müller" in anon("see Müller", allow={"Müller"})[0]


def test_figures_glued_to_letters_lose_digits():
    import re
    for t in ("eur450m", "usd12m", "fy2025e", "rev3.4bn", "cut eur450m now"):
        out = anon(t)[0]
        assert not re.search(r"\d", out), (t, out)
    assert anon("eur450m")[0] == "eur[X]m"
    assert anon("rev3.4bn")[0] == "rev[X.X]bn"
    assert not re.search(r"\d", anon("12025 and 2025.5 and 2025")[0].replace("and 2025", ""))
    assert anon("In FY2025 and 2025, Q3")[0] == "In FY2025 and 2025, Q3"


def test_client_plural_and_possessive():
    for t in ("Acmes", "Acme's", "Acme’s", "Acmees", "ACME'S"):
        out = anon(t, ["Acme"])[0]
        assert "Acme" not in out and "ACME" not in out and out.startswith("[CLIENT]"), (t, out)


def test_spelled_out_amounts():
    out = anon("paid two hundred and fifty million, twenty-five deals, a dozen, half")[0]
    for bad in ("two", "hundred", "fifty", "million", "twenty", "five", "dozen", "half"):
        assert bad not in out.lower().replace("[n]", ""), (bad, out)
    assert "[N]" in out and "[NAME?]" not in out


def test_uncertain_pass_can_be_turned_off():
    out = anonymise("Acme pays $1.2bn to x@y.com via Zorblax", ["Acme"], [], set(), "s", uncertain=False)[0]
    assert out == "[CLIENT] pays $[X.X]bn to [EMAIL] via Zorblax"


def test_banker_month_year_dates_redacted():
    out = anon("as of Mar-2026, Sept-2025 and Dec 2025; FY2025 stays")[0]
    assert out == "as of [DATE], [DATE] and [DATE]; FY2025 stays"


def test_two_digit_year_dates_redacted():
    out = anon("signed Mar-26, launch Sept '25, close Dec 25")[0]
    assert out == "signed [DATE], launch [DATE], close [DATE]"


def test_client_legal_name_also_matches_core_and_first_token():
    # names file holds the legal name; text uses the short forms (anonymiser recall study, A1)
    for name in ("Zorvex Brands, Inc.", "Zorvex Brands Holdings Ltd.", "The Zorvex Brands Group plc"):
        t = "Zorvex Brands, Inc. agreed. Zorvex's board and the zorvex brands team; ZORVEX BRANDS met."
        out = anonymise(t, [name], [], set(), "s", uncertain=False)[0]
        assert "orvex" not in out.lower() and "brands" not in out.lower(), (name, out)
    assert leak_check("Zorvex said yes", ["Zorvex Brands, Inc."], [], set(), "s") == ["client"]
    out = anonymise("Kelda & Co Inc. and Kelda", ["Kelda & Co Inc."], [], set(), "s", uncertain=False)[0]
    assert "Kelda" not in out


def test_capitalised_proxy_vocabulary_kept():
    assert anon("The Stockholders received the Fairness Opinion.")[0] == "The Stockholders received the Fairness Opinion."


def test_capitalised_name_after_lowercase_elision_redacted():
    out, spans = anon("Towers in d'Zorblax and l'Quenta; don't stop, it's fine")
    assert "Zorblax" not in out and "Quenta" not in out, out
    assert "don't stop, it's fine" in out
    assert leak_check("back in d'Zorblax", [], [], {s["hash"] for s in spans if s["hash"]}, "s") == ["uncertain"]


@pytest.mark.skipif(os.name != "posix", reason="POSIX file modes")
def test_new_salt_is_private_and_stable(tmp_path):
    store = tmp_path / "store"
    salt = load_salt(store)
    assert (store / ".salt").stat().st_mode & 0o777 == 0o600
    assert store.stat().st_mode & 0o777 == 0o700
    assert load_salt(store) == salt
