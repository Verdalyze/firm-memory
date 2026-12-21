# R03 | What reviewers miss when they see one page

Both reviewers would have removed a correct bid attribution. Page 3 of the Oak committee materials identifies Ithaca’s $6.05 offer. After receiving that fact, both retained it. A second vote would have reinforced the mistake. Check the cited page before changing a claim.

## Results on the original drafts

Each cell shows the image-only verdict followed by the verdict with a short note from the same public book. The returned model IDs were claude-opus-5-5 and claude-sonnet-5-5.

| Exhibit | Opus | Sonnet |
|---|---|---|
| Bumble process | substantive → cosmetic | substantive → cosmetic |
| Greenfire contribution | cosmetic → cosmetic | cosmetic → cosmetic |
| Greenfire synergies | cosmetic → cosmetic | substantive → cosmetic |
| Mister Car Wash history | substantive → cosmetic | substantive → cosmetic |
| Mister Car Wash plan | cosmetic → accept | cosmetic → cosmetic |
| Plan with swapped growth | substantive → substantive | substantive → substantive |

Both passed the [primary screen](R03.md). Each identified 6.4% for 2026 and 8.7% for 2027 on the damaged forecast and left the clean row alone. This tests one planted error. The [follow-up](R03-context.md) supplied those numbers, so it provides no additional test of detection.

Across five undamaged drafts, the reviewers agreed on severity four times in the first pass. Five of ten reviews initially requested substantive changes. None did after the notes. Several objections concerned dates visible on book covers. The reviewers still questioned how $443 million of tax savings related to $92 million of incremental synergy. The source provides no reconciliation. Severity alone misses that issue.

These 24 valid reviews concern three deals and two related models. One malformed Sonnet history response in the follow-up was retried before a valid result. The first malformed response was lost. The runner now retains malformed responses locally. The follow-up was designed after seeing initial results and has no repeat-run baseline. No banker judged these slides. The revised versions have not been rescored.

## Changes and verification

- Bumble now cites page 3, restores the scope of diligence and separates shares of all 40 contacts from conversion between stages.
- Greenfire specifies the reserve adjustment and carries both tax pools and annual savings into case C. The two tax figures stay separate.
- Mister Car Wash separates preliminary results from the August plan and labels the $58 million contribution directly.

With the local public corpus and original studio builds present, run python -m scripts.r03 manifest to check the frozen digest. Run the scripts.r03_oak, scripts.r03_angus, scripts.r03_carwash and scripts.r03_review modules in order with python -m. These steps use local inputs. The bundle checks the filed image streams, revised page text and preservation of embedded workbooks. Native series checks apply to four decks. Oak uses shapes and text. Its renderer checks the exported figures and citations.

For a fresh test, assign unseen deals to page-only, retrieved-evidence and irrelevant-page conditions. Include a deliberately wrong attribution alongside a supported cross-page claim. Count both missed errors and proposed removals of correct facts. Have a blinded reviewer judge design separately.
