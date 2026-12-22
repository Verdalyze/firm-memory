# Dated changes to three recurring adviser exhibits

Exploratory follow-up to the [late-2026 adviser sample](modern-advisers.md), 22 December 2026. The same page role changes differently across three product lines. These are observed adjacent editions. Publication dates can trail the cover quarter. No internal rollout dates or firmwide policies can be inferred.

## Houlihan Lokey cybersecurity dashboard

All the quarterly dashboards measured 960 × 540 pt. Titles stayed descriptive. The first change removed the blue photo bands at the top and bottom, with the three original comparisons still intact. The next changed weight while keeping the title size, ink and location stable.

| Issue and PDF page | Heading | RGB | Left, top in pt |
|---|---|---|---|
| [Q1 2024 p16](https://cdn.hl.com/pdf/2024/cybersecurity-market-update-q1-2024.pdf#page=16) | Arial Nova Light 18 | #FFFFFF | 26.6, 20.5 |
| [Q2 2024 p17](https://cdn.hl.com/pdf/2024/cybersecurity-market-update-tech-q2-2024.pdf#page=17) | Segoe UI Light 20 | #525766 | 26.3, 43.4 |
| [Q4 2024 p17](https://cdn.hl.com/pdf/2025/cybersecurity-market-update-q4--2024.pdf#page=17) | Segoe UI Light 20 | #525766 | 26.3, 43.4 |
| [Q1 2025 p13](https://cdn.hl.com/pdf/2025/cybersecurity-market-update-q1-2025.pdf#page=13) | Segoe UI Semibold 20 | #525766 | 26.3, 43.4 |
| [Q3 2026 p12](https://cdn.hl.com/pdf/2026/cybersecurity-quarterly-update-q3-2026.pdf#page=12) | Segoe UI Semibold 20 | #525766 | 26.3, 43.4 |

The M&A panel rectangle moved from (332.0, 77.0) to (332.5, 92.0) in the 2024 change. Width held at 295.2 pt and height shifted from 397.5 to 397.4 pt. Its 13 pt caption changed from Arial Nova Light to Segoe UI Light, then Semibold. Q1 2025 and Q3 2026 share a rectangle at (332.4, 91.9) measuring 295.2 × 397.5 pt. The latest example also has a section navigator above the heading. The navigator leaves the heading in place. Rigid position tests miss real continuity too. [Q3 2024 p16](https://cdn.hl.com/pdf/2024/hl-cybersecurity-market-update-q3-2024.pdf#page=16) and [Q2 2025 p14](https://cdn.hl.com/pdf/2025/cybersecurity-quarterly-update-q2-2025-hl.pdf#page=14) both have top coordinate 47.8 in their respective Light and Semibold designs.

## Lincoln International chemicals and materials

The public valuation table changes page format between consecutive quarters. A model trained on the older edition alone would also learn the wrong typography for a current widescreen brief.

| Issue and PDF page | Canvas in pt | Title | First data rows | Pitch |
|---|---|---|---|---:|
| [Q3 2024 p5](https://www.lincolninternational.com/wp-content/uploads/2024_Q3_Chemicals-Quarterly-Review_.pdf#page=5) | 612 × 792 | TT Norms Bold 10 uppercase | TT Norms Regular 7 | 27.0 |
| [Q4 2024 p5](https://www.lincolninternational.com/wp-content/uploads/Q4_2024-Chemicals-Quarterly-Review_.pdf#page=5) | 960 × 540 | Garamond Bold 28 mixed case | Arial 8 | 20.2 |
| [Q3 2026 p6](https://www.lincolninternational.com/wp-content/uploads/Q3_2026-Chemicals-Quarterly-Review.pdf#page=6) | 960 × 540 | Garamond Bold 28 mixed case | Arial 8 | 20.3 |

The title origin changed from (36.0, 35.8) to (18.0, 34.6). The first three sector labels start at x 39.6 in Q3 and 25.5 in Q4 2024. Absolute row pitch fell while its share of page height rose from 3.4% to 3.7%. A darker header, a differentiated mean row and a long sector comparison survived the transition. [Q1 2025 p5](https://www.lincolninternational.com/wp-content/uploads/Q1_2025-Chemicals-Quarterly-Review_.pdf#page=5) has the same new heading face and size at a slightly higher y of 30.8. [Q3 2025 p6](https://www.lincolninternational.com/wp-content/uploads/2025_Q3_Chemicals-Quarterly-Review.pdf#page=6) and [Q1 2026 p6](https://www.lincolninternational.com/wp-content/uploads/Q1_2026-Chemicals-Quarterly-Review-vF.pdf#page=6) return to 34.6.

## Houlihan Lokey transportation and logistics technology

The historical trading chart in [2025 Year in Review p40](https://cdn.hl.com/pdf/2026/transportation-and-logistics-tech-update-2025-year-in-review.pdf#page=40) and [Fall 2026 p31](https://cdn.hl.com/pdf/2026/transportation-logistics-tech-update-dec-26.pdf#page=31) is a persistence control. Both PDFs are hosted under 2026. Both use 20 pt Segoe UI Semibold #525667 at (26.3, 43.4). The 10 pt summary labels start at y 166.4, 184.8 and 203.2. Two company logo groups occupy the same lower rectangles at x 47.2–479.8 and 492.0–912.8, y 401.5–504.5. The plotted data and logo memberships change. Reuse the geometry only after refreshing the underlying companies and observations. This series does not date the cybersecurity redesign.

## Consequences for retrieval

For the next trial, retrieve by product, page role and format, then check the latest matching design against its predecessor. Allow several related editions to reinforce recurring geometry. Keep superseded heading treatments separate. Recheck time-sensitive facts, labels and marks on each page. These three histories provide no evidence that users prefer one of the treatments. A modernity comparison needs a separate review.

## Audit trail

Searched adviser domains for cybersecurity quarterly and market updates by year and adjacent quarter, transport technology updates and chemicals quarterly reviews. Used first-party full PDFs with identifiable aligned exhibits. Skipped staging hosts, duplicates and unavailable CDN copies. Links above use one-based PDF pages. Read the visible editions, then inspect each heading in PyMuPDF text dictionaries using font name, size, RGB and top-left span coordinates rounded to 0.1 pt. Check panel bounds with page.get_drawings() and first-column row intervals with successive text boxes. Compare rendered pages with pdftoppm at both sides of the transitions and the two transport editions. The additional issue checks establish persistence of individual attributes only. Different font encodings, wrapping and internal bounding boxes can shift text coordinates.
