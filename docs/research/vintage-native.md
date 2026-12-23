# Native workbooks and attributable offer analysis

Exploratory source audit, 23 December 2026. We screened first-party 2025–26 material for the [selected adviser roster](reference-firms.md). Separate issuer financial disclosure, bank-prepared analysis within an offer filing and editable advisory presentations. This expands the available evidence without changing any frozen panel or approved firm library.

## Native packages

Of 35 file candidates in the four series groups below, 17 passed for spreadsheet research. This denominator excludes search results without an identifiable file. No publicly downloadable editable PowerPoint qualified in this sample.

| Publisher and source | Candidates | Kept | Visible sheets | Reason for exclusions |
|---|---:|---:|---:|---|
| [Morgan Stanley financial supplements](https://www.morganstanley.com/about-us-ir/earnings-releases) | 7 | 2 | 32 | Five legacy XLS editions through 2026Q1 |
| [RBC regulatory and financial supplements](https://www.rbc.com/investor-relations/financial-information.html) | 16 | 8 | 400 | Seven financial supplements in V01 and their continuation. Retained Pillar 3 only |
| [BNP Paribas quarterly series](https://invest.bnpparibas/en/search/reports/documents/results) | 9 | 7 | 94 | Two restatements covering overlapping periods |
| J.P. Morgan Asset Management, Guide to the Markets | 3 | 0 | 0 | Protected PowerPoint routes left unopened |

Confirmed package hashes and first-sheet fiscal labels. The [Morgan Stanley Q3 link](https://www.morganstanley.com/content/dam/msdotcom/en/about-us-ir/finsup3q2026/finsup3q2026.xlsx) was labeled XLS but yielded native XLSX. Its [results release](https://www.morganstanley.com/content/dam/msdotcom/en/about-us-ir/shareholder/3q2026.pdf) is dated October 14 for the quarter ended September 30. [RBC Q4](https://www.rbc.com/investor-relations/_assets-custom/data/2026q4pillar3-quantitative-tables.xlsx) ends October 31 with a [December 3 release](https://www.rbc.com/investor-relations/_assets-custom/pdf/2026q4release.pdf). Use package announcement dates for Morgan Stanley and RBC and publisher archive dates for BNP. File upload dates remain unverified.

All 526 sheets were visible. XML inspection found no worksheet protection or native chart parts. Morgan Stanley and RBC had zero worksheet formula tags. BNP had 586, of which 547 were in 2026Q2, and eight external workbook link parts. No formulas were evaluated, links followed or files opened in Office. These data can test table extraction. They cannot establish editable chart fidelity, safety or any bank's M&A design standard. RBC's regulated reporting and its presence in V01 also limit transfer.

The search covered issuer archives, Excel and PowerPoint links, financial supplements, quarterly series and Pillar 3. Nomura returned access denied, Raymond James was unavailable, the BofA archive we checked offered no native links and Macquarie disclosure workbook links ended in 2023. Search coverage cannot establish absence elsewhere.

## French public offer filings

We searched for issuer-hosted offer memoranda and explicit attribution of the price analysis. Of three files checked, one repeated prior bytes, one had mixed authorship and one provided new, directly attributable analytical evidence. The dates below record filing or clearance events. A PDF timestamp, URL month or draft date does not prove publication or final approval.

- **North Atlantic Energies.** The [draft, p2](https://northatlantic.fr/wp-content/uploads/2026/11/NAF_NAE-Projet-de-Note-dInformation-26.11.26.pdf#page=2) records filing on 26 November 2026. [Section 3, pp33–60](https://northatlantic.fr/wp-content/uploads/2026/11/NAF_NAE-Projet-de-Note-dInformation-26.11.26.pdf#page=33) explicitly credits BNP Paribas with the bidder's price analysis. The 28-page span includes unrelated material at its boundaries. [Page 59](https://northatlantic.fr/wp-content/uploads/2026/11/NAF_NAE-Projet-de-Note-dInformation-26.11.26.pdf#page=59) compares €75 with the central DCF of €65.7, a 14.2% premium. It distinguishes a second scenario at €57.8. The last indicative trading multiple row is visually at the top of p60 but extracts after the signatures. Preserve it with p59 and retain the bank's reported 28.8% premium. Recomputing from the rounded €58.2 gives 28.9%. Flag the rounding gap. This is an offeror document, with only the analytical section attributable to the adviser. Keep draft status.
- **Verallia.** [Page 1](https://www.verallia.com/wp-content/uploads/2025/06/Verallia_note_information_BWGI_20250506.pdf#page=1) carries the 5 June 2025 AMF visa. [Pages 33–47](https://www.verallia.com/wp-content/uploads/2025/06/Verallia_note_information_BWGI_20250506.pdf#page=33) identify joint work by Bank of America Europe DAC and Crédit Agricole CIB. Excluded for single-firm attribution. The €30 cum-dividend basis yields the stated 5.8% premium to €28.36 central DCF. Using €28.30 ex-dividend would reverse the sign.
- **Fnac Darty.** [The 7 May 2026 visa document](https://www.fnacdarty.com/wp-content/uploads/2026/05/note-dinformation-initiateur.pdf#page=41) exactly matched the prior [source review](recent-source-audit.md) and credited three banks. Excluded.

Raw files, source checks and the two ledgers stay local in `corpus/research/vintage-native/` and its `fr/` directory. The 17-workbook manifest SHA-256 is `f216f7beb7f504932a4684f7e12ae2fc2042250b223fb28fdfa789e03ddcb7f2`. The next extraction test should require correct continuation across p59–60 and explicit distinction between offer basis and comparison basis, with mixed signatures as an attribution refusal case.
