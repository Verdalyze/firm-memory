# CO02 · Sealed inputs for the three reading conditions

23 December 2026. [Design](CO02.md) at `11f757c`. All checks below preceded the first reader in stage 2. No outcomes from this comparison were available. The local study directory is `corpus/research/conditions-02/`. Raw exhibits, prompts, answer keys and reader responses stay local.

## Sources and adjudication

The 12 books span 11 filings. Houlihan Lokey and Morgan Stanley share a filing, so report joint exclusion as a sensitivity. All 432 image references were matched to original HTML in physical order. Preserve original bytes, text offsets and associated image digests. The transcription consists of decoded text nodes following the image up to the next image, with normalized whitespace. No OCR, added logo names or adjacent-page repairs.

Ten image-only planners wrote six questions each. Ten separate readers answered the identical questions using the original images in reverse order within their batches. Both sets of first responses are sealed. Initial agreement was 57/60 for comparison classification and 53/60 for population. Both readings could identify the same numbers yet disagree about the type of comparison.

- K7114 has a static equality with one peer. There is no movement to or from parity. K3166 is monotone but the offsets have different signs relative to the specified middle case. This is a scenario comparison. K8165 describes a method without results. Accept a justified statement of missing evidence.
- K3840, K7497, K5345 and K8165 do not show cohort movement. K6305 and K3764 have uncertain contributors despite a named set or a common share count. K1480 compares a subset with a broader pool. Keep observed count changes, different pools, changes in scope and uncertain coverage separate.
- Narrow K2518 and K6441 to the first displayed metric, revenue. Narrow K1480 to the first displayed basis, book value. Both initial answers covered these components. Preserve their original questions and responses, including the secondary EBITDA crossover on K2518. This fixes one primary endpoint per page before testing.

No unresolved classification. The locked set includes 14 sign differences, three movements to or from parity, 28 stable comparisons and 15 nonanalysis pages. Accept named qualitative evidence where the question requires it.

## Availability before dispatch

Of 512 literal anchors from the two first readings on pages with transcription, 511 survived a whitespace-insensitive check. A logo name was missing. This counts strings only. For example, one transcription gives histogram series in reverse order relative to the headings.

| Transcription | Pages | Rule |
|---|---:|---|
| Direct | 28 | Labels and values together in rows or prose |
| Ordered | 13 | Arrays separated from their headings, recoverable by order or arithmetic |
| Partial | 11 | A needed name, link or qualification is unresolved, including interleaved tables |
| Empty | 8 | Three Centerview and five PWP pages |

Use 41 direct or ordered pages for the shared-evidence analysis and 28 direct pages for a stricter sensitivity. The primary denominator stays 60. The parent reviewer checked all three disputed classifications against the original images and examined boundary cases K3840 and K7530 (ordered), K4546 and K5568 (partial) against both media. Availability is a manual diagnostic. Never reassign a page after seeing responses.

## Frozen material

Run `python3 verify.py` before dispatch. It checks hashes, coverage, unique aliases, exact questions and the absence of completed answers. Seed 23122603 allocates one page from each book to each of five positions in each arm. Split each position into two six-page packets to keep context short. Only the packet and its named images go to a fresh reader. Retain all 180 responses, seal before assessment and use separate blinded graders. Do not expose availability tags in the grading instructions.

Local reconciliation memo SHA-256 `6919bd0994a39bd2cbb21f4275aec68519b97729215aedb2b96b5f914b030b4d`. The following hashes include 30 packets and 120 images through the packet manifest.

```text
0af8dd0083cdb4b7d3c07b41d7bdb080db02ed3e8dadb598990558e5ded4e7db stage1.py
dea8be40292838321378f446e1ce217c0f464490176c463911101bfb45444024 source_check.py
dbef36090445a8a4687318f7a865805d9bd0d027f197e7d8e1cf0f707204b675 lock.py
afc09429f77c317413a51434abaa552073c37905e9d894b0c4e4404208c41db1 assess.py
eaf212a4928f3ee49d6cfffdf2de030dcc387b7da72c34470f1bbc45fc814826 reconcile.py
b570c9d093580dec8daa322c695c5767c236e789670b1b61d6d739893a615eb5 prepare.py
db22537d251ed7b9c326c822e0a99c8e2f53ea0217dc30ab100c1e9b24c9a60c verify.py
398676802700a35ead976f89fcd0335449ad20e8e2131f83b10ac46abf34a999 reserve.jsonl
c025b016e365efff87c2b39f0afb4f7da2dd1ec8a57763fa05692c71a56dc8d6 order.jsonl
6fea8b388d288009f1ec138355be795e645a0c495808713ab134afa8e886c29f p-receipt.json
9a260a194604fc15f21eb94bad7a2bd90274b592ca1affb5df7a4a7b98304192 v-receipt.json
0a568ceb11f2469046c465f45db1646ad5aa6798236523cc535354d5c97ce9a2 respondent.md
0c8f75275b74b4d7183551e06c0109c6edcf7525d79c9efbbde4bdc02be5e21f key.jsonl
94f0fc90158be8b034560827883132e2d256656ab42188fc81d999815c6bd372 alloc.jsonl
ae05a90810bed81bac45cbd22df2ba44a8fcd84ddbefe60408ab7682fd293c89 packet-receipt.jsonl
```
