"""Recompute finite DCF components on the five supported development cases only."""
from hashlib import sha256
import json
from math import isclose
import re
import sys

from cashflow_query_probe import extract, vetted
from cashflow_retrieval_probe import SPANS
from panel_loss_probe import ROOT, RUN
from firm_memory import proxy, tasks


# Reviewed one-based proxy.txt spans: opinion, revenue, adjusted EBITDA.
LINES = {
    2: ((1192, 1192), (1682, 1702), (1703, 1723)),
    5: ((972, 972), (882, 892), (893, 903)),
    11: ((1617, 1617), (1361, 1366), (1387, 1392)),
    28: ((2920, 2928), (3712, 3726), (3814, 3829)),
    31: ((1510, 1510), (1799, 1811), (1812, 1824)),
}


def timing(opinion, adviser):
    rates = re.findall(r"discount rates (?:ranging from|from|of) ([\d.]+)% to ([\d.]+)%", opinion)
    if (adviser in opinion and "mid-year" in opinion and "year-end convention" not in opinion
            and len(rates) == 1):
        return tuple(map(float, rates[0]))


def pv(flows, rate, first):
    return sum(value / (1 + rate/100)**(i + first) for i, value in enumerate(flows))


def ratio(a, b, offset=0):
    # Feasible range when the two disclosed inputs are rounded to whole millions.
    return tuple(100*((a + delta)/(b - delta) - offset) for delta in (-0.5, 0, 0.5))


def numbers(lines, start, end):
    values = []
    for line in lines[start-1:end]:
        token = line.strip().replace("$", "").replace(",", "")
        if re.fullmatch(r"\d+|\(\d+\)", token):
            values.append(int(token.replace("(", "-").replace(")", "")))
    return values


def operating(n, lines, count, spans):
    sales, ebitda = (numbers(lines, *span) for span in spans)
    assert "Revenue" in lines[spans[0][0]-1] or "Net Sales" in lines[spans[0][0]-1]
    assert "EBITDA" in " ".join(lines[spans[1][0]-1:spans[1][0]+1])
    assert len(sales) == len(ebitda) == count + {11: 1, 28: 2}.get(n, 0)
    margins = [ratio(e, s) for s, e in zip(sales[-count:], ebitda[-count:], strict=True)]
    # Use 2025 actuals where present. Never compare the Utz stub with a full year.
    base = sales[-count-1:] if n in (11, 28) else sales[-count:]
    if n == 31:
        base = base[1:]
    growth = [ratio(a, b, 1) for a, b in zip(base[1:], base[:-1], strict=True)]
    return sales[-count:], ebitda[-count:], margins, growth


def score(n, ref, operating_rows):
    sales, ebitda, margins, growth = operating_rows
    head = re.split(r"Adj\. EBITDA|Adjusted EBITDA|EBITDA \(post-IFRS\)", ref, maxsplit=1)
    head[0] = re.split(r"Total [Rr]evenue|Revenue|Net Sales", head[0], maxsplit=1)[1]
    start = 2 if n == 5 else 0
    for part, values in zip(head, (sales, ebitda), strict=True):
        dollars = re.findall(r"\$([\d,]+)", part.split("%")[0])
        assert [int(x.replace(",", "")) for x in dollars[start:start+len(values)]] == values
    result = []
    targets = []
    for part, rows, skip in ((head[1], margins, start), (head[0], growth, {5: 2, 31: 1}.get(n, 0))):
        if n == 28:
            skip += 1  # end-of-row CAGR precedes annual rates in the transcription
        displayed = list(map(float, re.findall(r"(\d+\.\d+)%", part)))[skip:skip+len(rows)]
        targets.append(displayed)
        comparisons = list(zip(rows, displayed, strict=True))
        exact = sum(round(point, 1) == key for (_, point, _), key in comparisons)
        feasible = sum(lo <= key+0.05 and hi >= key-0.05 for (lo, _, hi), key in comparisons)
        result.append((exact, feasible, len(rows)))
    return result, targets


def jointly_possible(rows, targets, prior):
    # Intersect feasible sales ranges with both the EBITDA margin and previous sales.
    sales, ebitda, _, _ = rows
    margins, growth = targets
    previous = (prior-0.5, prior+0.5) if prior else None
    for i, (s, e, m) in enumerate(zip(sales, ebitda, margins, strict=True)):
        low = max(s-0.5, 100*(e-0.5)/(m+0.05))
        high = min(s+0.5, 100*(e+0.5)/(m-0.05))
        j = i - (len(sales) - len(growth))
        if j >= 0:
            low = max(low, previous[0]*(1+(growth[j]-0.05)/100))
            high = min(high, previous[1]*(1+(growth[j]+0.05)/100))
        if low > high:
            return False
        previous = low, high
    return True


def bridge(n, lines, flows, ebitda, opinion):
    if n == 2:
        source = [numbers(lines, a, b) for a, b in ((1829, 1849), (1850, 1870), (1871, 1894),
                                                   (1895, 1915), (1916, 1936), (1937, 1957))]
        rebuilt = [sum(x) for x in zip(*source, strict=True)]
        return [a-b for a, b in zip(rebuilt, flows, strict=True)]
    if n == 31:
        # The operating note gives one asset sale in the stub and zero thereafter.
        groups = re.split(r"\([1-7]\) ", lines[1855])[1:]
        # One share-based compensation amount omits the dollar sign. Exclude four-digit years.
        adjustments = [[int(v) for v in re.findall(r"\b\d{1,3}\b", group)] for group in groups]
        assert len(groups) == 7 and "Proceeds from Asset Sales" in groups[1]
        sale, zero = adjustments[1]
        assert zero == 0
        adjustments[1] = [-sale] + [zero]*(len(flows)-1)
        rebuilt = [a - sum(deductions) for a, *deductions in zip(ebitda, *adjustments, strict=True)]
        operating = numbers(lines, 1825, 1837)
        weight = float(re.search(r"(\d+\.\d+)% throughout", lines[1856])[1])/100
        debt, cash, nol = map(float, re.findall(r"\$([\d.]+)", lines[1854].rstrip(".")))
        assert "100% of the estimated net present value" in opinion
        return ([a-b for a, b in zip(rebuilt, operating, strict=True)],
                [round(a*weight)-b for a, b in zip(operating, flows, strict=True)],
                (-debt*weight, cash*weight, nol))
    if n == 28:
        return net_debt(opinion)


def net_debt(opinion):
    match = re.search(r"estimated net debt \(\$(\d+) million of debt including finance leases less "
                      r"\$(\d+) million of cash\) as of December 31, 2025", opinion)
    if match:
        debt, cash = map(float, match.groups())
        return debt - cash


def sibling_controls(lines, opinion, adviser, debt):
    fee_note = " ".join(lines[2972:2974])
    fee = float(re.search(r"aggregate fee of \$([\d.]+) million", fee_note)[1])
    assert net_debt(fee_note) is None and net_debt(fee_note + opinion) == debt
    assert net_debt(opinion.replace("of cash", "of fees")) is None
    assert net_debt(opinion.replace("December 31, 2025", "December 31, 2024")) is None
    sibling = " ".join(lines[3265:3272])
    assert "BofA Securities" in sibling and "year-end convention" in sibling
    assert timing(sibling, adviser) is None and timing(opinion + sibling, adviser) is None
    print("unsupported fee addition would raise net debt by", fee)


def replay():
    ids = json.loads((RUN / "run.json").read_text())["tasks"]
    by_id = {t["id"]: t for t in tasks.load_tasks(ROOT)}
    digest = sha256()
    for n, (scope, *spans) in LINES.items():
        task = by_id[ids[n-1]]
        path = ROOT / "edgar" / task["accession"] / "proxy.txt"
        assert json.loads(path.with_suffix(".json").read_text())["url"] == task["facts_source"]
        full = path.read_text()
        lines = full.splitlines()
        query, date = extract(task["facts"], task["bank"])
        assert query and date
        flows = list(map(int, vetted(proxy.projections(full), full, query, SPANS[n], date)))
        assert flows
        rows = operating(n, lines, len(flows), spans)
        opinion = " ".join(" ".join(lines[scope[0]-1:scope[1]]).split())
        assert opinion in " ".join(task["facts"].split())
        rates = timing(opinion, query[0])
        assert bool(rates) == (n in (2, 11, 28))
        assert not timing(opinion.replace("mid-year", "year-end"), query[0])
        values = [(r, pv(flows, r, 0.5), pv([0.5]*len(flows), r, 0.5), pv(flows, r, 1))
                  for r in rates or ()]
        assert all(mid - end > error for _, mid, error, end in values)
        adjustments = bridge(n, lines, flows, rows[1], opinion)
        ref = json.loads((ROOT / task["slide"]).with_suffix(".json").read_text())["text"]
        result, targets = score(n, ref, rows)
        prior = numbers(lines, *spans[0])[0:-len(flows)]
        joint = jointly_possible(rows, targets, prior[-1] if prior else None)
        assert joint == (n != 28)
        candidate = prior[0] if prior else None
        assert jointly_possible(rows, targets, candidate)
        targets[0][0] += 1  # A one-point error must fail even under favorable rounding.
        assert not jointly_possible(rows, targets, candidate)
        print(n, result, "joint", joint, "rate, mid, error, year-end", values, adjustments)
        if "--details" in sys.argv:
            print("sales, adjusted EBITDA, margin bounds, growth bounds", rows)
        if n == 28:
            print("2025E vs actual", [ratio(rows[0][0], b, 1) for b in prior])
            sibling_controls(lines, opinion, query[0], adjustments)
        if n == 31:
            expected = [int(re.findall(r"\(?(\d+)\)?$", line)[0]) for line in ref.splitlines()
                        if line.startswith(("(-) Debt as of", "(+) Cash as of", "(+) NPV of NOLs"))]
            assert [round(abs(x)) for x in adjustments[-1]] == expected
        digest.update(json.dumps([task["id"], full, ref, rows, result, joint, values, adjustments]).encode())
    print(digest.hexdigest())


def controls():
    assert timing("Bank discount rates of 8% to 10%", "Bank") is None
    assert timing("Bank mid-year convention and discount rates of 8% to 10%", "Bank") == (8, 10)
    assert isclose(pv([110], 10, 1), 100)
    assert pv([110], 10, 0.5) > 100


if __name__ == "__main__":
    controls()
    replay()
