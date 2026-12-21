# Footer clearance on two persistent HTML collisions

Exploratory follow-up to [the spacing transfer check](H25-geometry-transfer.md). Of the second H25-GPT HTML run’s 35 pages, Clearwater and Utz were the two warnings no original spacing mode cleared. Both sandbox baseline screenshots matched their archived 1600 × 900 PNGs pixel for pixel. Repeating the original detector reproduced its lines, characters, crop and hit lists, including one Clearwater text intersection and six on Utz. These are collision pairs within two slides.

## A false clearance

Clearwater has notes in normal flow above a fixed footer. Compressing margins alone removed the detector’s last text intersection. Its notes still crossed the top of the footer by 3.6 pixels. A chart row extended 7 pixels into the notes. In an initial combined trial with fixed 63 px rows, a divider ran through a subsequent row’s label. The chart’s outer box missed the overrun. I checked the bottoms of individual row children and changed chart rows to grow with their text. This refinement used the observed failure. It requires new pages for an independent test.

Utz has a fixed notes block. Its table extended 171 pixels into that block. A fixed cell height can absorb a padding reduction without freeing space. I removed the height constraint and reduced vertical padding together.

## Replay at original resolution

The entries show text intersections, clearance from exhibit to notes, then clearance from notes to footer rule in CSS pixels. Negative clearance means overlap. A pass requires both clearances to reach 8 px, zero text hits and crops, no row child more than 1 px below its row, unchanged visible text, nondecreasing text line count and unchanged horizontal positions, widths and heights of all Clearwater bars and endpoint labels. These cutoffs are diagnostic choices.

| Page | Original | Body only | Margins only | Both |
| --- | --- | --- | --- | --- |
| Clearwater | 1 / 3 / −40.6 | 0 / 20 / −11.6 | 0 / −7 / −3.6 | 0 / 10 / 25.4 |
| Utz | 6 / −170.9 / 12 | 1 / −17.9 / 12 | 6 / −134.9 / 12 | 0 / 18.1 / 12 |

Only the combination cleared every check on both pages. It preserved all 70 and 45 measured lines, respectively, and 1,624 and 1,258 nonspace characters. Direct comparisons of browser innerText also matched. No font size changed. I inspected both final images at full size and the four comparison pages. The two longest Clearwater labels have their own row space. The Utz valuation rows and all three notes are legible.

The common adjustment reserves 27 px at the top and 15 px before the exhibit or banner. Clearwater uses 10 px above the notes and auto-height rows with a 59 px minimum, smaller vertical padding and centered ranges. Utz uses auto-height cells with 4 px vertical padding. These settings apply only to the two inspected pages. On a new template, measure actual clearance and confirm baseline rendering before testing any change.

The repair leaves existing analytical and visual differences intact. Clearwater’s filed page uses reference lines. The historical draft omitted them. The Utz source uses logos and a multiseries comparison while the draft remains a single-period table. Neither geometry nor text equality establishes completeness.

## Reproduction

With the archived public slides, Chrome, Pillow, pypdf and ReportLab, run `python -m scripts.exchange_footer` from the repository root after the spacing replay has produced `corpus/research/exchange/spacing.json`. The script reuses the original detector, renders script-disabled slide frames with the same resource restrictions and writes fresh PNGs, audit.json and Comparison.pdf under `corpus/research/exchange/footer`. Pages one and three compare the historical renders with the repairs. Pages two and four show the mapped filed exhibits beside the same repairs. Historical files and generation defaults stay unchanged.
