# Finding charts on public pages without labels

The detector found **406 additional byte-distinct pages** with likely bars or time series after removing known training images. It assigned 307 time-series and 145 bar labels to 445 files, including seven with both. Among those files, 420 had distinct image hashes and 14 hashes also appeared on labeled pages.

## Which evidence helped?

I used the original 7,577 EDGAR page images and the existing chart tags on 2,308 of them. Each of six folds held out entire issuer identifiers. The targets were the existing tag mappings from the visual atlas. Counts below show matches to tags divided by predictions pooled across folds. Scores are averages over 160 randomized trees. These are exploratory results because the same folds informed cutoff and feature selection.

| Inputs | Time series at 0.50 | Bars at 0.70 |
|---|---:|---:|
| Ink and color layout | 24/27 | 5/5 |
| Connected shapes | 47/55 | **45/49** |
| Both | **57/63** | 39/44 |

Layout alone lost most candidates. Adding layout to shapes helped detect series but dropped six correct bar matches and added one error. The export uses the combined model for series and shapes alone for bars. It deliberately misses many examples. There were 212 positive series labels and 242 positive bar labels.

I withheld range charts, stacked bars, share of total, sensitivity analysis, peer tables and operating tables. Each had at most six combined-model predictions at 0.50. Many numerical schedules have similar line patterns and need text to identify their purpose.

## Image check and limitations

I inspected random samples of 20 files per proposed label from the unannotated pool, seeded with 21 per class. All 20 series images showed lines over time, including small panels under a table. All 20 bar images contained bars, including grouped bars and compound displays. The generic label describes visible geometry only. Samples included repeated designs and the pool included other books by familiar issuers. Treat these as spot checks. Users should confirm the precise subtype on the page.

## Reproduce

From the root, use an isolated Python 3.12 environment with numpy 2.5.5, opencv-python-headless 5.1.0.95 and scikit-learn 1.10.0. Run the following command.

```sh
python -m scripts.atlas_pixels
```

The command writes local samples, a feature cache and pixels.json under corpus/research/atlas. The cache assumes immutable SEC files at the same paths. No content is transmitted. The classifier reads only page pixels at inference.

## Follow-up combining text and geometry

Using the same folds, I fitted a fresh TF-IDF vocabulary on each training split and one logistic model per label. Inputs included 5,748 HTML extractions, 1,688 Vision OCR outputs and 141 empty strings. The blend averaged word and image scores. At the same 0.50 cutoff, the number of matches divided by proposals varied by visual.

| Form | Words | Pixels | Mean |
|---|---:|---:|---:|
| Time series | 87/106 | 57/63 | 82/88 |
| Bars | 18/28 | 109/142 | 30/38 |
| Range chart | 13/13 | 0/0 | 0/0 |
| Sensitivity | 79/87 | 1/1 | 29/29 |
| Peer table | 72/86 | 3/6 | 24/24 |
| Operating table | 28/37 | 0/0 | 8/8 |

The blend alone would lose 22 of the baseline series hits. Keeping the pixel baseline and adding blend-only proposals recovered 47 matches among 48 additional predictions. This union found **104 of 212** tagged series with 111 proposals. Bars kept their pixel-only rule. Stacks and share-of-total had no blended predictions at this cutoff.

For range and sensitivity discovery, text alone at 0.40 and 0.60 gave 18/18 and 55/56 matches respectively. I sampled 12 unannotated predictions each for those rules, incremental series, blended peer tables at 0.50 and text operating tables at 0.70. Sampling used NumPy default_rng seeded to 21 separately for each group in sorted path order. The series and range samples each showed 11 clear matches. A broker target bar chart slipped into the series sample and a DCF grid into ranges. Sensitivity candidates included scenario columns and stepped displays as well as grids. Peer predictions included a transactions summary and a standalone plan despite the perfect 24/24 tag result. Several proposed operating tables were DCF schedules or ownership material. I excluded both table types from the export. These thumbnails were a qualitative check, with some repeated pages.

Run `python -m scripts.atlas_fusion` in the same pinned environment after building text.json and the pixel features. The benchmark emits exploratory proposals in fusion.json while leaving pixels.json untouched. It added 72 series, 69 ranges and 194 sensitivity labels on 332 unannotated files before deduplication. The original and proposed labels can disagree. Inspect the underlying visual before using a reference.

### Accurate OCR rerun

The final export uses 5,748 HTML extractions, 1,698 accurate OCR outputs and 131 empty strings. I kept all splits, models and selection thresholds unchanged. The table above describes the first run. The rerun gave these results for the rules used in fusion.json.

| Rule | First matches / proposals | Accurate OCR matches / proposals | Current unannotated proposals |
|---|---:|---:|---:|
| Extra series, blend ≥ 0.50 and pixel < 0.50 | 47/48 | 47/49 | 78 |
| Range, word ≥ 0.40 | 18/18 | 25/25 | 74 |
| Sensitivity, word ≥ 0.60 | 55/56 | 63/63 | 226 |

The new file contains 378 proposals across 375 paths, with 65 additions and 22 removals. No fallback was needed. The expanded series union matched 104 of 112 proposals. Repeating the thumbnail check found ten clear series in 12, including line charts embedded below tables. Two candidates were broker bars and a comparative marker display. All 12 range examples showed intervals. Sensitivity again spanned grids and discrete scenarios. These spot checks support retaining the inferred status of these labels.
