# Do the bars still belong to the right companies?

Exploratory open-reference audit, 22 December 2026. Checked two public originals against four rendered PDFs. **The first William Blair export had correct values but compressed the two forecast cases and shifted Wesco by 92 pixels.** The second corrected the geometry. The third also corrected cropped marks and restored the note references.

## Read the groups from the originals

[William Blair, Distribution Solutions Group](https://www.sec.gov/Archives/edgar/data/703604/000119312526377697/d75849dex99cviii.htm), g75849dsp129.jpg, printed page 20. Each column below is one baseline. Checked every number, logo placement and case caption against william1, william2 and william3.

| Company or case | LTM adjusted EBITDA margin | CY 2026E adjusted EBITDA margin |
|---|---:|---:|
| Fastenal | 22.4% | 22.8% |
| Grainger | 17.4% | 17.6% |
| Hillman | 17.3% | 16.8% |
| Applied Industrial Technologies | 12.5% | 12.7% |
| MSC Industrial | 12.0% | 12.6% |
| Global Industrial | 8.1% | 7.5% |
| Wesco | 6.7% | 6.8% |
| Seven-peer median | 12.5% | 12.7% |
| ECLIPSE management, plan for forecast | 8.6% | 9.4% |
| ECLIPSE consensus | absent | 8.7% |

Applied is the middle observation both times. Each export has all 17 bar labels and two medians in the correct groups. The blank LTM consensus slot and forecast-only consensus bar are intentional. In william1 the forecast cases are only 58 pixels wide versus 83–84 for peers. In william2 and william3 all widths are 78–79. The change preserves visual weight across management and consensus. The ECLIPSE heading spans both slots.

In the first two exports MSC lost part of the tagline in both rows. Ink continues through original x405, six pixels beyond the exclusive crop ending at 400. Grainger lost the leading edge at x121. Fastenal and Hillman were flush with the right crop. In william3 all seven peers are identifiable twice. MSC uses the letters alone, omitting the tagline. The calendarization note, acquisition basis, management plan date and consensus definition have numbered anchors again. The MSC marker sits closer to the Global Industrial artwork than to the MSC letters, but the note names both affected peers. The lower plan references wrap onto a separate line. No visible text overlap. Small marks remain soft. Omitted bank branding, confidentiality stamp, wedge and shadows distinguish this study from the reference.

[Evercore, CoolCo](https://www.sec.gov/Archives/edgar/data/1944057/000114036125040576/ny20057455x1_exc8.htm), image 29, printed page 22. Checked cool2 against the [ordered 12-value reading](bar-value-probe.md). The four dark/light pairs are CoolCo management 7.8x/9.0x, CoolCo consensus 7.5x/8.2x, Capital 10.5x/9.2x and Flex 10.7x/10.3x. Dark represents 2025E. The lower reference-only series reads broker NAV 0.51x, consensus 0.60x, Capital 0.91x and Flex 1.04x. The divider separates CoolCo cases from peers, and all eight logo placements match. The unaffected qualifiers, case note, Dynagas exclusion and source date survive. The 8.2x label is closer to the bar than in the source. The footer replaces bank branding with attribution and places a superscript on the combined note. No collision seen.

## Check the measured differences

At 1,320 pixels wide, compare each bar to the corresponding original rectangle scaled to the same page width. Numbers are maximum absolute differences in pixels across both panels. Label offset compares the center of the exported PDF word to its own bar. Scale error compares each exported height to the tallest bar in that panel times the ratio of printed values.

| PDF | Center shift | Width change | Height change | Label offset | Scale error |
|---|---:|---:|---:|---:|---:|
| william1 | 92.27 | 20.88 | 5.90 | 0.35 | 0.45 |
| william2 | 3.41 | 1.73 | 1.54 | 0.30 | 0.97 |
| william3 | 3.41 | 1.73 | 1.54 | 0.30 | 0.97 |
| cool2 | 3.85 | 2.00 | 2.35 | 0.37 | 0.80 |

Small differences reflect rasterization and color boundaries. Grainger and Hillman are both 90 pixels tall in the upper william3 panel despite different labels. Reversing the two in the comparison key triggered a mismatch. Heights alone cannot settle their order. A logo swap without a value change would pass the numeric test. Logo and note judgments above come from visual comparison, with enlarged crop checks. No preference or general transfer claim.

Run `uv run --offline --no-project --with pillow,numpy,scipy python scripts/peer_visual_audit.py` with the four local PDFs in corpus/research/export-check. Two runs agreed with Poppler 26.11.0, Pillow 13.0.0, NumPy 2.5.5 and SciPy 1.18.1. The script rasterizes with pdftoppm, adapts the earlier connected-component method to include gray bars and associates pdftotext word centers within eight pixels horizontally and 28 pixels above each bar top. The expected sequences are visual transcriptions. It does not read the generation JSON. These limits and color ranges are specific to these exhibits.
