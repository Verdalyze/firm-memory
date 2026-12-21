# Can another analyst reuse the first exhibit returned?

A blinded visual review of the first matches from the atlas at revision `3418ec3` found a shared filing between several purportedly independent references. It also revealed a gap in coverage. On 16 of 32 queries, neither first result supplied a useful analytical approach. On investor-day pages this happened seven times in eight.

## First-result review

I sampled eight examples each from valuation, business, newly discovered deals and investor days with seed 20261222. The script randomized candidate order separately for each query and shuffled the rows. I inspected the original pages resized for side-by-side review, recorded choices before decoding the order and ignored tag matches. Composition considers the arrangement and geometry of the principal exhibits. Analytical usefulness requires a transferable comparison, calculation or decision structure. A shared topic alone earns no credit. Each axis allows a preference, two equally useful results or neither. The output measures relative preference. A losing candidate can still be useful.

| Axis | Words plus geometry preferred | Geometry preferred | Equally useful | Neither useful |
|---|---:|---:|---:|---:|
| Composition | 9 | 5 | 5 | 13 |
| Analytical usefulness | 10 | 1 | 5 | 16 |
| Composition after excluding same-filing queries | 9 | 5 | 3 | 13 |
| Analytical usefulness after excluding same-filing queries | 10 | 1 | 3 | 16 |

Four queries returned the same candidate in both modes. The reviewer was one OpenAI agent. Sampling was deliberately balanced across selected sets, which overweights rare exhibits. The review covered visible structure at contact-sheet resolution. It did not check detailed typography or calculations. No population accuracy estimate follows from these counts. This is a different task from finding a shared label among five results.

## Failure mechanisms and useful pairs

* **Identity leakage.** Filing `0001193125-26-398221` was indexed under both `1283718` and `1848763`. In the original neighbor export, 296 of 6,951 deal queries returned a sibling from the same accession first in combined search, and 293 in geometry search. All were from that filing. Two sampled queries, `g136127dsp153.jpg` and `g136127dsp027.jpg`, got joint wins through this shortcut. Group all exhibits of one filing together before scoring. Recheck amendments independently.
* **Background dominates content.** The dark chart on `platform-solutions-11.jpg` retrieved a nearly empty black page and a dark divider. Require evidence of a content exhibit before comparing page colors. Inspect the foreground after background normalization.
* **Complementary modes.** Query `g95008ex99_c2p11g1.jpg` found aligned upper and lower plots in `g10665dsp025.jpg` through layout. The forecast schedule in `g947061dsp091.jpg` better supports tracing earnings into cash flow. Preserve the two modes as distinct choices.
* **Successful transfer.** Query `ny20049415x7_ex-c5slide9.jpg` and combined result `ny20068726x2_excxslide7.jpg` use descending outreach counts through successive deal stages. Query `ny20057455x1_exc4img16.jpg` and combined result `g947061dsp008.jpg` preserve the pairing of an ownership schedule with composition charts. Check voting and economic denominators separately.

## Repeating the study

Run from the repository root with Pillow and the existing local archive. Choose a fresh output directory for each revision. Inspect only the numbered contact sheets before recording ratings. Keep the key, ratings and images local. Use one two-character token per row, composition first and analytical utility second. A or B indicates preference, T indicates a useful tie and X means neither.

```sh
out=corpus/research/atlas/pair-review-replay
python -m scripts.atlas_pair_review --out "$out"
# Record blinded judgments in the local votes.txt before revealing key.json
python -m scripts.atlas_pair_review --out "$out" --ratings "$out/votes.txt"
```

The original sample key SHA-256 was `2deb745a8317fae3e82ee50404c04ae01280015de8fb721590482e6749858d38`. A changed neighbor index can change the candidates. Retain previous results separately.

## Repeat after correcting attribution

The corrected combined search faced a challenger on the same 32 source pages, with fresh candidate order and query order from seed 20261223. Marking preceded decoding. The same reviewer had seen some pages in the previous round and could have recognized a prior candidate. This is a paired follow-up, not an independent validation set. Four pairs showed identical candidates.

| Axis and scope | Challenger preferred | Combined preferred | Equally useful | Neither useful |
|---|---:|---:|---:|---:|
| Composition, all 32 | 12 | 7 | 4 | 9 |
| Composition, 28 changed | 12 | 7 | 2 | 7 |
| Analysis, all 32 | 7 | 10 | 3 | 12 |
| Analysis, 28 changed | 7 | 10 | 0 | 11 |

Among 16 business and investor pages, the challenger led on composition 10 to 0 and on analytical use 6 to 3. On 16 valuation and discovery pages the combined approach led on composition 7 to 2 and analytical use 7 to 1. These small groups suggest offering alternative reference types. They provide weak evidence for automatic routing because the discovery group was assembled by source coverage and includes a mixture of questions.

* For `tm2611054d2_ex99-c3img003.jpg`, the challenger found the aligned composition rings on `BofAInvestorDay_FullPresentation_ADA-185.jpg`. For `tm2611660d2_ex99-cxivimg008.jpg`, it found a consensus comparison on `ny20083135x2_exc9img090.jpg` where the combined approach had returned an appendix divider.
* For `g136127dsp153.jpg`, corrected combined retrieval recovered the analyst target register on `ny20082659x2_ex99-c15img16.jpg`. The challenger returned a forward stock valuation schedule. Both use equity prices, but only the former attributes targets to brokers.
* The challenger occasionally retrieved non-content pages. It returned a legal notice for `us-consumer-cards-12.jpg` and a divider for `ny20049415x7_ex-c5slide9.jpg`. Both approaches selected a divider for `platform-solutions-11.jpg`. Detecting low-information pages before ranking remains a priority.

Repeat the previous commands with a fresh output folder and add `--challenger` on generation. This requires both related and challenger keys in the neighbor index. The sample digest was `f777f3174e2800d67a5da248dad0ef87583cce9b7b8a16af51f3947f5de80630`.

## Independent 32-query follow-up

The next 32 queries excluded all original 32 source images. Each of three fresh OpenAI agents saw the same eight contact sheets in the same masked order and recorded choices before decoding. Each row was judged independently for composition and analytical reuse. A majority chose the outcome. All three agreed on 31 composition judgments and 29 analysis judgments. The agents share a model family, so correlated errors remain possible. The split isolates query images, while companies and retrieved examples can recur.

| Axis | Visual structure preferred | Wording and layout preferred | Useful tie | Neither |
|---|---:|---:|---:|---:|
| Composition | 15 | 7 | 4 | 6 |
| Analysis | 10 | 9 | 5 | 8 |

Six queries had identical candidates. On row 30, the map and sidebar were the better layout reference, but the other page showed the relevant relationship between branch expansion and deposit share. The two tests should stay separate. The atlas defaults to visual structure for design discovery and retains wording and layout as a separate choice. The near tie on analysis does not justify claiming improved analytical retrieval.

The challenger combines word and layout similarity with matching visual types, subject, table presence and a bonus when both pages are investor-day material. It uses labels directly. We excluded it from the label-overlap benchmark because that comparison would reward using the answer. The existing 82.1% score refers to finding a shared label among five results within an annotated subset.

After the blind review, the browser began suppressing likely covers, dividers, notices and very short untagged candidates for substantive queries. Reviewed examples, tagged graphics and detected tables are protected. Across 113 reviewed queries this affected 5 first choices in visual structure and 10 in wording and layout. All 15 had a replacement. In layout-only mode 8 queries lost all suggestions. The original pages remain searchable. An unusually sparse chart can be missed and the replacements have yet to be independently rated.

Generate the holdout sheets with a fresh output directory using the command below. Record three independent rating files named votes.txt, second.txt and third.txt under the local holdout32 directory before decoding. Both ordering and the scoring rules are in the scripts.

```sh
python -m scripts.atlas_pair_review --holdout --out corpus/research/atlas/holdout32
python -m scripts.atlas_consensus
```
