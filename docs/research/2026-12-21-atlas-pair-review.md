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
