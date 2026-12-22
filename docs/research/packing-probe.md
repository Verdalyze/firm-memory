# How much belongs on a banking page?

Exploratory, 22 December 2026. Open references, selected development examples, no new model votes. The principal failure is a mismatch between the content allotted to a page and the space given to each item. A small table enlarged to cover a page and a small table stranded in a blank page can both be poor layouts.

## Evidence from the archive

- [Body scale](body-scale-probe.md). In the financial subset, visible words measured 1.82% of page height on Seam versus 1.15% in the bank sample. The difference narrows in a broader widescreen comparison. These are image measurements, not point sizes. Do not scale every font by the ratio.
- [Numeric tables](table-width-probe.md). For three to five columns, sampled bank tables used 53.2% of the page width and Seam 52.1%. Row pitch differed much more at 3.24% versus 6.31% of height. Ink occupied 39.8% versus 27.6% of each pitch. There are just nine and eight panels in this comparison.
- [Space](space-probe.md). The financial reference group has a median 9.44% of sampled interior windows free of strong edges. This is a diagnostic, not an optimum. Lines, irrelevant copy or a photograph can all improve this measure.
- [Direct matches](paired-space.md). Among 28 earlier native GPT renders, 26 have larger gaps than their originals. All 21 pages with fewer panels have larger gaps. Four of six with as many or more numbers also have larger gaps. One apparent improvement answers the wrong question. Seven failed renders are outside this sample.

## Change one property at a time

Use the existing hand-written specimens from [Swarm D](2026-12-23-swarm-d-renderer.md), holding the data, headings, slide size, renderer and house fixed within a page. Original links by image order are [Soho House 18 and 19](https://www.sec.gov/Archives/edgar/data/1846510/000114036125035726/ny20055352x2_ex16-cii.htm), [Select Medical 6](https://www.sec.gov/Archives/edgar/data/1320414/000110465926043531/tm2611660d2_ex99-cxiii.htm) and [Utz 14](https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxxv.htm). The replay preserves complete local filing packets and maps each selected image. The historical specs include fictional branding and existing transcription differences. We test changes within each spec, without claiming every source fact is present.

The three switches cap table stretch at 1.10 times natural width (W), remove extra row space from air and justification (R), or reduce the requested body type by 15% (T). Fit and rounding still apply. Cells below give the share of 8% × 5% sample windows with no strong edges, in percent. Compare to each original separately. Two pages share a transaction. No pooled inference.

| Page | Original | Default | W | R | T | WR | WT | RT | WRT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MS 18 | 8.2 | 28.6 | 29.9 | 53.7 | 37.8 | 54.3 | 43.2 | 59.4 | 61.5 |
| MS 19 | 4.2 | 11.8 | 15.3 | 12.9 | 12.8 | 18.6 | 17.7 | 19.1 | 21.1 |
| GS 6 | 1.8 | 1.6 | 1.6 | 5.0 | 9.3 | 5.0 | 9.2 | 14.1 | 13.9 |
| Citi 14 | 1.9 | 11.1 | fail | fail | 10.4 | fail | 31.4 | 10.8 | 31.1 |

29 of 32 rendered twice with identical gap scores. Three Citi layouts failed the row and side-column fit check. All 29 preserved the concatenated non-whitespace text in the PPTX versus their own baseline. The initial comparison used word splits after joining runs, so line breaks generated false changes. Rechecked the actual runs and normalized before replay. This checks character presence only. It cannot detect misassigned cells, clipping or financial errors. Inspected the original, default and combined treatments on all four pages. The compact Goldman build retreats from its sensitivity grids. Citi leaves a large break in the middle. Global tightening fails as a remedy.

### A different test on the two Morgan Stanley pages

The comparison showed a wide, short commentary block. The bank uses a narrow text column beside a large table. In a post-hoc trial set the left share of each row's available width to 23%, 27% or 31%, including the lower row on page 19. Leave normal type and padding intact. Six of six rendered with unchanged normalized text.

| Page | Default | 23% | 27% | 31% |
|---|---:|---:|---:|---:|
| MS 18 | 28.6 | 17.6 | 19.7 | 22.9 |
| MS 19 | 11.8 | 7.6 | 10.4 | 11.6 |

On page 18 the main table **widened** from 52.2% to 66.6% of the page. The commentary wrapped down the left side. Both moved closer to the bank geometry. Page 18 still leaves excessive room below the analysis and lacks the original's grouped shading. The divider is a candidate to learn from repeated same-house pages, not a fixed split for other firms.

## Does the recovered room buy useful analysis?

Local diagnostic in corpus/research/seam/second using compact.py and compact2.py with the [original CIM mapping](seam-cim.md), J.P. Morgan IHS pages 6–8 for grouped schedules. This uses a fictional company and a different task from the four bank replays above. Seven separate research renders, including intermediate attempts, were inspected. No change to the delivered deck.

| Trial | Empty windows |
|---|---:|
| Page 24 forecast alone, 1164 units wide, rows 40, 13 pt | 27.2% |
| Rows 28 with type unchanged | 44.2% |
| Also narrow the table to 800 | 48.0% |
| Also change to 10.5 pt | 50.6% |
| First combined layout with extra metrics | 7.6% |
| Four schedules preserving the 20 data rows of pages 24 and 26 | 13.2% |
| Four schedules with repeated linking totals and three supporting calculations | 3.0% |

The combined pages use two 565-unit columns, a 34-unit gutter and 25-unit rows on a 1280 × 720 canvas. The four sections connect heat sales, earnings, operating cash and investment. The 20-row version retained the exact multiset of non-header rows, verified by comparing the PPTX cells against both source pages. All table cell strings on the seven pages occur in their exported PDF text with whitespace removed. The last trial adds EBITDA per MWh, cash available as a share of EBITDA and total construction spending. The two columns start in different years. Even with separate headings, that can mislead a reader comparing across columns. Preserve the original conditional notes on tax, forecast periods and financing in any production version. These trials combine changes to content, hierarchy and spacing. The lowest gap score is not a winner.

## Research basis and decision

Web search on 22 December 2026 for “table design effects spacing rows columns numeric tables readability eye tracking table visualization paper CHI table design”. Included [Science Editor guidance](https://cse-scienceeditor.org/article/best-practices-in-table-design/) for content-based column sizing and [the controlled IEEE study of numeric table reading](https://pubmed.ncbi.nlm.nih.gov/39250406/) for varying the reader's task when judging alternatives. The latter compared visual aids, not ideal row spacing. Excluded small-screen-only evidence and unrelated table navigation systems. Neither source determines investment banker preferences.

Before allocating real estate, inventory the analytical steps, including totals, scenarios, assumptions and exceptions. Pair related schedules when that saves a page turn. Fit the smallest *readable* supporting blocks by role and page shape, then align the panel boundaries across the book. Preserve genuinely sparse process pages. Do not promote a global type reduction, width cap, density target or automatic approval. For a prospective test, hold all source cells fixed across different issuers, match years across neighboring panels and measure correct lookups, reading time and blind human preference separately.

Reproduce the bank replay from the root with PYTHONPATH=src:scripts and python scripts/packing_probe.py using NumPy, Pillow, sips, LibreOffice and the existing macOS fonts. Local output goes to corpus/research/packing. The fixed runs use no model service. Local CIM prototypes depend on the separately retained authoring workspace. The research does not establish an authorship detector.
