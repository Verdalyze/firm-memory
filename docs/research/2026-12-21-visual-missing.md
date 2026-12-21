# Choosing a component before choosing a layout

The local [visual atlas](2026-12-21-visual-atlas.md) contains relevant patterns that a generic table or summary slide can flatten. We selected 29 examples by visual inspection and linked each to its original page and filing or investor deck. The worklist records the analytical question through a concrete exhibit, the inputs to request and the failure to check. This study measures retrieval quality. It does not estimate how often a generator omits a component.

## What to build first

| Workstream | Generic output | Information to preserve |
| --- | --- | --- |
| Sale process | Stage totals | Bidder funnel with a separate follower cohort, redaction boundaries and reconciliation across party types |
| Transaction structure | Organization chart | Entity control versus capital transfers, with direction and relationship type on each connection |
| Asset contracts | Single milestone date | Shared date axis for committed terms, optional extension windows and uncovered periods |
| Operations | Peer matrix | Mix by metric with matched category colors, unavailable cells, margin strips and period alignment |
| Diligence | Completion percentage | Effort symbols with a defined ordinal scale when no completion denominator exists |
| Industry | Management summary | Forecast series tied to dated quotations and named sources, with uncertainty preserved |
| Portfolio | Regional revenue table | Geocoded property marks linked to authorized photographs and coverage areas |
| Products | Feature list | Actual interface crops and product-family images mapped to the correct offering and date |

Prioritize the process variants and operating schedules. Each table-to-visual conversion can be tested against a conservation rule, such as unique party counts by stage or the difference between committed and optional time. For geography and products, request approved assets before drawing. Leave unknown locations and missing screens unillustrated. A credential needs a verified transaction, role and date. No sampled page supported a standalone transaction tombstone. The observed credential format was an advisory-role ledger.

## Search audit

Starting from 7,599 unique public pages, we searched the existing annotation fields and local text. We excluded obvious valuation phrases in page type and title. This filter misses sections with different names and some valuation material did reach the contact sheets. Retain such false positives in denominators. Sample tagged pages first, then body-text cues, in stable file order within each pool. Increase the cap per issuer from one to two, four and twelve until twelve unique pages are selected. Earlier pools take priority on shared matches. Candidate counts overlap.

| Requested pool | Candidates | Reviewed | Source labels |
| --- | ---: | ---: | ---: |
| Rings and pies | 18 | 12 | 8 |
| Timeline | 28 | 12 | 11 |
| Schedule | 19 | 12 | 4 |
| Flow | 53 | 12 | 12 |
| Funnel | 15 | 12 | 7 |
| Logos | 20 | 12 | 7 |
| Quotations | 11 | 10 | 8 |
| Indicator strips | 18 | 12 | 5 |
| Map | 22 | 12 | 6 |
| Tombstone | 52 | 12 | 12 |
| Product | 60 | 12 | 12 |
| Four panels | 13 | 12 | 4 |

One reviewer screened the 142 pages on contact sheets and enlarged uncertain examples. The first sample included 132 deal-book and ten investor-day pages. A second search used the first 315 text characters in corporate presentations to target visual product evidence and geography. It supplied 38 product and 32 map candidates. Across both passes there were 212 placements, 206 distinct image hashes and 36 company labels. Corporate material is a separate source of design precedents. Never use it as deal evidence.

### Findings from noisy groups

The following zero-based IDs refer to the local contact sheets. They are only valid when the SHA-256 of concatenated 12-digit image IDs in sample order equals `a2dcf94fedfa03fdd3fb2304cdf7bd0896315c7649e51aa666d38b486b4fb91b`. The worklist itself uses the image IDs and checks the source bytes.

- Six of twelve ring and pie candidates showed hollow rings (0, 1, 2, 7, 8, 9). All twelve showed circular partitions. Ring and pie need separate labels.
- Two of twelve flow candidates showed explicit entity connections or a branched process (36, 38). The remaining tagged example used state columns. The nine body-text cues returned no qualifying example.
- Six of twelve funnel candidates showed a narrowing stage graphic (48, 52, 55, 56, 57, 58). Four of four tagged pages qualified, all from one issuer. Only two of eight text cues qualified. Some cue hits used bars or prose instead.
- Two of twelve map candidates encoded concrete geographic regions or properties (94, 105). Faint decorative world silhouettes were excluded. The investor supplement found nine of 32 (188, 191, 192, 195–197, 203, 205, 208), including related animation builds. A separately retrieved quotation page used an event map (77).
- Zero of twelve credentials candidates used individual transaction plaques. The strongest alternative was a logo-indexed advisory record (114).
- Zero of twelve product candidates showed actual product photos or interface screens. The supplemental search found four of 38 (147, 149, 163, 170). Illustrative fleet icons and device workflow schematics are useful separate forms.

Treat counts as diagnostics of these ranked samples. Selection depended on existing tags, shared pages, archive order and manual judgments. The supplemental search changed source and cues together. No estimate of the causal benefit of a search rule or of corpus-wide prevalence follows.

## Local replay

Run from the repository root with Pillow, the full local EDGAR and investor caches, and the existing atlas text and annotations. The first command regenerates the local shortlist and nine contact sheets. The second writes `corpus/research/studio/visual-missing/Worklist.html`. Only explicitly selected source links open remote sites. A local Chrome check decoded all 29 images with no remote requests. Image numbers in SEC exhibits follow manifest order and can differ from printed page numbers.

```sh
python -m scripts.visual_missing
python -m scripts.visual_missing_review
python -m pytest -q scripts/visual_missing_test.py
```
