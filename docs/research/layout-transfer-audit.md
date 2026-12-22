# Can the public layout examples serve recent deal pages?

Exploratory source audit on 22 December 2026 against the [14 examples](layout-examples.md) at d0aa537. **The main gap is identifying the analytical job.** Two of six pages tagged trading comps are time series. Two others combine the comparison with a separate calculation or methodology column. Filtering by page shape helps reject some mismatches but cannot determine which relationships to retain.

This is an independent page review without viewing a candidate render. The reviewer knew the catalog and could see the originals. Three deals are in the benchmark exclusion set. None of the selected pages was added to training. No generation, preference test, benchmark score or prospective claim.

## What was measured

Starting from the local manifest, I selected the approved-firm pool with `pack.design_slides(Path("corpus"), set())` for inspection only. Exclude Penske, exclude `pack.BOILERPLATE`, order issuer names by descending latest filing date and then descending name, and choose the exhibit with the most remaining annotated pages per issuer. Take the first page tagged `trading comps` and the first differently tagged page in manifest image order. These existing annotations select cases only. The visible evidence determines layout needs.

Continue down the 2026 list to six complete books. Bumble and Utz lacked the required tag in the chosen exhibit. The reference-book extractor rejected Surgery Partners cxix and Baldwin c6 for ambiguous print boundaries and Bowhead c12 for incomplete text. These three remain unresolved. Six packets covered 174 pages. I checked all six source HTML hashes and all 174 image hashes, then inspected the 12 selected images. The packets are under ignored `corpus/research/layout-transfer-audit/{3,4,5,8,10,11}.json`, in table order. Recreate each with `scripts/reference_book.py`, local exhibit.htm and the two page indices. Use the original packet's image filenames against the corresponding exhibit directory. Page numbers below are one-based packet positions. Dates are filing dates.

| Deal and filing | Canvas | First other page | First page tagged trading comps |
|---|---|---|---|
| [Greenfire, Nov 24](https://www.sec.gov/Archives/edgar/data/1966287/000121390026123393/ea031294901ex99-cviii.htm) | 1500 × 1125 | 5. Keep the mandate qualification alongside the related-party terms and approval conditions. | 15. The upper peer metrics feed a lower implied value schedule. Preserve selected multiples, units, EV and per-share outputs. |
| [Priority, Oct 30](https://www.sec.gov/Archives/edgar/data/1653558/000121390026114469/ea030984401ex99-c3.htm) | 1650 × 1275 | 4. Sequence guidance, price reaction, bid and committee actions. | 6. Indexed returns require a baseline, two series, dated annotations and separate unaffected and post-bid windows. |
| [Accelerant, Oct 30](https://www.sec.gov/Archives/edgar/data/1997350/000110465926120740/tm2628180d1_ex99-cii.htm) | 999 × 750 | 4. Terms in two columns with closing conditions and solicitation limits. | 12. Two peer populations, a pooled summary and two company cases must remain distinct. |
| [Distribution Solutions, Sep 1](https://www.sec.gov/Archives/edgar/data/703604/000119312526377697/d75849dex99cviii.htm) | 820 × 461 | 8. Term and description rows carry rollover, termination and funding conditions. | 18. Seven marked peers beside a methodology column, four statistical rows and separate management and consensus cases. |
| [IHS, May 19](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3.htm) | 1333 × 749 | 2. Offer premiums, enterprise-value adjustments and a separate implied valuation calculation. | 6. One wide schedule. R01 gives a plausible base grid. Retain regional stubs, company marks, period groups and a summary within each segment. |
| [Select Medical, Apr 15](https://www.sec.gov/Archives/edgar/data/1320414/000110465926043531/tm2611660d2_ex99-cxiii.htm) | 1100 × 849 | 2. Follow price through equity value, debt, cash and EBITDA multiples for two forecast bases. | 12. Five years of relative multiples beside a one-year detail window. Keep the same peer definitions, endpoint labels and time basis. |

## Lookup replay and competing explanations

Assign the nearest canvas by absolute aspect ratio difference using the catalog's page sizes. Here the two 4:3 page pairs use `standard`, the two 22:17 pairs use `letter_landscape` and the two 16:9 pairs use `wide`. Call `layout_examples` with role `peer_table` as a deliberately simple proxy for the existing tag. The server itself does not classify slides.

| Screen | Result across six comparison pages |
|---|---|
| Role alone | Returns both R01 and R02 on every query. R02 is portrait in all six landscape cases. |
| Role plus canvas | Two results, both R01, on Distribution Solutions and IHS. Four empty responses. |
| Require an appropriate primary exhibit too | IHS remains a candidate for adaptation. Distribution Solutions also needs a distinct methodology rail. No full fidelity claim without a render. |

Across the six differently tagged pages, none of the existing role descriptions specifies transaction terms, an event chronology or offer-to-enterprise-value mechanics. A share-count bridge changes ownership balances and cannot stand in for the debt, cash and valuation adjustments. The two pages per deal are paired observations. Only one of six deals had a plausible same-format base grid on this screen. This sample deliberately overrepresents peer analysis and does not estimate overall deal-book coverage.

Test two extensions first. Compare paired histories with event windows on Priority and Select Medical, then try an offer bridge with separate forecast columns on IHS and Select Medical. Keep source dates, company identity, calculation sequence and period-specific assumptions as blocking checks. Reserve different deals for a prospective evaluation.
