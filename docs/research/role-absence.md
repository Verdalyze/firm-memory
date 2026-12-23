# Detecting when there is no complete comparison

[V08 exploratory challenge](protocols/V08.md), 23 December 2026. A reviewer mapped 16 additional fiscal 2025Q4 exhibits to 48 later quarterly reports from the same eight [V06 issuers](protocols/V06.md). The ranker received the task and one old page. Predictions were frozen and independently replayed before opening the later answer key. One primary reader, plus a second check of targeted discrepancies. This is development data, with shared issuers, repeated files and six queries per issuer.

Thirty Canadian cases and eight Nordic cases had complete answers. Seven Nordic cases were absent, three were partial. There were no tied valid pages or missing files. Consequently, region, mix of roles and missingness are confounded. The three-measure agreement rule failed to reject three of ten incomplete cases. A ranking should produce review candidates only.

| Method | Correct first on 38 | In top three | Wrong first on complete | Abstained on complete | False on 7 absent | False on 3 partial | Returned a page after correct one removed / 38 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Previous position | 11 | 11 | 24 | 3 | 1 | 3 | 24 |
| Task words | 31 | 36 | 7 | 0 | 7 | 3 | 38 |
| Approved earlier text | 38 | 38 | 0 | 0 | 7 | 3 | 38 |
| Edge grid | 33 | 35 | 5 | 0 | 7 | 3 | 38 |
| Two text rankings | 38 | 38 | 0 | 0 | 7 | 3 | 38 |
| Text and edge fusion | 34 | 37 | 4 | 0 | 7 | 3 | 38 |
| Agreement rule | 31 | 31 | 0 | 7 | 1 | 2 | 7 |

The last column is a separate synthetic test. For the 38 complete cases remove their mapped page only from the candidate dictionary. Retain previous example, task and all other indexed pages. No file was altered. The review rule still selected seven alternatives. A system can agree with itself on the wrong question.

## Failure mechanisms

- In [Wärtsilä 2025Q4 p9](https://www.wartsila.com/docs/default-source/investors/financial-materials/interim-reports/q4-2025-result-presentation.pdf?sfvrsn=b2910a42_1#page=9) three business segments break out deliveries. [2026Q2 p9](https://www.wartsila.com/docs/default-source/investors/financial-materials/interim-reports/w%C3%A4rtsil%C3%A4-q2-2026-result-presentation.pdf?sfvrsn=47f6f342_1#page=9) and [Q3 p8](https://www.wartsila.com/docs/default-source/investors/financial-materials/interim-reports/q3-2026-result-presentation.pdf?sfvrsn=8c3ec842_2#page=8) cover two. Even the agreement rule accepted both. The missing business was Energy Storage.
- [Q3 p16](https://www.wartsila.com/docs/default-source/investors/financial-materials/interim-reports/q3-2026-result-presentation.pdf?sfvrsn=8c3ec842_2#page=16) reports Energy. It cannot replace the [standalone Storage update](https://www.wartsila.com/docs/default-source/investors/financial-materials/interim-reports/q4-2025-result-presentation.pdf?sfvrsn=b2910a42_1#page=22). An [expected annual impact on Q2 p23](https://www.wartsila.com/docs/default-source/investors/financial-materials/interim-reports/w%C3%A4rtsil%C3%A4-q2-2026-result-presentation.pdf?sfvrsn=47f6f342_1#page=23) cannot supply a realized quarterly result. A measure, scope, period and observed versus forecast status all matter.
- Three KONE reports discussed China without the required quantified property investment and housing starts. Equinor reserve language in disclaimers supplied no three-year replacement measure. A search for related vocabulary will still succeed.
- During original page mapping two flattened-text readings needed corrections. KONE's [Q4 p13](https://delivery-p157703-e1667111.adobeaemcloud.com/adobe/assets/urn:aaid:aem:38336cd7-33b0-485a-9f54-548ce15e4ac3/renditions/original/as/KONE_Q4_2025_Presentation_Final.pdf#page=13) assigns 1,761 to 2025 and 1,908 to 2020. Laurentian's [Q4 p14](https://assets.ctfassets.net/b5xlbty9p8dy/7aULu7d2vNgaBbn0fN8Sgb/d27ed4bec35f0c5432dad942975224ff/investor-presentation.pdf#page=14) assigns 36% to Marine and 12% to Other. The CIBC full-year and fourth-quarter ratios also differ. Corrections to the preliminary notes left the selected pages and comparison definitions unchanged.

## Reproduction

Apply `scripts.design_roles.propose` to the [16 public prompts](protocols/V08-tasks.jsonl). Build `old` from the one-based anchor and its text and edge grid using `_read`. For each 2026 issue in the same series, use its complete interior text and grid dictionaries. Repeat with the one mapped entry removed from each. Join predictions and labels by task ID and issue, checking the input hash. No target labels enter ordinary predictions. Earlier predicates had already been selected after other studies on these files. No credit for partially supported cases.

Original predictions reproduced exactly with SHA-256 prefixes af816c5542e7 and b124a24ec1e8. The removal run reproduced e12895026aba and 8354c281aceb. Label SHA-256 was `5d3b805813ddda0f35b96c1c2b869b7bd436535a78d18ddd2bccdd079b5da5b7`. Published prompts are newly written task descriptions. Keep originals and extracted evidence local.
