# When a familiar exhibit changes the answer

A slide matcher should retain the benchmark, basis and displayed difference alongside the headline. In three selected comparisons with an apparent reversal, two survive rounding using only the component cells. The third requires the printed difference to establish a strict sign under conservative closed bounds.

## Three comparisons with apparent reversals

Each number represents the interval extending half a printed unit in either direction. Bounds include ties. A change crossing zero is conclusive only when neither interval touches zero. These are arithmetic bounds under a nearest-rounding assumption. They do not quantify forecast uncertainty.

| Exhibit pair | Left comparison | Right comparison | Implication |
|---|---:|---:|---|
| WideOpenWest, 2025E management margin less lowest broker | +4.2 to +4.4 pp | −0.6 to −0.4 pp | Management at 45.0% moves from inside the broker range to below it across the two snapshots. |
| TELUS International, 2027E management growth less consensus | −1.1 to −0.9 pp | +0.4 to +0.6 pp | The same 5.6% plan trails one benchmark and leads the other. |
| Mister Car Wash, 2025 revenue less consensus | −$2m to $0m | +$3m to +$5m | The first comparison admits a tie at the boundary. The left column is actual and the right is estimated. |

Mister Car Wash supplies another constraint. Intersecting with its directly printed differences narrows the intervals to −$1.5m through −$0.5m and +$3.5m through +$4.5m. This restores a strict sign change. The left benchmark uses the median and the right uses the mean. Both print $1,053m. The definitions and reporting bases differ, so the two comparisons cannot establish a forecast revision.

## Five other checks

* **Personalis.** The 2034E adjusted EBITDA gap can be zero to $2m. The corresponding 2027E gap is $15m to $17m. Similar endpoints conceal different early losses.
* **ReNew.** Both growth arrows read 4.1%, allowing a gap of up to 0.1 percentage point. The 2035E revenue difference is $2m to $4m. The footnotes also use different currency translations.
* **Baldwin.** Keeping the printed $31.00 target and varying the share price implies approximately 1.01% to 1.08% upside versus 2.41% to 2.48%. A higher target is unnecessary to explain the spread.
* **Sapiens.** The enterprise value and equity value spreads both fall between $31m and $33m. That supports a price-driven explanation. Rounding leaves room for as much as $2m difference between those spreads.
* **European Wax Center.** The FY30 EBITDA gap across plan scenarios is $10m to $12m. Substituting half the full-case EBITDA for the stated 50% case would understate that case by $41.75m to $43.25m.

## Replay and limits

Run `python3 -m scripts.research_pair_rounding` and `python -m pytest -q tests/test_pair_rounding.py`. The program prints the public image identifiers from [the eight reviewed pairs](../../scripts/atlas_extra_pairs.py) and uses manually checked inputs. It assumes independent rounding to bound each comparison, preserves left/right order without assuming chronology, and tests the explicit difference row separately. This purposive sample demonstrates failure modes. It cannot estimate their prevalence or establish a materiality threshold.
