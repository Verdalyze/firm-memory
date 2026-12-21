# What can a firm learn about headings from other transactions?

Use the firm's examples of the same page purpose to propose heading color. Match the page aspect ratio when choosing an origin. Keep font sizing anchored to the actual template. Choosing the adviser alone gave worse height estimates than a global median. Applying every filter together also lost some of the benefit.

## Measurement

The local public archive supplied 1,478 unique bank-attributed pages after removing common covers, dividers and legal pages. We matched title words against Tesseract in the top fifth. A line must start with the first eligible title word, match at least two distinct words and cover at least half of distinct title words. We omitted dark-background text boxes. The 1,310 matched pages supplied reference material. Of 400 candidate nonvaluation pages, 357 matched. Topic selection uses the existing type string, so a transaction overview can still discuss valuation.

Hold out the entire issuer CIK including all books when predicting a page. Use prior bank labels, broad topic and canvas aspect as known inputs. Each prediction takes component medians within issuer then medians across those issuers. References can include valuation pages. References need not predate the query. This tests cross-company transfer in a shared public archive. It does not estimate out-of-time performance or customer satisfaction.

Of 357 targets across 24 issuers, 201 pages had another issuer with a matched page from the adviser. These 201 pages span 11 issuers and five adviser labels, with 81 operating, 57 transaction, 34 process and 29 market pages. Results below average absolute errors within issuer then weight issuers equally. X is first-word origin as a percent of page width. Y and median matched-word height use page height. Ink is the median RGB of the darkest 15% within matched word boxes, scored by channel MAE on 0 to 255. Lower is better.

| References for the 201 supported targets | X | Y | Height | Ink |
|---|---:|---:|---:|---:|
| Global | 2.37 | 2.39 | 0.71 | 29.24 |
| Same adviser | 2.28 | 2.43 | 1.02 | 10.83 |
| Require two other issuers at adviser | 2.37 | 2.69 | 1.05 | 11.70 |
| Adviser and topic | 2.07 | 1.85 | 0.80 | 8.16 |
| Adviser and aspect | 1.59 | 1.69 | 0.95 | 9.51 |
| Adviser, aspect and topic | 1.60 | 1.83 | 0.79 | 9.66 |

Aspect splits at a width-to-height ratio of 1.5. Joint selection backs off to aspect, topic, adviser, then global. Single filters back off to adviser then global. The two-issuer requirement falls straight back to global. Only one adviser had targets in the single-reference-issuer stratum. Topic selection improved ink error on ten of eleven supported issuers. Across **all** targets including unsupported firms, topic selection gave ink error 21.66 versus 29.86 globally. Aspect was explored after inspecting initial errors. Treat the choices as exploratory. Similar designs across issuers, OCR misses, inferred adviser labels and repeated revisions within an issuer can bias the results. Ink measurements cannot distinguish typography, kerning or native theme roles.

## Replay

Run from the project root with NumPy, Pillow and Tesseract installed. Keep caches under the ignored local corpus. The existing retrieval helper supplies normalized adviser names, exact image deduplication and one filing identity per accession.

```sh
OMP_THREAD_LIMIT=1 python -m scripts.research_house_transfer
python -m pytest -q tests/test_house_transfer.py
```
