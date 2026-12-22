"""Development screen for numeric discrepancies on public chart pages. Offline OCR only."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
import re
import subprocess

from numeric_coverage_transfer import pages, coverage, scan
from reference_density import tsv_words


AMOUNT = re.compile(r"(?<![\w.])(?P<open>\()?(?P<minus>[-−])?(?P<dollar>\$)?"
                    r"(?P<value>\d{1,3}(?:,\d{3})+|\d+)(?P<decimal>\.\d+)?"
                    r"(?P<suffix>[%x])?(?(open)\))(?!\w)")


def amounts(text):
    out = set()
    for m in AMOUNT.finditer(text):
        unit = (m["dollar"] or "") + (m["suffix"] or "")
        if not unit and "," not in m["value"] and not m["decimal"]:
            continue
        sign = "-" if m["open"] or m["minus"] else ""
        value = m["value"] + (m["decimal"] or "")
        out.add((unit, sign, value))
    return out


def alerts(source, ocr):
    original, read = amounts(source), amounts(ocr)
    extra, absent = sorted(original-read), sorted(read-original)
    candidates = []
    for unit, sign, value in absent:
        digits = value.replace(",", "").replace(".", "")
        if len(digits) < 3:
            continue
        if "," in value:
            for i in range(1, len(value)):
                broken = value[:i] + " " + value[i:]
                if re.search(r"(?<![\d,.])" + re.escape(broken) + r"(?![\d,.])", source):
                    candidates.append(("split", broken, value))
                    break
        for u, s, v in extra:
            if u != unit:
                continue
            if v == value and s != sign:
                candidates.append(("sign", s+unit+v, sign+unit+value))
            elif s == sign and v != value and v.replace(".", "") == value.replace(".", ""):
                candidates.append(("decimal", unit+v, unit+value))
            elif (s == sign and len(v) == len(value) and v.find(".") == value.find(".")
                  and sum(a != b for a, b in zip(v, value)) == 1):
                candidates.append(("amount", unit+v, unit+value))
    left = Counter(a for _, a, b in candidates)
    right = Counter(b for _, a, b in candidates)
    return [(k, a, b) for k, a, b in candidates if left[a] == right[b] == 1]


def challenges(source, ocr):
    # Plant at most one discrepancy per type, at the first shared unambiguous token.
    # Return (count warned at 80%, exact proposed correction found).
    results = {}
    original, read = amounts(source), amounts(ocr)
    common = original & read
    for m in AMOUNT.finditer(source):
        token = m[0]
        if not amounts(token) & common or source.count(token) != 1:
            continue
        value = m["value"] + (m["decimal"] or "")
        if len(re.sub(r"\D", "", value)) < 3 or not (m["dollar"] or m["suffix"]):
            continue
        unit = (m["dollar"] or "") + (m["suffix"] or "")
        if m["minus"] or m["open"]:
            mutations = [("removed", token.strip("()−-"), ("sign", unit+value, "-"+unit+value))]
        else:
            changed = value[:-1] + str((int(value[-1]) + 1) % 10)
            mutations = [("added", "("+token+")", ("sign", "-"+unit+value, unit+value)),
                         ("amount", token.replace(value, changed), ("amount", unit+changed, unit+value))]
        for kind, altered, expected in mutations:
            if kind in results or amounts(altered) & (original | read):
                continue
            trial = source[:m.start()] + altered + source[m.end():]
            c = coverage(trial, ocr)
            results[kind] = (c["source_distinct"] < 0.8*c["ocr_distinct"], expected in alerts(trial, ocr))
    return results


def measure(item):
    issuer, (_, image, number, source) = item
    ocr = scan(image.read_bytes())
    counts = coverage(source, ocr)
    a, b = counts["source_distinct"], counts["ocr_distinct"]
    found = alerts(source, ocr)
    repeat = []
    if found and b >= 8 and a >= 0.8*b:
        second = subprocess.run(["tesseract", str(image), "stdout", "--psm", "6", "tsv"],
                                capture_output=True, check=True, timeout=60,
                                env=dict(os.environ, OMP_THREAD_LIMIT="1"))
        repeat = sorted(set(found).intersection(alerts(source, tsv_words(second.stdout.decode()))))
    tests = challenges(source, ocr) if b >= 8 and a >= 0.8*b else {}
    return issuer, number, a, b, found, repeat, tests


def replay():
    sample = [(issuer, item) for issuer, pool in sorted(pages().items()) for item in sorted(pool)[:8]]
    digest = sha256("".join(key for _, (key, *_) in sample).encode()).hexdigest()
    assert digest == "78b34c96e5b12352b89ade8c7d1a55d38568466370c1cf5672eb702370cbe630"
    with ThreadPoolExecutor(4) as workers:
        rows = list(workers.map(measure, sample))
    reviewed = {1, 16, 20, 61, 63, 66, 67, 76, 81, 82, 86, 108, 134}
    graded, flags, challenge, kept = Counter(), Counter(), Counter(), Counter()
    eligible = set()
    flagged = set()
    for i, (issuer, page, a, b, found, repeat, tests) in enumerate(rows, 1):
        if b < 8 or a < 0.8*b:
            continue
        eligible.add(i)
        challenge.update((kind, *values) for kind, values in tests.items())
        if found:
            flagged.add(i)
            flags.update(k for k, _, _ in found)
            kept.update(k for k, _, _ in repeat)
            if i in reviewed:
                graded.update(k for k, _, _ in found)
            print(i, issuer, page, a, b, Counter(k for k, _, _ in found), len(repeat))
    print("eligible", len(eligible), "flags", len(flagged), flags, "review", graded, "repeat", kept)
    print("challenges: kind, count alert, exact flag", challenge)
    assert reviewed <= flagged and graded == Counter(split=13, decimal=9, amount=12)
    assert {i for i, row in enumerate(rows, 1) if row[5]} == {67, 108}
    assert all(kind == "split" for kind, _, _ in rows[66][4])
    print("digest", sha256(json.dumps(rows).encode()).hexdigest())


def controls():
    base = "1,234,567 ($18.25) 12.3% 8.3x 17.0% $12.00 $14.68 $55.72"
    assert not alerts(base, base)
    assert not alerts(base, " ".join(reversed(base.split())))
    assert not alerts("$11.00 $13.00", "$12.00")  # ambiguous pairing
    for kind, change in [
        ("split", base.replace("1,234", "1 ,234")),
        ("split", base.replace("1,234", "1,23 4")),
        ("sign", base.replace("($18.25)", "$18.25")),
        ("amount", base.replace("$14.68", "$14.78")),
        ("decimal", base.replace("12.3%", "123%")),
    ]:
        assert coverage(change, base)["status"] == "no_count_warning"
        assert [r[0] for r in alerts(change, base)] == [kind]


if __name__ == "__main__":
    controls()
    replay()
