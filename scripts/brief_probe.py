"""Synthetic transport probes, independent of any provider or workbook."""
import itertools
import json
from collections import Counter
from io import StringIO

from firm_memory.chart_mcp import read_brief


def probe():
    counts = Counter()
    for units, timing, title in itertools.product(
        ("fraction","number","usd_m"), ("snapshot","effective"),
        ("Forecast comparison", "Évolution de la marge", "A & B < Q4", "売上高予想")):
        obj = dict(title=title, units=units, timing=timing)
        raw = json.dumps(obj)
        valid = dict(plain=raw, spaced="\n"+raw+"\n", compact=json.dumps(obj,separators=(",",":")),
                     utf8=json.dumps(obj, ensure_ascii=False), sorted=json.dumps(obj, sort_keys=True),
                     bom="\ufeff"+raw, fenced="```json\n"+raw+"\n```", bare="```\n"+raw+"\n```")
        invalid = dict(prose="Here is your chart\n"+raw, trailing=raw+"\nExplanation",
                       twice=raw+raw, nested=json.dumps(raw), duplicate='{"title":"x",'+raw[1:],
                       path=json.dumps(dict(obj,path="private.xlsx")), cells=json.dumps(dict(obj,rows=[[1]])),
                       timing=json.dumps(dict(obj,timing="effective" if timing=="snapshot" else "snapshot")),
                       units=json.dumps(dict(obj,units="number" if units!="number" else "fraction")),
                       unclosed="```json\n"+raw, extra="```json\n"+raw+"\n```\n"+raw,
                       array=json.dumps([obj]), null="null", empty="{}", oversized=raw+" "*4100)
        for expected, cases in [(True, valid), (False, invalid)]:
            for key, payload in cases.items():
                try:
                    result = read_brief(StringIO(payload), units, timing)
                except ValueError:
                    accepted = False
                else:
                    assert result == title
                    accepted = True
                counts[expected,accepted] += 1
                if expected != accepted:
                    counts[key] += 1
    return counts


if __name__ == "__main__":
    print(probe())
