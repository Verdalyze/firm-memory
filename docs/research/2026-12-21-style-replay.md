# What changed when we restored the bank graphics?

Five exhibits were reviewed in three states. The first simplified the designs. The second restored missing relationships. The third changed only color using manually reviewed roles from each bank image. The color experiment is separate from the delivered typography and logo revisions. These are open-reference measurements on five selected deals. A same-family company template can appropriately resemble other work for that company.

Run `python -m scripts.studio_palette` followed by `python -m scripts.studio_diversity` using the local packets and prior exports. The latter reuses the image descriptors from the visual retrieval study. Exclude the top and bottom 15% and side 5% on each image. For each metric compare each page with its mapped original by cosine similarity, then separately compare the ten pairs of different deals by one minus cosine similarity.

| Measure | Source set | Simplified | Richer structure | Richer structure plus source colors |
| --- | ---: | ---: | ---: | ---: |
| Color similarity to the mapped page | 1.000 | .562 | .586 | .797 |
| Ink placement similarity | 1.000 | .541 | .564 | .564 |
| Edge distribution similarity | 1.000 | .587 | .665 | .663 |
| Cross-deal color distance | .481 | .351 | .344 | .400 |
| Cross-deal ink distance | .551 | .571 | .565 | .576 |
| Cross-deal edge distance | .488 | .446 | .416 | .422 |

The event and ownership examples were outside this experiment. The body edge comparison improved against four of five references, but pairwise edge diversity fell. Dropping any single deal retained the decline. This measurement cannot identify a funnel or distinguish a stage from a percentage. Matching a color histogram can also reward an illegible page. Use the [visual inventory and relationship checks](2026-12-21-exhibit-depth.md) and human comparison before selecting the actual deliverable. The user preferred the revised Personalis and Forian designs, including their additional layers, with lighter labels requested.

## Reproducing the review files

Run `python -m scripts.studio_finish` then `python -m scripts.studio_depth_review --finished` after assembling the reviewed outputs. The first eight pages retain company-specific style. The remaining cases cover geography, vessel counts, charter periods, ownership flows, diligence intensity and price history. The comparison uses the original images and the working PowerPoint exports. It keeps the mapping separate from the editorial studies. Historical source files remain unchanged.

The optional local hd directory contains manually selected PNG assets, each with the source URL and usage note in its manifest. A file with more pixels can still be blurry. Inspect it at presentation scale and at high zoom. Some official brand variants postdate or differ from the historical image. Use the original filing for historical identity. The local research selections grant no reuse rights. Use approved, licensed marks for client deliverables.

## Typography and image pass

Keep different companies’ templates distinct. The Forian bridge uses regular 14 pt for the weighted figure, coverage and remaining gap. IHS ring centers use regular 25.5 pt in place of bold 35.25 pt. Stage counts and the Personalis matrix retain their structure.

Across 33 replaced placements (17 Personalis, 8 IHS, 6 Penske, 2 AvidXchange), the median ratio of embedded image width to displayed width at 1920 pixels rose from 0.75 to 9.04. Two originally met or exceeded one pixel per displayed pixel. All 33 now do. This measures available sampling resolution only. The remaining filing crops are outside this denominator. Some current marks, including Danaher, differ from the historical artwork. Treat this version as a legibility experiment.
