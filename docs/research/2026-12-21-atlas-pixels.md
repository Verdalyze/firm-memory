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
