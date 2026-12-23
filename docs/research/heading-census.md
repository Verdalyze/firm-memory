# Where does a slide tell the reader what it is about?

Exploratory source audit, 23 December 2026. A heading can sit high on the page and still leave the top of the exhibit free. The most useful exception we found was a sequence in which the global title disappears and a local heading stays fixed. This is evidence of design practice. It cannot establish which version a reader prefers.

## Deal books

One reviewer inspected the original filing images in order. Four purposively selected SEC books from the prior local layout and typography studies supplied 81 pages. Retain transaction updates, schedules and analysis. Exclude covers, agendas, dividers and legal pages. Image numbers start at one. A second reviewer checked contact sheets for the unusual formats. We did not collect independent labels on every page.

| Reference | Substantive images | Count | Heading treatment |
|---|---|---:|---|
| [PJT, Cascade](https://www.sec.gov/Archives/edgar/data/1866368/000119312526067535/d95008dex99cii.htm) | 2–8, 10–33 | 31/34 | High in a left column, beside the exhibit |
| [Oak](https://www.sec.gov/Archives/edgar/data/1830043/000119312526495326/d123773dex99cix.htm) | 3–7, 9–12 | 9/14 | Above |
| [Citi, Stellar](https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxxv.htm) | 4–6, 8–12, 14–21 | 16/21 | Above |
| [J.P. Morgan, Mango](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3.htm) | 2–8, 10–11 | 9/12 | Above |

All 65 substantive pages had an early subject heading. Just one of four books accounted for every left column. Treating each page as independent would inflate the apparent variety. Cascade is dated December 2025 despite its 2026 filing.

A separate search of local filing descriptions for missing title bars found [Marshall & Stevens, FONAR](https://www.sec.gov/Archives/edgar/data/355019/000119312526073346/d60092dex99civ.htm). Images 3–44 use compact upper-left exhibit identifiers. The cover and contents are excluded. Keep these 42 printed schedules separate. A missing title bar need not mean a missing subject.

## Investor days

A separate reviewer inspected rendered pages from two events. Of 299 pages, 207 contain business, strategy, KPI or financial content. Exclusions include covers, dividers, legal material, notes, standalone slogans, promotional imagery, agendas and glossary pages. Ranges are PDF page numbers.

| Session | Included pages | Count | Treatment |
|---|---|---:|---|
| [Citi CEO 2026](https://www.citigroup.com/rcs/citigpa/storage/public/investor-day/citi-ID26-ceo-presentation.pdf#page=4) | 2–14 | 13/18 | 7 above, 5 inside the right panel, 1 high left column |
| Citi Banking, Markets, Wealth | 2–5, 7–9, 11–16, 18 / 2–17 / 2–12, 14–16 | 14/21, 16/22, 14/20 | Above |
| Citi Services, US Consumer Cards, [Financial Overview](https://www.citigroup.com/rcs/citigpa/storage/public/investor-day/citi-ID26-financial-overview-presentation.pdf#page=11) | 2–11 / 2–15 / 2–7, 9–20, 23–24 | 10/15, 14/20, 20/30 | Above |
| [JPMorganChase 2025](https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/events/2025/jpmc-2025-investor-day/full-presentation.pdf#page=6) | 4–20, 28–29, 31–48, 50–69, 87–102, 110–127, 129–142, 144 | 106/153 | Above |

Citi CEO page 4 has a 36 pt global title at 2.4% across and 3.2% down, plus a 32 pt local heading at 49.0% across and 17.6% down. Pages 5–9 highlight one sector of the same wheel and keep the 32 pt heading at 48.9% across and 17.6% down. This is one repeated design decision. Page 13 uses a different high left column. Financial Overview page 11 retains a top heading with a wheel. Chart type alone does not explain the choice.

## Challenge the position detector

I reviewed [Bank of America Investor Day 2025](https://d1io3yog0oux5.cloudfront.net/_9cde0a79a65378ba93c7a0cde8e1e791/bankofamerica/db/968/10447/file_upload/BofAInvestorDay_FullPresentation_ADA.pdf) separately. Screen all 302 pages for a first nonempty text span of at least 18 pt starting at least 20% down the page. PyMuPDF span tops identify 12 candidates. Five are navigation builds (36, 39, 41, 45, 50) with a highlighted wheel and a topic at 23.6% down. Seven are the cover or standalone transition or statement pages (1, 3, 25, 52, 213, 228, 271). A 15% cutoff gives the same 12. At 25% only six remain, losing every wheel build.

The screen misses page 164, a matched comparison with two local headings and no global title. Page 193 splits one argument across adjacent panels. Both have text near the top. A first-text coordinate cannot recover what that text governs.

## Next comparison

Hold evidence fixed. Compare an ordinary title with a left column on a schedule, paired local headings on a matched comparison, and a persistent panel heading on a sequence. Give separate readers the full sequence or only its final page. Ask them to identify scope, period, comparator and exception before scoring preference. Failure on the isolated page would limit that structure to narrated sequences.

Local evidence lives under ignored `corpus/research/heading-census/`. Run `bank/a.py` and `bank/b.py` from the repository root with Pillow. Run `investor/ledger.py` from its directory for the page labels, URLs and original PDF hashes. Run `screen.py` from the census directory with PyMuPDF for the threshold sensitivity. Contact sheets and extracted source assets stay local. No historical blind scores, preference estimates or production defaults changed.
