# Cross-deal choice of the next exhibit

Exploratory diagnostic, 22 December 2026. The earlier [visual census](2026-12-21-visual-census.md) already tabulated issuer rates. This is a reuse test on development data, not a fresh human judgment or ship decision. The question is whether an analyst asking for a visual beyond a table can retrieve a form found on the corresponding bank page of another transaction. No new rendering, private labels or model calls.

## Plan before scoring

Use every accession in the local public EDGAR manifest with a saved slide annotation, original image and a mapped visual family besides table or logos. Archive annotations are noisy proxies. The broad comparison uses a page heading stripped of form words. The strict comparison restricts to the census's subject-only questions. Include all available pages as scored queries even if no candidate with the correct form exists. Group by issuer CIK across all accessions, remove duplicate page hashes, exclude near-identical images within two bits of a 64-bit difference hash, and repeat excluding same or unknown adviser. Describe coverage and remaining leakage explicitly.

Primary measure is top-one form agreement, averaging within each CIK then over CIKs. Also score top-two shortlist coverage. A match requires any one observed non-table form. A multi-form original makes this easier. Compare issuer-balanced frequency baseline, nearest masked title, votes across up to five distinct nearest issuers, and the explicit question's issuer-balanced prior. The question arm is a richer input, not a title-only competitor. Repeat within the strict sample with tables alone allowed as source pages to measure how often a forced non-table chart lacks support. No chosen threshold is a production rule.
