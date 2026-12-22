"""Offline DCF query extraction from the archived adviser excerpts. Development only."""
from datetime import datetime
from hashlib import sha256
import json
import re

from cashflow_retrieval_probe import QUERIES, SPANS, reference, retrieve
from panel_loss_probe import ROOT, RUN
from firm_memory import proxy, tasks


# Explicit DCF discount dates manually read from the archived adviser excerpts.
DATES = {2: "2025-12-31", 5: "2025-12-31", 11: "2025-12-31", 16: "2026-06-30",
         22: None, 28: "2025-12-31", 31: "2026-03-29"}


HEADING = "Discounted Cash Flow Analysis"
PV_DATE = re.compile(r"present values?[, ]+\(?as of ([A-Z][a-z]+ \d+, 20\d\d)")
ADVISER = re.compile(r"((?:[A-Z][\w.]*|&)(?: (?:[A-Z][\w.]*|&)){0,4}) "
                     r"(?:performed|conducted) an? (?:illustrative )?discounted cash flow")
CASE = re.compile(r"(?:based on |as reflected in |as calculated from )(?:the |\w+’s )"
                  r"((?:(?:[A-Z]\w+|20\d\d) ){0,4}(?:Forecasts|Projections))\b")


def name(text):
    return text.lower().removesuffix(" partners")


def periods(text):
    # Check stub wording before the following full-year range.
    for pattern, prefix in (
        (r"last six months of calendar year (20\d\d) and the complete calendar years (20\d\d)", "H2"),
        (r"second quarter of (20\d\d) through the conclusion of the fourth quarter of \1 "
         r"and the fiscal years (20\d\d)", "Q2-Q4"),
    ):
        if m := re.search(pattern + r" through (20\d\d)", text):
            if int(m[1]) + 1 == int(m[2]) <= int(m[3]):
                return prefix + m[1] + "E", int(m[3])
            return None
    if re.search(r"quarter|months", text):
        return None
    m = re.search(r"(?:calendar|fiscal) years?(?: end)? (20\d\d) through "
                  r"(?:the end of )?(?:fiscal year(?: end)? )?(20\d\d)", text)
    if not m:
        m = re.search(r"beginning January 1, (20\d\d), and ending on December 31, (20\d\d)", text)
    if m and int(m[1]) < int(m[2]):
        return m[1] + "E", int(m[2])


def aligns(date, first, section):
    # Only the calendar-year, calendar-half and explicitly dated Q1 cases in this audit.
    year = int(first[-5:-1])
    if first.startswith("H2"):
        return date == f"{year}-06-30"
    if first.startswith("Q2-Q4"):
        return date.startswith(f"{year}-03-") and f"first quarter of {year}" in section
    return date == f"{year-1}-12-31"


def extract(facts, bank, *, checked=True):
    text = " ".join(facts.split())
    flow = re.search(r"unlevered(?:, after-tax)? free cash flows?\b", text)
    if not flow:
        return None, None
    h = text.rfind(HEADING, 0, flow.start())
    if h < 0:
        return None, None
    section = text[h+len(HEADING):flow.start()+1800]
    leaders = set(ADVISER.findall(section[:300]))
    if len(leaders) != 1:
        return None, None
    adviser, = leaders
    if bank and name(bank) != name(adviser):
        return None, None
    paragraph = text[flow.end():flow.end()+360]
    cases = set(CASE.findall(paragraph))
    grid = periods(paragraph)
    if not grid or len(cases) != 1:
        return None, None
    case, = cases
    allocated = "attributable to the Class A" in section
    separate = "cash tax savings" in section and "separately valued" in section
    if checked and (allocated != ("economic ownership" in section) or
                    ("cash tax savings" in section) != ("separately valued" in section) or
                    (allocated and separate)):
        return None, None
    basis = "Class A" if allocated else "exclusive of Tax Attributes" if separate else ""
    dates = set(PV_DATE.findall(section))
    cutoff = None
    if len(dates) == 1:
        try:
            cutoff = datetime.strptime(dates.pop(), "%B %d, %Y").date().isoformat()
        except ValueError:
            return None, None
        if checked and not aligns(cutoff, grid[0], section):
            cutoff = None
    return (adviser, case, *grid, basis), cutoff


def perturbations(text, bank):
    assert extract(text, "Unrelated adviser") == (None, None)
    assert extract(text.replace(HEADING, ""), bank) == (None, None)
    assert extract(text.replace("through", "…").replace("ending on", "…"), bank)[0] is None
    assert extract(PV_DATE.sub("present value", text), bank)[1] is None
    if PV_DATE.search(text):
        stale = PV_DATE.sub("present value as of December 31, 2024", text)
        assert extract(stale, bank, checked=False)[1] == "2024-12-31"
        assert extract(stale, bank)[1] is None
        conflict = PV_DATE.sub(r"\g<0> and present value as of December 31, 2024", text, count=1)
        assert extract(conflict, bank)[1] is None
    for phrase in ("attributable to the Class A", "separately valued"):
        if phrase in text:
            missing = text.replace(phrase, "")
            assert extract(missing, bank, checked=False)[0][-1] == ""
            assert extract(missing, bank)[0] is None


def vetted(block, full, query, spans, cutoff):
    if not spans:
        return []
    start, end = spans[0]
    caption = " ".join(full.splitlines()[start-1:end])
    # The approval paragraph may also describe a superseded forecast.
    approved = re.findall(r"approved the ([\w ]+?(?:Forecasts|Projections))\b", caption)
    if approved and set(approved) != {query[1]}:
        return []
    if query[2].startswith("Q2-Q4"):
        # Require the other period-end note in this reviewed projections table.
        notes = " ".join(full.splitlines()[end:spans[1][1]])
        dates = re.findall(r"period ended ([A-Z][a-z]+ \d+, 20\d\d)", notes)
        if len(dates) != 1 or datetime.strptime(dates[0], "%B %d, %Y").date().isoformat() != cutoff:
            return []
    return retrieve(block, query, full, spans)[0]


def substitutions(n, facts, bank, block, full):
    if n in (5, 11):
        prior = {5: ("February 2026 Forecasts", "November 2025 Forecasts"),
                 11: ("February Projections", "July Projections")}
        swapped, date = extract(facts.replace(*prior[n]), bank)
        assert date and swapped[1] == prior[n][1]
        assert bool(retrieve(block, swapped, full, SPANS[n])[0]) == (n == 5)
        assert not vetted(block, full, swapped, SPANS[n], date)
    if n == 31:
        # The facts-only parser still accepts a false day in the correct quarter.
        changed, date = extract(facts.replace("March 29, 2026", "March 10, 2026"), bank)
        assert date == "2026-03-10" and retrieve(block, changed, full, SPANS[n])[0]
        assert not vetted(block, full, changed, SPANS[n], date)
        altered = full.replace("March 29, 2026", "March 10, 2026")
        assert vetted(proxy.projections(altered), altered, changed, SPANS[n], date)


def replay():
    ids = json.loads((RUN / "run.json").read_text())["tasks"]
    by_id = {t["id"]: t for t in tasks.load_tasks(ROOT)}
    digest = sha256()
    complete, matched = set(), set()
    print("task bank-metadata adviser case grid basis cutoff retrieved")
    for n in DATES:
        task = by_id[ids[n-1]]
        facts, bank = task["facts"], task["bank"]
        predicted, cutoff = extract(facts, bank)
        assert extract(facts, None) == extract(facts, bank, checked=False) == (predicted, cutoff)
        perturbations(" ".join(facts.split()), bank)
        vector = []
        if predicted and cutoff:
            complete.add(n)
            path = ROOT / "edgar" / task["accession"] / "proxy.txt"
            assert json.loads(path.with_suffix(".json").read_text())["url"] == task["facts_source"]
            full = path.read_text()
            block = proxy.projections(full)
            vector = vetted(block, full, predicted, SPANS.get(n), cutoff)
            substitutions(n, facts, bank, block, full)
        gold = QUERIES[n]
        assert predicted == gold and cutoff == DATES[n]
        if vector:
            assert vector == reference(n, task)
            matched.add(n)
        print(n, bank == gold[0], predicted[0] == gold[0], predicted[1] == gold[1],
              predicted[2:4] == gold[2:4], predicted[4] == gold[4], cutoff, bool(vector))
        digest.update(json.dumps([task["id"], facts, bank, predicted, cutoff, vector]).encode())
    assert complete == {2, 5, 11, 16, 28, 31} and matched == complete - {16}
    print(digest.hexdigest())


if __name__ == "__main__":
    replay()
