# Recent issuer exhibits beyond SEC filings

22 December 2026 · Exploratory source scouting. Six deliberately selected pages from five issuer PDFs. No slide generation, banker preference measurement or claim that recency causes better design.

## Which heading fits a transaction exhibit?

Start with the two November acquisitions for dense operating pages. Both use ordinary office fonts with compact labels. They differ on title weight. Keep the evidence structure, title treatment and annotation hierarchy together when retrieving an example. Use investor day pages as secondary references for diagrams. The three-bar Brookfield page would give a poor size target for a pipeline with several indications per program.

PDF page numbers are one-based. Sizes and left offsets below are approximate PDF points scaled to a 960-point page width. All five formats are approximately 16:9. The positions are text-box origins, not measured visible glyph edges.

| Issuer and primary source | Title and left offset | Smaller type | How the evidence is organized |
|---|---|---|---|
| [Clariant acquisition and disposal, 30 Nov 2026, p. 11](https://www.clariant.com/-/media/Files/Corporate/News/2026/11/clariant-analyst-presentation-portfolio-transformation-en-20.pdf#page=11) | 26 Arial Bold, black, x34 | 10 bold region names, 16 blue percentages, 8 site counts, 9 legend, 7 notes | A dotted map with four classes of sites connects to regional figures. The sales mix strip underneath and combined operating totals answer different questions. |
| [Clariant, p. 12](https://www.clariant.com/-/media/Files/Corporate/News/2026/11/clariant-analyst-presentation-portfolio-transformation-en-20.pdf#page=12) | Same x34 and y59 as p. 11, now two lines | 14 bold exhibit heading, 9 matrix labels, 7 notes | A technology-by-market matrix uses blue and teal for the two parties. Numbered row references lead to five expansion opportunities on the right. The footnote explains the shading. A color is not an exact sales value. |
| [Sanofi acquisition of Insmed, 24 Nov 2026, p. 9](https://www.sanofi.com/assets/dotcom/content-app/events/investor-presentation/2026/acquisition-insmed/2026_11_24_Sanofi_Insmed_Acquisition_Presentation.pdf#page=9) | 24 Calibri regular, x29, one purple phrase within the line | 20 purple scope line, 10 bold table headings, 11 regular body, 6 gray definitions | Programs span related indication rows. Clinical stage bars share vertical boundaries with the phase header. Color separates therapeutic groups. Removing the indication column would detach the bars from their clinical meaning. |
| [Marvell Investor Day, 6 Oct 2026, print p. 73](https://investor.marvell.com/_assets/_d3db02acfbc9a80b767712a21ae0aac2/marvell/db/3711/35439/file/marvell-investor-day-2026-presentaion-deck-print-version.pdf#page=73) | About 37 Segoe UI regular, x45 | About 19 bold band labels, 13 Arial component labels, 24 bold conclusion | The old subsystem occupies the narrow left column. A six-part illustrated grid leads to an assembled package on the right. The width difference gives the complex system more room. |
| [Brookfield Infrastructure Investor Day, 29 Sep 2026, p. 43](https://bip.brookfield.com/sites/brookfield-bip-v2/files/Brookfield-BIP-IR-V2/2026/Q2/bip-investor-day-2026-presentation.pdf#page=43) | 32 SeasonMix regular, x45 | 18 SeasonSans regular categories and bold values, 8 note | Two nested brackets share the first column as a baseline. One observation is a prior target. Treating all three as actuals in a time series would change the claim. |
| [Worley Investor Day, May 2026, p. 44](https://www.worley.com/-/media/files/worley/investors/results-and-presentations/2026/wor-investor-day-presentation-fy26.pdf#page=44) | 28 Verdana Bold, x70, white then teal on dark | 9 lifecycle strip, 16 bold callout, 11–12 supporting text | A stage marker connects the construction phase to a model and field photograph below. The subject-specific comparison gives the photo an analytical role. |

## Selection and measurement

Web queries included “2026 investor day semiconductor filetype:pdf”, “2026 investor presentations acquisition transaction 2026 filetype:pdf”, “2026 investor day healthcare filetype:pdf investor day 2026 presentation” and “2026 investor day 2026 industrial presentation filetype:pdf utilities infrastructure investor day”. Kept original issuer-hosted PDFs with a verifiable 2026 event or document date and inspectable nonvaluation exhibits. Excluded reposts, announcement-only pages and confidential-labeled materials. Chose pages after reviewing page text. No random sampling or temporal comparison.

Clariant, Sanofi and Worley give dates on their covers. [Marvell’s announcement](https://investor.marvell.com/news-events/press-releases/detail/1029/marvell-technology-inc-announces-conference-call-to-review-second-quarter-of-fiscal-year-2027-financial-results-announces-investor-day-on-october-6-2026) and [Brookfield’s event page](https://bip.brookfield.com/events/2026-brookfield-affiliates-investor-day) give the event dates. Marvell's print file was created October 9 after the October 6 event. Keep file version separate from event date.

I inspected rendered pages and cross-checked XML font IDs against embedded font names. Poppler reported invalid font weight warnings on Marvell and Brookfield, so the reported weight is the named face, with no inference of numeric weight. Use the original dimensions from pdfinfo and multiply XML sizes by 960 divided by PDF width. Marvell's 28-point title on 720 points of width would otherwise look artificially small. Small footnote sizes describe the originals. Check legibility at the intended output size before adoption.

```sh
pdfinfo "$pdf"
pdffonts -f "$n" -l "$n" "$pdf"
pdftohtml -f "$n" -l "$n" -zoom 1 -xml -hidden "$pdf" page.xml
pdftoppm -scale-to 960 -f "$n" -l "$n" -singlefile -png "$pdf" page
```

SHA-256 prefixes for the downloaded files were 869624725429eb0b for Clariant, 3eea323b9af811f9 for Sanofi, d09a6b8f3e994548 for Marvell, b896ef1bef3f5778 for Brookfield and 7e6ec4032bcd928d for Worley.

## Next test

For each new deal, retain its own bank book as the source of facts and firm styling. In a separately planned trial, compare a recent same-purpose example with a more recent different-purpose example while holding the deal evidence fixed. Require every row association, status, unit, note and date to survive before comparing heading and caption preference. Report issuer and bank results separately. These observations cannot establish a decay rate or justify overriding a firm's own template.
