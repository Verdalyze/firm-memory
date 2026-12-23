# What a recent-only filter costs on real transaction books

Exploratory audit on 23 December 2026. The role and design checks below are open-reference. There is no model call, preference rating or claim of market coverage. A hard date boundary can remove an otherwise permitted exhibit type in a small archive. The [review command](../reviewed-library.md) now supports this experiment without rebuilding a pack or modifying the original archive.

## Denominators

The ordinary selected-adviser and benchmark exclusions yielded 682 records. Four belonged to two CIKs apiece in a single co-filing and counted twice. Keeping all co-filers on each joint record left 678 distinct filing pages and 673 distinct image hashes. The initial candidate implementation created a checklist that it could not read back. A reviewer found this on the real corpus and reproduced unsafe output overwrites on fixtures. The corrected pending checklist returned zero entries, as intended. Both new commands reject existing outputs.

We read the original cover images of all 23 multi-page eligible exhibits. Their 649 records came from four transaction families. The other 29 distinct records had just one eligible page per exhibit. The filing dates for all 649 are October or November. The cover distribution tells a different story.

| 2026 cover month | Jan | Feb | Jul | Aug | Sep | Oct | Nov |
|---|---:|---:|---:|---:|---:|---:|---:|
| Eligible page records | 28 | 30 | 28 | 388 | 6 | 103 | 66 |

A rolling cutoff of 23 June would include all 649 by filing date and 591 by cover. The [January](https://www.sec.gov/Archives/edgar/data/1653558/000121390026114469/ea030984401ex99-c2.htm) and [February](https://www.sec.gov/Archives/edgar/data/1653558/000121390026114469/ea030984401ex99-c3.htm) Barclays books account for the 58-record gap. A second review of all 68 JPEGs in those two exhibits found ten omitted uncredited contents and divider pages. Of the 58 eligible records four are covers or disclaimers. Each of January's 26 analytical pages has a counterpart in February, alongside two new February pages. None of these 26 pairs has identical bytes. Twenty-two pairs differ on at most 32 of 1,024 adjacent-column brightness comparisons after resizing the grayscale images to 33 by 32. Small differences can change substantive figures. Treat these as related observations and keep both source versions.

## Review and replay

For an intentionally narrow quality check, we viewed 105 candidate analytical images across seven books. We selected common roles, visible hierarchy, a readable exhibit, coherent direct labels or aligned notes and distinct analytical purposes. We held back repeated structures, boilerplate, misleading role assignments and weaker examples. A page can still contain a stylistic choice the owner would reject. This is a diagnostic subset for coverage, without permission to use a bank's wording or brand as a client instruction.

The selected image indices are one-based within each exhibit. Retain the local readings and set the same original cover date on each included record in an exhibit. Only these 54 pages were marked include in the local comparison. No approval file is distributed.

| Public exhibit | Cover | Image indices |
|---|---|---|
| [Houlihan Lokey, Accelerant](https://www.sec.gov/Archives/edgar/data/1997350/000110465926120740/tm2628180d1_ex99-ciii.htm) | 2026-08-13 | 5, 6, 7, 12, 14, 17, 19, 21, 37 |
| [Morgan Stanley, Accelerant](https://www.sec.gov/Archives/edgar/data/1997350/000110465926120740/tm2628180d1_ex99-cix.htm) | 2026-08-13 | 5, 10, 13, 15, 16, 17, 18, 20, 21, 23 |
| [Moelis, Penske](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc12.htm) | 2026-11 | 2, 6, 7, 9 |
| [Moelis, Penske](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc4.htm) | 2026-08-18 | 6, 8, 14 |
| [Moelis, Penske](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc9.htm) | 2026-10 | 2, 5, 6, 15, 16, 17, 20, 21, 47, 48, 54, 61, 81, 82, 90 |
| [Barclays, Priority](https://www.sec.gov/Archives/edgar/data/1653558/000121390026114469/ea030984401ex99-c3.htm) | 2026-02 | 5, 6, 7, 17, 19, 20, 21, 23, 33 |
| [Jefferies, Greenfire](https://www.sec.gov/Archives/edgar/data/1966287/000121390026123393/ea031294901ex99-cviii.htm) | 2026-11-08 | 5, 6, 11, 14 |

Hold the upper bound at 2026-12-23. Rebuild once per start with a different output file. Both the chart and the layout signals use the same prefiltered set. Each returned entry requires five pages and two advisers.

| Earliest permitted document | Reviewed pages retained | Entries | DCF | Football field | Precedents | Trading comps | Transaction overview |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 Jan | 54 | 5 | 5 | 5 | 8 | 17 | 6 |
| 23 Jun or 1 Aug | 45 | 3 | – | – | 6 | 14 | 6 |
| 1 Sep or 1 Oct | 23 | 0 | – | – | – | – | – |
| 1 Nov | 8 | 0 | – | – | – | – | – |

Management projections had five examples but all came from one adviser. In a limited public library, say that support is insufficient and keep a separate, dated history available for research. A strict build cannot refill gaps from unreviewed data.

## Design failures that date selection alone cannot fix

The October Moelis image 10 was tagged football field despite being a changes table. Image 11 has the actual valuation ranges. Morgan Stanley image 24 was tagged DCF but contains a dividend discount model. Barclays February image 24 was also tagged DCF. It maps an operating schedule to discounted forward prices under different multiples. The image should remain available for that purpose. A broad label such as trading comps grouped a logo grid, stacked peer comparisons, a distribution and a historical multiple chart. Selecting two pages with that label does not guarantee that either answers the analyst's question.

The original free-text descriptions can retain stale wording, confidentiality bands and an issuer name. A dated example is still a reference. Test a structured handoff by analytical purpose and rendered evidence before a client-facing change.
