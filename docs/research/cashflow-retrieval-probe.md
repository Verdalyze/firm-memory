# Can a short proxy excerpt supply the missing cash flows?

**Five of seven** mapped DCF pages have an exact forecast series with a supporting proxy note. The archived facts contained none of the seven full sequences. A simple search for matching numbers in the projection extracts finds six, including one unsafe attribution. This is an exploratory source audit on known examples, 22 December 2026. No new model calls, slides, renders or reviews.

## What changed

Used the seven rendered DCF assignments from the [panel loss audit](panel-loss-probe.md). The comparison unit is a deal. Success requires a single complete sequence in period order, in millions, on the requested basis. The key is the visually checked bank transcription from that audit, excluding terminal columns and the IHS December 2025 column. Each original proxy URL must equal the archived facts source.

1. Read the DCF paragraphs in the archived facts and manually specify adviser, forecast vintage, period grid and any ownership or tax restriction. The retrieval function gets those labels and the [existing projection extract](../../src/firm_memory/proxy.py). No bank amounts, reference images, rubric, spec or target sequence enter the search. Require a matching caption, unit near the header, forecast periods and row label. Check the explicitly attributed tax basis. Hold missing and ambiguous rows.
2. The first implementation returned three matches. It missed the Utz summary caption. Accepting “Summary of the Projections” as a caption brought the count to four. KORE still lacked a unit near its projected years. The extractor drops a prose line containing the unit.
3. In the follow-up, use reviewed line ranges in the same archived proxy for the caption, units, years, linked footnote and adviser. Check that the labeled row and every cell also occur between those anchors. Keep the URL, line references, complete linked definition and dated period values in the packet. The fifth series comes from KORE's February table. Line 1339 establishes millions and line 1077 ties that vintage to Rothschild. The 2025 actual column and blank CAGR stay out.

| Task and deal | Candidate rows | Extract only, after caption fix | With original note | Packet characters | Reason or scope |
|---|---:|---|---|---:|---|
| 2 Select Medical | 1 | Match | Match | 459 | Goldman Sachs, 2026–35 |
| 5 IHS | 2 | Match | Match | 897 | February 2026 forecasts, excluding the earlier November case |
| 11 KORE | 3 | Hold | Match | 791 | February projections, 2026–29 |
| 16 Spark / Baldwin | 0 | Hold | Hold | — | No disclosed UFCF row in the extract |
| 22 Clearwater | 3 | Hold | Hold | — | Excluding tax attributes conflicts with the named adviser |
| 28 Mister Car Wash | 1 | Match | Match | 913 | January 2026 standalone inputs, adviser calculation |
| 31 Utz | 2 | Match | Match | 572 | Class A share, Q2–Q4 2026 then 2027–31 |

The five packets cover 30 of 41 forecast amounts. Their source extracts range from 5,571 to 11,818 characters. Character counts include the URL and exclude the archived opinion excerpt. They measure additional context only. The five matches establish printed values and source links. A full reconciliation of every assumption or a sensitivity grid would require more evidence.

## Adversarial checks

**Clearwater.** The [proxy](https://www.sec.gov/Archives/edgar/data/1866368/000119312526146311/d49219ddefm14a.htm) describes PJT separately valuing annual tax savings. This implies a search for operating cash flows excluding those benefits to avoid counting them twice. Forecast note 7 gives PJT the series net of tax attributes in current tax expense. Note 8 assigns the series excluding the benefits to J.P. Morgan. Changing only the requested adviser to J.P. Morgan releases the series that matches the PJT page exactly. Keeping PJT and dropping the exclusion releases the other series. **Hold both for reconciliation** before attributing the standalone operating row to PJT.

As a cross-check, subtract the exclusive series and management's annual tax benefits from the inclusive series. For 2026–30 the residuals are −1, 0, 0, 0 and −1 million dollars. This is consistent with rounded disclosures. The arithmetic cannot determine which dated workbook the adviser used.

**Spark.** The [proxy](https://www.sec.gov/Archives/edgar/data/1781755/000114036126044248/ny20082659x6_defm14a.htm) describes the six-month stub and the operating assumptions. The extract has full-year EBITDA and separate tax savings schedules. Neither supplies the requested free cash flow series. Recovery by direct row retrieval is impossible from that extract. Whether independent calculations or another filing could supply it remains open.

Five wrong-adviser substitutions and five removals of the linked note anchor were rejected. Removing KORE's units or changing its vintage and dropping the Utz stub also failed. A synthetic intact row passed. Missing source, thousands, actuals, repeated years, a blank amount and duplicate rows failed. The original panel audit reproduced its archived digest. The initial synthetic test failed before the retrieval function existed.

## Limits and reproduction

This is development data. The earlier audit exposed the outcomes. The queries, normalization of split rows and line ranges were written after seeing these filings. The proxy can contain later opinion updates and adviser calculations. A numerical match cannot establish availability on the book date. Matching a name in a reviewed note or caption cannot exclude unrelated mentions, stale definitions or a changed case elsewhere. The parser handles the observed positive whole-million rows. The test does not cover signed or decimal amounts. No independent holdout, banker judgment, generation gain or blind comparison follows from seven selected deals.

Keep this as an offline diagnostic. Before changing the prompt, freeze the selection rules and try unseen transaction families with independently reviewed dates, cases and adviser assignments. Test generation separately.

Run from the repository root with the ignored archive and Python 3.13.14. Use `--packets` only for local inspection. The probe checks the expected matches and prints a SHA-256 over task IDs, normalized facts, full proxies, keys, extracts, initial selections and final packets.

```sh
.venv/bin/python scripts/panel_loss_probe.py
.venv/bin/python scripts/cashflow_retrieval_probe.py
.venv/bin/pytest -q tests/test_proxy.py
```

Two runs agreed on `8dd313432594bd3c62bf2ab775b5061dd4d51abdcda65ccc931ef0eee75d44d2`. All 21 proxy tests passed.
