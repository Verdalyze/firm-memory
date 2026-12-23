# Can a reader recover the answer from a new exhibit?

Exploratory, 23 December 2026. The preceding [planning test](independent-choice-transfer.md) left open whether a decision survives rendering. Here the primary check is whether every requested lookup or comparison, including qualifications and calculation basis, can be recovered from a standalone PDF page. The handoff might improve explanations. Equally, a precise reader question might be sufficient. A correct leader with an unsupported reason or a lost lookup counts against the intervention.

## Inputs and boundaries

- [Priority Technology Holdings](https://www.sec.gov/Archives/edgar/data/1653558/000121390026114469/ea030984401ex99-c10.htm), Barclays, Project Prism, September 2026. Image 9 of 26, printed page 5. Use the segment financials and Treasury concentration. Products, acquisitions and float are outside the questions.
- [Greenfire Resources filing](https://www.sec.gov/Archives/edgar/data/1966287/000121390026123393/ea031294901ex99-cv.htm), CIBC, Project Angus, 8 November 2026. Image 32 of 55, printed page 31. Use the Stallion research estimates as of 6 November, excluding the separate historical, ratings and premium graphics. The filing company and the subject of the analyst estimates are distinct.

Purposive selection for two different missing fields among local public 2026 books. No claim of unseen families across the repository. The evaluator retained full extracted books and checked the mapped SEC images. Two separate OpenAI author contexts each received identical original page text, verified associations including broker identities from the marks, and four scoped questions. No example retrieval, bank images or branding in either draft. B also received the [experimental handoff](question-first-handoff.md). Plain text identities replace logos for this exercise. Each author had one draft, 150 seconds requested, ReportLab, Helvetica family and a 960 by 540 point canvas. A single evaluator knew the arms and the answers. Author variation is confounded with treatment. These are descriptive checks, separate from historical blind runs. Reader time, banker preference, editable objects and workbook integrity were not measured.

## Independent reconciliation

Prism has 18 segment fields including an absent pro forma rate. Published growth and pro forma growth answer different questions. Payables leads at 23% on the former. Treasury leads the two disclosed pro forma rates at 12% against 6%. Treasury's 83% of billed clients uses the July ending balance. Its 85% of new enrollments uses year to date through July. Both concern CFTPay's top two subscribers. Merchant leads revenue by $456m ($699m less $243m). Treasury leads adjusted EBITDA by $71m ($191m less $120m). Their respective bank margins are 17% and 78%. Retain the bank's corporate and IT exclusion for margins and shares. Rounded inputs cannot establish every unrounded margin.

Stallion has eight targets and cash flow pairs but only seven production pairs. The bank's 2027E production average is 142.7 Mboe/d. The seven displayed values average 142.643, which rounds to 142.6. Retain the published figure as a bank lookup and flag the unresolved difference. At the inclusive 150 threshold five brokers qualify. TD Cowen's $2,036m less $1,300m gives $736m versus National Bank's $1,996m less $1,350m giving $646m. BMO's $691m misses the production floor. RBC qualifies exactly. Jefferies cannot be classified from production.

## Results

All four eligible tasks per arm were assigned, rendered and visually checked against the bank pages. Model assessment of recoverability follows.

| Transaction | A facts | B with guidance | What changed |
| --- | --- | --- | --- |
| Prism | 2/2 | 2/2 | Both preserved all 18 fields, both time bases and the missing rate. A used equally long bars for 23% and 12% in adjacent panels. Labels were correct but lengths invite a false comparison. B shared a scale and supplied the 12% tie condition. |
| Angus | 2/2 | 2/2 | Both preserved eight broker rows, five published averages and the missing estimates. Both showed the $40m cash flow and $50m capex advantages. B also quantified BMO's shortfall. Neither flagged the average discrepancy. |

The paired difference is zero in each of two families. No inference about speed, preference or equivalence follows. A added context to both headings. B kept it in the source lines. The scored drafts remain unchanged. Outside scoring, both authors added the average caveat and A restored the exact headings and common scales. Reinspection confirmed the changes. PyMuPDF found no words beyond the canvas on any of the 18 author pages including revisions. This check cannot establish chart accuracy.

### Changing the question and corrupting the answer

Both authors separately revised only the Angus comparison with a 75-second budget and a new inclusive floor of 150.3. Both revisions passed (1/1 each). Three qualify, including ATB Cormark at equality. TD Cowen still wins. CIBC now comes second at $557m ($1,855m less $1,298m). The $179m gap reflects $181m more cash flow **less** $2m more capex. Neither carried over the old capex advantage.

The evaluator then switched National Bank and TD Cowen production values on copies of both revised PDFs. Both retained identical word multisets. Comparing broker and production together exposed both corruptions and accepted both intact controls. Visual inspection confirmed the resulting impossible eligibility labels. This was a targeted demonstration on known rows, not an independent detector benchmark.

### Two fresh readers

An exploratory follow-up used Python `random.Random(20261223)` to select arm A from A/B and shuffle intact and switched versions of its revised page. Run `uv run --with pymupdf python eval/readers.py` locally to reproduce assignment and 1440 × 810 images. Two fresh OpenAI contexts received one numbered image each and the same question about ranking, production evidence, gap, signed contributions and limitations. Neither saw the ledger, author assignment or perturbation instructions. Both responded.

- Reader 1, switched. The reader flagged the reversed eligibility labels (1/1 conflict detected). Applying the threshold to the displayed rows gave National Bank at 150.4 ahead of CIBC at 155.1 by $89m ($646m less $557m). The reader correctly declined to decompose this gap because National Bank’s inputs were absent and identified the displayed bridge as TD Cowen versus CIBC. The proposed winner and gap disagree with the source (0/1 ledger matches). The reader could see a contradiction but could not establish which field to trust.
- Reader 2, intact. The reader recovered TD Cowen at 150.4 ahead of CIBC at 155.1, the $179m gap and both signed contributions (+$181m and −$2m), matching the source (1/1). The reader also identified ATB at equality and Jefferies as unknown.

Both readers reasoned consistently from the production rows. A conflict warning alone left an incorrect winner in the answer. Keep the handoff experimental. Next test a fresh deal where the status column alone changes, with a separate row for the equality boundary. Score conflict detection, deferral pending verification and source agreement separately. One model reader per version cannot isolate reader differences or estimate human performance.

Local files under ignored `corpus/research/rendered-choice/` include `facts.txt`, `eval/{258,269}.json`, `eval/update.txt`, and `{a,b}/{v1,v2,corrected}.pdf`. Reproduce in each arm directory with `uv run --with reportlab python draft.py`, then `revision.py` and `corrected.py` in the same environment. From the experiment root run `python3 eval/check.py`, `uv run --with pymupdf python eval/render.py` and `uv run --with pymupdf python eval/swap.py`.
