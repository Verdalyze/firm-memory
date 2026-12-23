# Do the proposed title details occur together?

Exploratory check, 23 December 2026. A profile can combine individually common details into a heading that never occurred. The optional `title_support` diagnostic counts how often the measured fields agree on **the same page**. It leaves `extract`, `renderable`, ingestion, retrieval and approval unchanged.

## Calling the diagnostic

```python
from firm_memory.style_extract import measure_page, title_support

# Inputs are already approved for the same firm, template edition and analytical role.
pages = [measure_page(path) for path in local_page_images]
report = title_support(pages, evidence_ids=reviewed_page_ids)
```

Use a locally reviewed identifier per source page. Give copies the same identifier. Different pages in one book can have different identifiers without constituting independent books. The caller establishes identity and scope. Conflicting measurements for a repeated identifier raise an error. Omit the identifiers to count every observation with independence marked unavailable.

The report counts input observations, duplicates, retained units, complete and incomplete measurements, observations and matches per field, and joint matches. Compare `joint` with `units` so that failed extractions stay visible. Missing fields can contribute evidence on other attributes but cannot support the whole tuple. A missing title contributes no field votes. The report returns measured style values and counts without copying filenames, IDs or slide text. The original measurements and ordinary render profiles can retain source metadata. Keep them local. No score grants permission to share or reuse a profile.

## Measurement rules

- Side placement requires a strict majority among observed positions. The other placement is top. A side profile also requires column width. Bold means measured stroke ratio at least 0.17, with a tie going to bold.
- Use medians for horizontal origin and side column width within 0.01 of page width, and cap top within 0.006 of page height. A nonflush top is observed but cannot match. This tests alignment per page. The original extractor separately discounts top confidence by the flush fraction.
- Size is cap height divided by 0.716 in em per page height. Its tolerance is 8% of the median. Color uses the channel-wise median with Euclidean RGB distance divided by 441.67 at most 0.08. Compare geometry before rounding the published profile.
- Font, italic, case and maximum line allowance remain outside the supported tuple. The neutral renderer uses Arial. The raster profile sets italic false and case as-is and allows at least two lines. Those choices do not establish a firm's preferences.

## Controls

Run `.venv/bin/python -m pytest -q tests/test_title_support.py`. In one fixture each of five titles departs from a common profile on exactly one distinct property among placement, boldness, horizontal origin, cap top and color. Each field matches four of five pages, size matches all five and the joint count is **zero of five** across all 120 orderings. Another fixture counts three copies of one side page against two distinct top pages. Collapsing the copies changes the estimate from side with three of five matches to top with two of three matches.

A transfer check used two previously seen fiscal Q4 2025 pages from each of eight public issuer presentations. I rendered at 1,152 pixels wide in PyMuPDF 1.26.7, converted RGB to BMP and measured each pair separately. All 16 measurements contained the six fields. The diagnostic agreed with the existing extractor's corresponding style values for every pair. Reversing page order or supplying four copies of each with repeated IDs preserved the profile and joint counts. These are different analytical roles in a shared publication, used to challenge the diagnostic. They are not a sample of independent template decisions.

| Joint matches per pair | Issuers |
|---|---|
| 2 of 2 | CIBC, Laurentian Bank, National Bank of Canada, KONE, Wärtsilä |
| 0 of 2 | TD, Scotiabank, Equinor |

**Agreement can preserve a detection error.** Inspect the [CIBC impaired-loan page](https://www.cibc.com/content/dam/cibc-public-assets/about-cibc/investor-relations/pdfs/quarterly-results/2025/q425presentation-en.pdf#page=24) and [digital trends page](https://www.cibc.com/content/dam/cibc-public-assets/about-cibc/investor-relations/pdfs/quarterly-results/2025/q425presentation-en.pdf#page=33). On both pages the detector landed on the dark subtitle below the red title. All six attributes agreed twice. Reproduce by passing these two physical pages to the example above and inspecting the measured cap bands against the page images. The next check should verify the selected element against the visible heading before transferring any style. No automatic acceptance threshold follows from these controls.
