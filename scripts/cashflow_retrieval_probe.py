"""Offline development probe. Run from the repository root with the H25-GPT archive."""
import json
import re
import sys
from hashlib import sha256

from panel_loss_probe import ROOT, RUN, contains
from firm_memory import proxy, tasks


# Analyst queries transcribed from the DCF paragraphs in facts, never from row values.
# Two issuers have a stub. Separately valued tax savings imply flows excluding those benefits.
QUERIES = {
    2: ("Goldman Sachs", "Forecasts", "2026E", 2035, ""),
    5: ("J.P. Morgan", "February 2026 Forecasts", "2026E", 2030, ""),
    11: ("Rothschild & Co", "February Projections", "2026E", 2029, ""),
    16: ("Perella Weinberg", "Company Forecasts", "H22026E", 2031, ""),
    22: ("PJT Partners", "Financial Forecasts", "2026E", 2030, "exclusive of Tax Attributes"),
    28: ("Centerview", "January 2026 Stand Alone Projections", "2026E", 2030, ""),
    31: ("Citi", "Projections", "Q2-Q42026E", 2031, "Class A"),
}


# Reviewed one-based proxy.txt lines: caption/years, definition, optional approval.
SPANS = {
    2: ((1670, 1681), (1983, 1984), None),
    5: ((875, 881), (934, 935), None),
    11: ((1338, 1345), (1469, 1470), 1077),
    22: ((2609, 2619), (2813, 2819), None),
    28: ((3844, 3851), (3864, 3868), None),
    31: ((1789, 1798), (1857, 1857), None),
}


def provenance(raw, spans, query, periods, label, values):
    adviser, case, *_ = query
    header, foot, approval = spans
    lines = raw.splitlines()

    def span(start, stop):
        return " ".join(" ".join(lines[start-1:stop]).split()).replace("\ufeff", "")

    caption, note = span(*header), span(*foot)
    context = span(approval, approval) if approval else caption
    if case not in caption or "in millions" not in caption or adviser not in context + " " + note:
        return ""
    marker = re.search(r"(\d+)\)?$", label)
    if not marker or not note.startswith(f"({marker[1]})") or "Cash Flow" not in note:
        return ""
    if " ".join(periods) not in caption.replace("Q2- Q4", "Q2-Q4"):
        return ""
    rows = span(header[1]+1, foot[0]-1).replace("$ ", "").replace("$", "")
    if not re.search(re.escape(f"{label} {' '.join(values)}") + r"(?:\s|$)", rows):
        return ""
    return f"proxy.txt {header} {foot} approval {approval or 'inline'} / {note}"


def retrieve(block, query, raw=None, spans=None):
    adviser, case, first, end, qualifier = query
    target = [first] + [f"{y}E" for y in range(int(first[-5:-1]) + 1, end + 1)]
    block = (block.replace("\ufeff", "").replace("Unlevered Free Cash\nFlow", "Unlevered Free Cash Flow")
             .replace("Flow8\nN/A", "Flow8 | N/A").replace("Q2- | Q4", "Q2-Q4"))
    lines = block.splitlines()
    candidates = []
    heading = 0
    header = None
    count = 0
    for i, line in enumerate(lines):
        if re.fullmatch(r"[\w ]{0,45}(Forecasts|Projections)", line):
            heading, header = i, None
        cells = line.split(" | ")
        years = [c for c in cells if re.fullmatch(r"(?:Q2-Q4|H2)?20\d\d[AE]", c)]
        if len(years) >= 3:
            header = i, years
        if not line.startswith("Unlevered Free Cash Flow") or len(cells) < 2:
            continue
        count += 1
        if not header:
            continue
        h, periods = header
        if not (lines[heading] in (case, f"Summary of the {case}") or case in lines[h]):
            continue
        label = re.sub(r"\s*(?:\(\d+\)|\d+)$", "", cells[0])
        if qualifier not in label or (not qualifier and label != "Unlevered Free Cash Flow"):
            continue
        if raw is None and qualifier == "exclusive of Tax Attributes":
            attribution = f"“{label}” was used by {adviser}"
            if attribution not in block:
                continue
        values = [c.lstrip("$") for c in cells[1:]]
        if len(values) == len(periods)+1 and (values[-1] == "(1)" or
                                              (values[-1] == "—" and "CAGR" in lines[h])):
            values.pop()  # next note marker or blank CAGR
        if len(values) != len(periods) or periods[-len(target):] != target:
            continue
        evidence = ""
        if raw is not None:
            if not spans:
                continue
            evidence = provenance(raw, spans, query, periods, cells[0], values)
            if not evidence:
                continue
        elif not any("in millions" in line for line in lines[max(0, h-1):h+2]):
            continue
        vector = values[-len(target):]
        if all(v.isdigit() for v in vector):
            packet = f"{adviser} / {case} / millions / {cells[0]} / " + " ".join(
                f"{p}={v}" for p, v in zip(target, vector, strict=True))
            candidates.append((vector, (packet + " " + evidence).strip()))
    if len(candidates) == 1:
        vector, packet = candidates[0]
        return vector, packet, count
    return [], "hold", count


def reference(n, task):
    # Reuse the panel-loss audit's visually checked transcription mapping as the key.
    label = {5: "UFCF", 11: "Unlevered FCF", 28: "Unlevered FCF",
             31: "Unlevered Free Cash Flow to C-Corp (Class A)"}.get(n, "Unlevered Free Cash Flow")
    ref = json.loads((ROOT / task["slide"]).with_suffix(".json").read_text())["text"]
    row = re.search(re.escape(label) + r"[:| ,$\d]+", ref)[0]
    values = re.findall(r"\$(\d+)", row)[int(n == 5):None if n == 16 else -1]
    assert len(values) == {2: 10, 5: 5, 11: 4, 16: 6, 22: 5, 28: 5, 31: 6}[n]
    return values


def tax_check(block, full, query):
    # Change only the adviser: a valid sibling row must survive under its own attribution.
    other = ("J.P. Morgan", *query[1:])
    exclusive, _, _ = retrieve(block, other, full, SPANS[22])
    assert exclusive and not retrieve(block, query, full, SPANS[22])[0]
    assert not retrieve(block, query)[0] and retrieve(block, other)[0] == exclusive
    assert "separately valued by PJT Partners" in " ".join(full.split())
    approved = ((2609, 2619), (2806, 2810), None)
    inclusive, _, _ = retrieve(block, (*query[:-1], ""), full, approved)
    benefits = re.findall(r"\$(\d+) million in fiscal year (\d+)", full.splitlines()[2804])
    assert [int(year) for _, year in benefits] == list(range(2026, 2031))
    residuals = [int(a)-int(b)-int(c) for a, b, (c, _) in zip(inclusive, exclusive, benefits, strict=True)]
    print("Clearwater inclusive minus exclusive minus disclosed benefit ($m)", residuals)
    return exclusive


def main():
    ids = json.loads((RUN / "run.json").read_text())["tasks"]
    by_id = {t["id"]: t for t in tasks.load_tasks(ROOT)}
    digest = sha256()
    print("task rows block-char packet-char facts-any block-any extract-match checked-match")
    found, checked = set(), set()
    for n, q in QUERIES.items():
        task = by_id[ids[n-1]]
        path = ROOT / "edgar" / task["accession"] / "proxy.txt"
        assert json.loads(path.with_suffix(".json").read_text())["url"] == task["facts_source"]
        full = path.read_text()
        facts = " ".join(task["facts"].split())
        assert q[0] in facts and q[1] in facts
        block = proxy.projections(full)
        initial, _, count = retrieve(block, q)
        spans = SPANS.get(n)
        vector, packet, _ = retrieve(block, q, full, spans)
        if initial:
            found.add(n)
        if vector:
            checked.add(n)
            packet = task["facts_source"] + "\n" + packet
            if "--packets" in sys.argv:
                print(packet)
            assert not retrieve(block, ("Other adviser", *q[1:]), full, spans)[0]
            stripped = full.splitlines()
            stripped[spans[1][0]-1] = ""
            assert not retrieve(block, q, "\n".join(stripped), spans)[0]
        if n == 22:
            sibling = tax_check(block, full, q)
        if n == 11:
            assert not retrieve(block, q, full.replace("in millions", "in thousands"), spans)[0]
            assert not retrieve(block.replace("February Projections", "July Projections"), q, full, spans)[0]
        if n == 31:
            assert not retrieve(block.replace("Q2- | Q4", ""), q, full, spans)[0]
        key = reference(n, task)
        print(n, count, len(block), len(packet) if vector else 0, contains(facts, key),
              contains(block, key), initial == key, vector == key)
        assert not initial or initial == key
        assert not vector or vector == key
        if n == 22:
            assert sibling == key
        digest.update(json.dumps([task["id"], facts, full, key, block, initial, packet]).encode())
    assert found == {2, 5, 28, 31} and checked == found | {11}
    print(digest.hexdigest())


def controls():
    simple = """Forecasts
(Amounts in millions) | 2026E | 2027E | 2028E
Unlevered Free Cash Flow(1) | 9 | 8 | 7"""
    q = ("Bank", "Forecasts", "2026E", 2028, "")
    assert retrieve(simple, q)[0] == ["9", "8", "7"]
    for invalid in ("", simple.replace("millions", "thousands"),
                    simple.replace("2026E", "2026A"), simple.replace("2027E", "2028E"),
                    simple.replace("| 8", "| —"), simple + "\n" + simple):
        assert not retrieve(invalid, q)[0]


if __name__ == "__main__":
    controls()
    main()
