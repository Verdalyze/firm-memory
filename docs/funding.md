# Compare funding across proposals

Run from the checkout with Firm Memory installed. This command uses the standard library, reads one local CSV and prints JSON to standard output. No account or spreadsheet software is required.

```sh
python -m firm_memory.funding examples/funding.csv --units "EUR millions"
```

The synthetic example requires 11 more for the acquisition and fees. The term loan and available cash together rise by 20. The buyer therefore needs 9 less new equity. The output gives a signed effect for each line and shows both scenarios independently.

## Prepare the schedule

Use the header `kind,line,YYYY-MM-DD,YYYY-MM-DD` with two actual dates in increasing order. Keep the same currency, scale and scope across columns. Use nonnegative plain decimal amounts with up to nine digits before the point and three after it. Use unique, single-line labels. The command cannot verify that the units you supply match the source.

| Kind | Include |
| --- | --- |
| `use` | One or more individual cash requirements, such as purchase consideration and fees |
| `source` | Each funding component other than the equity line, including any rollover or preferred issuance |
| `equity` | One line for the reported new equity contribution being explained |
| `total_sources` | One reported sources total including new equity |
| `total_uses` | One reported uses total |

Match equivalent line items by economic purpose. Keep a repaid loan separate from a newly issued loan. Use zero only for a confirmed absence. Resolve missing amounts before running. Exclude subtotals, undrawn revolver capacity, and minimum cash already reflected in available cash.

## Read the checks

Each additional unit of uses raises implied equity by one. Each additional unit of other sources lowers it by one. The residual is the stated equity change less the sum of those signed effects. Decimal results are strings for exact interchange.

Exit 0 requires positive uses on each date, equal line sums on both sides, agreement with both reported totals and a zero bridge residual. Exit 1 prints the differences for review, even if rounding could explain them. Each difference is calculated as the first quantity in its name minus the second. Identical gaps in both periods can leave the residual at zero, so always check `balanced`. Invalid input exits 2. Keep inputs and redirected reports inside your firm's approved storage.

## Research check

In a local replay, four columns of one public bank schedule were each compared with the next dated proposal, using the two reviewed PowerPoint tables and their original filings. Two cases balanced. One produced a one-unit difference in sources consistent with display rounding. Another had a three-unit difference in uses that exceeded the rounding allowance. Only the base column represented the earlier proposal. The other three were illustrative price cases. This checks reconciliation on one transaction and does not test automatic line matching.
