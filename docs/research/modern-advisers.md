# What six advisers published outside SEC filings in late 2026

Exploratory reference scouting on 22 December 2026. Seven PDFs from six firms, 167 pages scanned for typography, 11 interior pages visually inspected. These are public market reports. They provide ideas for exhibits and no evidence of private CIM conventions or banker preferences. No generated slides or benchmark scores here.

**Start with the firm's recent work for the same type of exhibit.** Three contemporary 16:9 examples use 20 pt semibold sans, 26 pt bold serif and 28 pt bold serif headings. Their table text can be similar while their row spacing differs almost twofold. A single modern theme would erase those differences.

## Landscape references

All four documents use 960 × 540 pt. Page links use one-based PDF numbering. The header location gives the top left of the PDF text bounding box in points. The count measures how many pages include a span matching the example's exact font, size, color and location to 0.1 pt. It measures repetition, including the example itself, and misses shifted or wrapped titles.

| Adviser and dated source | Example heading | Position | Repeated on |
|---|---|---|---|
| [Houlihan Lokey transportation technology, Fall 2026, p8](https://cdn.hl.com/pdf/2026/transportation-logistics-tech-update-dec-26.pdf#page=8) | Segoe UI Semibold 20, #525667 | 26.3, 43.4 | 33/42 |
| [Houlihan Lokey cybersecurity, Q3 2026, p11](https://cdn.hl.com/pdf/2026/cybersecurity-quarterly-update-q3-2026.pdf#page=11) | Segoe UI Semibold 20, #525667 | 26.3, 43.4 | 7/40 |
| [Lincoln International chemicals, Q3 2026, p6](https://www.lincolninternational.com/wp-content/uploads/Q3_2026-Chemicals-Quarterly-Review.pdf#page=6) | Garamond Bold 28, #003B4C | 18.0, 34.6 | 11/12 |
| [Dresner Partners technology, Q3 2026, p11](https://www.dresnerpartners.com/news/uploads/Dresner_Partners-Technology_MA_Market_Update-Q3_2026.pdf#page=11) | Libre Baskerville Bold 26, #A8996D | 89.7, 14.5 | 19/27 |

- **Houlihan Lokey transport pp8–9.** Start here for a lower-weight heading and detailed operating analysis. The first page places a dual-axis chart with averages and endpoint values at left and two columns of diligence questions at right. The next replaces the chart with argument and the questions with attributed quotes and company marks. Blue 12 pt subheads, 10 pt prose, 9 pt chart labels and 7 pt italic sources on p8. The shared grid survives the change in visual form. The continuation headline depends on reading both pages in sequence.
- **Houlihan Lokey cyber pp11–12.** Four open columns tie transaction logos to themes with thin rules and 7 pt regular and bold prose. The next page pairs quarterly charts and deal tables in adjacent outlined panels with distinct ink per series. Labels inside chart markers avoid an extra axis. That 7 pt prose is a print-density example and needs a reading check for projection.
- **Lincoln pp6–7.** Both schedules span nearly the full page with 9 pt bold Arial column heads. Page 6 uses regular 8 pt Arial entries and a tinted mean row. Page 7 uses 8 pt Tahoma and puts the units immediately below the heading. Row pitch changes from about 20.3 to 17.4 pt, measured between consecutive first-column entries.
- **Dresner pp10–11.** A long price history points to a magnified last-year chart above two grouped bar charts. On p11 a navy section band sits above two aligned peer tables. Aptos 8.1 pt regular entries and bold headers use roughly 11 pt row pitch within the first group. This recent publication retains a wide side rail, gold type and strong bands. A recency filter alone will still retrieve this treatment.

## Portrait controls

All three are 612 × 792 pt. Transfer only a subcomponent after checking its reading size.

- [William Blair aviation, November 2026, PDF p6 printed 5](https://www.williamblair.com/-/media/downloads/ib/2026/williamblair-aviation-services-industry-update-q32026.pdf#page=6). A 10 pt Source Sans Pro Bold table title sits below a 9 pt Chronicle Display Roman section label. The schedule uses 8 pt Source Sans Pro, bold headings, roughly 11.8 pt row pitch and restrained blue mean and median rows. Poppler warned about a font weight, so the weights here are embedded face names.
- [R.L. Hulett food and consumer, Q3 2026, p10](https://rlhulett.com/app/uploads/2026/10/Food-Consumer-MA-Update-Q3-2026.pdf#page=10). Four transactions, each with two logos, an acquisition type and a 10 pt Arial rationale. White 24 pt bold Arial title on deep blue. Reuse the paired logo columns only when identity matters.
- [Mufson Howe Hunter middle market, Q3 2026, p6](https://www.mhhco.com/uploads/attachments/cmvb07dudckuz2v0mjbgb7tj0-mergers-acquisitions-update-q3-2026.pdf#page=6). Two consecutive bar and line charts repeat the time axis with deal values in the bars, counts above the line and commentary below each exhibit. Roboto Light 9 pt values and 10 pt commentary. The serif heading is encoded with an ambiguous face name.

## Scope and reproduction

Searched the web for Q2 and Q3 2026 software and industrial M&A updates with PDF filters, then Q3 searches restricted to cdn.hl.com, rlhulett.com, williamblair.com and lincolninternational.com. Selected recent full PDFs on adviser domains with identifiable periods and interior exhibits. Excluded reposts, gated previews, fund commentaries and staging hosts. The sample is purposive and all from 2026. It cannot establish a trend over time. Cover periods identify the edition. PDF creation timestamps corroborate the year and do not establish a first publication day.

Download from the linked adviser sites. In table order followed by portrait order the first 12 SHA-256 characters were c150c87d9a43, 5283acffc664, 39cffc90c346, 2e7dfd0e791f, d7f2202187f7, c29fea678618 and 3ef4c068d7c6. Check pdfinfo and render each cited page with pdftoppm. For each nonempty PyMuPDF text span from page.get_text("dict"), record the font, point size, RGB integer and first two bbox coordinates. Round size and coordinates to one decimal. Count at most one occurrence per page of each heading signature. Ignore image text for this measurement. Context and visual checks matter because the largest glyph on a page can be a symbol. The PDF span data describe final exports and may differ from native PowerPoint settings.

For a future test, hold the transaction, analyst wording, source dates, logos and values fixed. Compare a recent same-firm match, a recent different-firm match and an older same-firm match by exhibit type. Ask bankers independently about recency, house fit and readability. Keep [figure and artwork checks](peer-rebuild.md) ahead of preference scoring.
