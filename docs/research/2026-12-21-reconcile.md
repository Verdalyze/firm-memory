# Can five prices share one earnings estimate?

A sensitivity row can fail even when every cell passes a rounding check. In two open-reference bank books, checking the full row caught five additional one-digit edits. Ten other edits remained possible given the precision on the page. A reviewer still needs the source to resolve those cases.

## Books and scope

I used the local filed exhibits and extracted every page with the [reference workflow](../reference-book.md). I checked the selected rows, prices and labels against the original images. The two five-column tables were chosen because they expose both the denominator and several outputs. This is a development sample with known layouts. No generated slides or historical blind scores enter the experiment.

* [IHS Holding, J.P. Morgan, August 28, 2025, exhibit 99(c)(2)](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c2.htm), image 3 of 34. Seven premium rows in the left table, including both 90-day VWAP definitions. The management estimates are as of August 22. The first column is the current quote. The firm value bridge and right-hand matrices are outside this check.
* [Bowhead Specialty, KBW materials for American Family, March 13, 2026, exhibit 99(c)(10)](https://www.sec.gov/Archives/edgar/data/2002473/000114036126034886/ny20080231x2_ex-c10.htm), image 13 of 26. Current price as of March 11, two book value rows and two EPS rows. The text layer says page 12. The visible footer says 13, consistent with image order. The equity purchase price and cash outlay need separate assumptions.

## What the arithmetic can establish

Hold the column prices fixed. Treat each displayed denominator and output as rounded to nearest with a half-unit allowance on either side of its last digit. Include ties at both boundaries to avoid assuming a rounding convention. For a premium convert percentage points to a ratio by adding one to the decimal return. A multiple already is a ratio.

For price P and positive ratio interval [a, b], the underlying denominator must fall in [P/b, P/a]. Compare each interval with the displayed denominator's interval, then intersect all six intervals using rational arithmetic. An empty intersection sends the row to review. This requires only the candidate row and its headers. There is no separately supplied target value.

For example, changing the Bowhead premium at $28 from 25.3% to 25.4% requires a base price at most $28 / 1.2535, about $22.3375. The $32 column at 43.2% requires at least $32 / 1.4325, about $22.3386. Both could separately round to $22.34. They cannot describe the same price.

## Controlled changes

All 12 original rows were feasible. For each, independently swap each neighboring pair once, then independently move each output up and down by one displayed increment. Each trial starts from the original. The increment ranges from one percentage point on IHS to 0.01x on Bowhead book values. Swaps preserve the set of printed numbers.

| Book | Adjacent swaps flagged by either method | Single increments flagged per cell | Single increments flagged jointly |
| --- | ---: | ---: | ---: |
| IHS | 28/28 | 63/70 | 63/70 |
| Bowhead | 20/20 | 42/50 | 47/50 |
| Total | 48/48 | 105/120 | 110/120 |

The seven IHS misses include a 15% to 16% change at $7.50 against the 30-day VWAP. The original row requires a VWAP of roughly $6.49351 to $6.495. A slightly lower VWAP also displays as $6.49 and permits 16%. Bowhead misses were the $32 premium, $34 over 2026 EPS and $26 over 2027 EPS. For instance, $34 divided by displayed EPS of $2.69 suggests 12.6x, yet the original 12.7x is feasible for EPS between $2.685 and about $2.68775. Replacing the original with 12.6x on arithmetic alone would discard legitimate precision.

The trial counts are dependent, including two identical Bowhead book value rows. They measure sensitivity to these edits only. Consistent changes to every column, swapped labels, wrong dates or an incorrect economic definition can survive. A flag can also reflect an imprecise header or extraction error. Inspect the image and recover unrounded inputs before correcting any figure.

## Local replay

From the repository root with both original exhibit folders and local page images present, run

```sh
python -m pytest -q tests/test_reconcile.py
python -m scripts.research_reconcile
```

The script writes full packets with source and image hashes and separate per-trial audit JSON under ignored `corpus/research/reconcile/`. Column numbers start at one and swaps identify the left column. The reader is specific to the two inspected layouts. For another book, verify the row mapping and whether the prices are exact before using the arithmetic.
