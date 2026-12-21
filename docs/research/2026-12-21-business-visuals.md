# Choosing a visual for a business question

This open-reference review covers 22 manually inspected page images from 16 public EDGAR exhibits. We used existing page descriptions to find candidates and checked the visible charts, labels and relationships on the original images. We selected for variety, so the counts say nothing about how often banks use each form. This was a reading exercise and contributes no benchmark scores.

The local index at `corpus/research/business/examples.json` pairs each original image path with a question, a visual form, the comparison it supports and a reading risk. The images and index stay outside Git.

## What does the arrow mean?

Ask a reader to finish the sentence “Following this arrow tells me …” before reusing a diagram.

| Question | Useful device | Check before circulation |
| --- | --- | --- |
| Which work requires a decision? | A labeled go/no-go arrow between current preparation and conditional outreach | Name the decision and make clear which work can already start. |
| How could talks end? | A fork from negotiations to alternative outcomes | Preserve the direction of each branch. Equal widths imply no probability estimate. |
| Which events coincide? | Time chevrons shared across company, industry and economic rows | Distinguish expected dates from confirmed ones and flag open-ended periods. |
| What happened first? | Callouts anchored to a history arrow | Use a scaled axis if elapsed time matters. |
| What precedes the bid deadline? | A vertical sequence with a marked deadline | Read dates for overlap. Switch to parallel schedule bars if concurrency affects the decision. |

## What could change the conclusion?

- **Revenue visibility.** A rising total can coexist with a shrinking contribution from named projects. Split unidentified work into its own layer. Check separately which named projects have signed contracts.
- **Acquisition strategy.** Flat annual spending can support rising earnings as successive cohorts accumulate. Retain the acquisition year for each layer and compare returns with the capital spent on the same cohorts.
- **Operating exposure.** The same counterparty can represent a share of revenue and a share of ownership. Repeat its label and state both denominators. A map answers where assets sit, while rent weights answer how concentrated income is.
- **Forecast confidence.** Pair management estimates with consensus and show contributor counts for each year. In one reviewed page, coverage fell from eight brokers to four while the final revenue estimates still looked almost identical.
- **Peer performance.** Keep companies in the same order across growth and margin panels when the question concerns both measures. Label each median on its own scale and distinguish a multiyear growth rate from a single-year margin.

See the [reference-book workflow](../reference-book.md) before adapting any example to a deal.
