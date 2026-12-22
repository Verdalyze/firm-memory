# Retrieving a dated unaffected price from the proxy

A draft for Soho House inferred $4.91 from a premium. The full proxy explicitly names the close and date. Five of six [new public documents](H26-strip-sources.md) have explicit market closes for our selected questions. The sixth is a hard negative. Their first inspection motivated this exploratory test.

## Split and scope

Develop on Soho and the six newly retrieved proxies. Separately check the other 19 A and R accessions using an offline retriever frozen before inspecting the two new annotation passes. These deals were seen by previous research so this is a transfer diagnostic. The input fingerprint is 3a0a3a668ddbf209fef5ed647e475ca04afb1d3ba90c56497589c63a4b6cf93f, the SHA-256 of sorted accession plus proxy.txt SHA-256 pairs concatenated in that order. Do not use candidates, scores, rubrics or gold labels as retrieval inputs.

Two independent readings by OpenAI agents blinded to each other's output. Seek an explicitly stated closing share price on the unaffected date preceding the first public deal reports, leaks or initial offer. Earlier disclosure takes precedence over a later signing date. Record ambiguous, absent and explicit states, price and ISO date. Split the first reading by set. The second reading covers both. Related models can share bias. Count only matching explicit pairs as a positive key. Report every disagreement separately and flag predictions on nonconsensus or ambiguous rows for review. Preserve all exclusions.

## Offline comparison

Compare a literal unaffected phrase detector with a broader phrase detector including media and trading-day cues, then add a dated join to a separate close quote. No backward arithmetic or external price feeds. Preserve the source location and do not silently drop conflicts. The unit is one issuer. Count correct exact amount and date pairs among confirmed positive keys, wrong outputs and abstentions. Separate unmatched outputs on ambiguous or disputed documents. Report counts alongside agreement and named failure modes. Never insert an uncertain price by default.

The question is whether retrieval earns a separate reviewer suggestion, with at least one additional correct price and no extra confirmed errors versus the literal baseline. Failure leaves it experimental. The diagnostic cannot establish production accuracy. Keep the product route and H25 unchanged.

### Frozen implementation choices

The development cases exposed dates attached to other clauses, historical proposals and a signing-date close on a separate line. Separate clauses at bullets, semicolons and a change of date after a conjunction. Use report, article, rumor, media, speculation and initial announcement cues. Use the separate date join only when the same-clause detector returns no direct candidate. When more than one distinct pair remains, abstain. These choices were made on development data only, before loading the 19-deal keys.
