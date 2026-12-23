# H26-strip | A dollar value needs a role and a date

The [screen](H26-strip-screen.md) identified 15 distinct target issuers for review after removing A and R issuers. Four had already informed the v3 pack that underlies v3b. The 11 remaining targets and [Nordstrom](Exchange-nordstrom.md) are potential test families. This is an eligibility queue. No generation is authorized by a screen, and the 24-page target remains unverified.

The first retrieval used annotations and heading or method cues, returning 132 of 4,293 indexed page records. A second search for missed titles and non-leading headings found 45 more pages, including Forian and ReNew. Multi-filer duplicates and revisions were grouped manually. ReNew and its joint filer share identical images in separate accessions. Six missing transaction documents were retrieved from [the SEC](H26-strip-sources.md). The image-only count alone overstates the available independent evidence. Prior exposure includes public archive inspection and diagnostics even for non-pack issuers.

## Substitutions from the same transaction

For the [15 selected controls](H26-strip-anchor.md), all 15 proposed prices appeared in the public transaction text. Deliberately replace each with another real dollar value from that source. The plain substring baseline and the dollar-token check both admitted every substitution. The dollar-token rule rejected all 15 changed units and all 15 added digits. Requiring a transaction phrase nearby retained all 15 intended amounts and admitted 14 substitutions. ReNew was the only correctly separated pair. This is a constructed challenge, not an estimate of production error.

| Exhibit | Intended reference | Other amount from the same document |
|---|---|---|
| Penske | $212 proposal | $195.19 unaffected close |
| Janus Henderson | $49 proposal | $41.63 unaffected close |
| Kennedy-Wilson | $10.90 offer | $7.47 unaffected close |
| Personalis | $16.25 conditional share value | $15.79 unaffected close |
| Walgreens | $11.45 upfront cash | $12.35 illustrative combined low |
| Priority | $8.05 offer | $5.89 closing price |
| WideOpenWest | $5.20 offer | $3.17 annual low |
| TELUS International | US$4.50 cash alternative | US$2.25 cash leg of mixed election |
| TaskUs | $16.50 proposal | $14.38 closing price |
| AvidXchange | $10 offer | $6.89 unaffected close |
| Greenfire | C$11 cash alternative | C$12.50 valuation high |
| Accelerant | $20.25 base price | $19.50 earlier proposal |
| Sapiens | $43.50 consideration | $26.52 unaffected price |
| Forian | $2.17 tender price | $2.16 later close |
| ReNew | $7.02 cash-out price | $5.6 book value |

## Extraction before review

The text selection in e06ac8b returned the selected dollar amount for eight of 15 cases. It returned no text for Personalis, TELUS, Greenfire, Accelerant, Forian or ReNew. Walgreens produced a nonempty result but cut off the actual cash value. Its first matching sentence was 3,776 characters long, and the match began at character 1,339 beyond the 1,200-character budget. The callback needs to preserve the relevant clause and related components. The presence check does not verify full economic terms.

Use the exhibit's date, quote location, economic role, unit and consideration alternative together. The ReNew amendment confirms a price but lacks the underlying analysis packet for a full generation. Keep the control ledger and review comments outside generation prompts. Freeze the actual excerpt per task before any decision experiment.

## Reproduction

From the project environment run the modules scripts.strip_screen (requires Pillow), scripts.strip_shortlist and scripts.strip_anchors in sequence against the frozen atlas and local source files. The hand-reviewed ledger files check-a, check-b and check-c are local JSON under corpus/research/exchange/strip. The pool file SHA-256 is 121e373cbc428dce440bde1f716ba29d4ba966feb410d2f935ddb19f0bcbab98. New filings require new indices and a fresh review. The original public materials, extracted text and labels remain outside Git.

## Exposure clarification, 23 December 2026

The eligibility queue above uses pack membership. In the [broader exposure ledger](../exposure-ledger.md), all 11 non-pack candidates and Nordstrom have already been inspected diagnostically. Six of the 11 are also R02 packet subjects. The constructed substitutions measure rejection of specific strings. They do not establish that a validator binds a number to the right analytical role, date or unit.
