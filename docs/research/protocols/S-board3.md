# Board 3: pre-registration (absolute ratings of seeded pages)

Registered 23 December 2026. Board 3 is built but nobody has answered it yet. Nothing in this document may change after the first board-3 answer exists. Results are appended below; earlier text is never edited.

## Why
Boards 1 and 2 asked which of two layouts is better. On board 2 the owner repeated only 1 of 6 swapped verdicts, so a pair preference between two acceptable layouts is mostly noise. Board 3 asks an absolute question that a banker answers every day ("would this go in the book as-is?"). It uses a controlled design: the same clean pages, each with one known flaw added. This shows which flaws the owner actually rejects, and how far clean renders sit from real bank pages.

## Data
- **Builder:** `scripts/wave4_s_board3.py` (seed 20261225).
- **The board and its key stay outside the repository:**
  - board: `firm-memory-human-pairs/board-3/`
  - key: `firm-memory-human-pairs/board-3-key.json`
- **32 unique pages, one at a time, in random order.** No two pages of one base sit within 3 places of each other.
  - **8 clean:** strict-valid renders from the wave 3 K sweep4 picks (bases B1–B8). Five contents, four house styles plus the default, two sizes.
  - **20 seeded:** each of 10 defects appears once mild and once strong, on two different bases. Each page carries exactly one flaw. The 10 defects:
    - empty band
    - extra type sizes
    - misaligned number column
    - overlong title
    - squeezed wrapped table
    - too sparse
    - too dense
    - off-palette colour
    - missing source/units
    - inconsistent number formats

    Every seeded page was inspected by eye before inclusion: the flaw is visible, and there is no second flaw.
  - **4 real:** public SEC-exhibit pages from four banks. The bank's name or mark is covered and replaced with "Kestrel Lane Advisory", with no other change.
- **6 hidden repeats** (2 clean, 2 mild, 2 strong), drawn from the first half and shown again 8–14 places later.
- **Total: 38 questions.**
- **Answer per page:**
  - Yes, as-is = 2
  - Yes, with small fixes = 1
  - No = 0

  The owner may also give one reason from a fixed list of 12 and a free note.
- Individual answers stay private. Only aggregates enter the repository.

## Definitions
- **Not as-is:** the answer is 1 or 0. **Reject:** the answer is 0.
- Analyses use the first showing of each page. The repeat is used only for consistency.
- An unanswered page is dropped and counted.

## Primary measures (reported in this order)
1. **Consistency.** The share of the 6 repeats given the same answer, with the share within one step alongside.
2. **H-strong (sensitivity to strong flaws).**
   - Measure: P(not as-is | strong seeded, n=10) > P(not as-is | clean, n=8).
   - Test: one-sided Fisher exact.
3. **H-mild.**
   - Measure: P(not as-is | mild seeded, n=10) > P(not as-is | clean, n=8).
   - Test: one-sided Fisher exact.
- Holm correction over H-strong and H-mild. Each is supported if its adjusted p < 0.05.
- **Expected outcome, stated now:** H-strong is supported, and H-mild is not significant at this n.

## Secondary measures (descriptive, n = 1 per cell)
- **Defect × severity table.** The 20 cells, each holding the answer (0/1/2).
- **Reason match.** On seeded pages answered not-as-is, the share whose chosen reason names the seeded defect. Mapping:
  - band → "Empty or unbalanced space"
  - type → "Type sizes / fonts"
  - align → "Alignment"
  - title → "Title"
  - squeeze → "Table squeezed or wrapped"
  - sparse → "Too sparse"
  - dense → "Too dense / cluttered"
  - colour → "Colours"
  - source → "Missing source or units"
  - formats → "Number formats"
- **Ceiling.** The mean answer and the as-is share on the 4 real pages, against the same on the 8 clean renders.
- **Mean answer by group:** clean, mild, strong and real.
- **Exploratory, after the answers are frozen and with no access to them:** a model judge (Opus, banker persona) may rate the same 32 pages. Its agreement with the owner is reported only as exploratory; no decision rides on it.

## Decision rules
- **Consistency of 3/6 or worse (exact).** Per-defect cells are reported as noise, and no per-defect decision is taken. Only the pooled tests are read.
- **A defect whose strong page is answered "No" (when consistency is above 3/6).** It becomes a candidate hard check in the validator, so compose must never emit it.
- **A defect whose strong and mild pages are both answered "Yes, as-is".** The owner tolerates it at these magnitudes. Its check stays advisory, and no further work is ranked on it.
- **Clean renders against real pages:**
  - If 3 or more of 8 clean renders are rejected, the baseline renderer is the bottleneck, and baseline work ranks above defect checks.
  - If the clean mean answer is at least the real-page mean, clean renders are at the ceiling this board can measure.

## Known limits (stated before data)
- **n = 1 per defect × severity cell,** and 8 bases are each seen 3–5 times. Familiarity with a base may make a seeded change easier to spot.
- **The real pages are lower-resolution JPEG scans** (880–1100 px wide, against 1600 px renders), with other fonts and page furniture. The owner may recognise them as real, which would bias the ceiling upward.
- **Some seeds change more than their own feature:**
  - Squeeze strong also shrinks the page's body type, because type is shared at the smallest size used.
  - Sparse pages leave empty space and may read as "band".
  - Dense pages add notes as well as rows.
  - Source strong removes units from panel titles as well as the source line.
- **B8 (the goldman-sachs-3 style) already shows "$19.943" and "2.7 %" spacing.** Number formats are therefore not seeded on B8, but the quirk may still draw a "Number formats" reason on any B8 page.
- **The answer scale is ordinal with 3 steps.** Fisher tests treat it as binary (as-is vs not).
