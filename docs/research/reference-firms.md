# Thirty M&A advisers for public design references

Selected 22 December 2026. The aim is to give a boutique a smaller set of relevant public examples. Membership makes an exhibit eligible for review. It does not give a deck a quality score. Preserve the firm's own approved template and the user's chosen deal reference.

## Selection

The first 20 are the [Mergermarket 2025 global M&A financial advisers by announced value, page 3](https://www.pwc.com/ee/en/insights/assets/Mergermarket-Global-Regional-MA-Financial-Advisor-League-Tables-2025.pdf#page=3). The latest complete year provides a consistent baseline. [Mergermarket's nine-month 2026 review](https://ionanalytics.com/insights/mergermarket/goldman-sachs-jpmorgan-sustain-9m26-ma-rankings-lead-amid-3q-slowdown/) confirms the same leading three firms. The ten additions are an editorial selection for mid-market and specialist coverage. No provider ranks these 30 by slide quality.

| Area | Firms |
|---|---|
| Global value, 1–5 | Goldman Sachs, JPMorgan, Morgan Stanley, BofA Securities, Citi |
| Global value, 6–10 | Evercore, Barclays, Centerview Partners, Wells Fargo, Jefferies |
| Global value, 11–15 | UBS, Lazard, Deutsche Bank, RBC Capital Markets, Rothschild & Co |
| Global value, 16–20 | Moelis, Nomura, Allen & Company, BNP Paribas, PJT Partners |
| Middle-market comparisons | Houlihan Lokey, Lincoln International, William Blair, Piper Sandler, Raymond James, Stifel / KBW |
| Additional sector and independent advice | Guggenheim Securities, Macquarie, Qatalyst Partners, Perella Weinberg Partners |

The additional pool draws on [LSEG's 9M 2026 mid-market review, pp. 3–5](https://www.clairfield.com/wp-content/uploads/2026/10/LSEG_9M_2026_midmarket_Clairfield.pdf#page=3) for worldwide, US and regional activity and [FactSet’s US Flashwire, October 2026 edition, p. 5](https://go.factset.com/hubfs/mergerstat_em/monthly/US-Flashwire-Monthly.pdf#page=5) for specialists. Search terms included global M&A adviser rankings 9M26, FY25 financial advisor value tables, worldwide mid-market and named independent advisers. Advisory volume cannot validate typography. Use the [dated template evidence](design-editions.md) and [direct review of recent adviser pages](modern-advisers.md) before transferring a treatment.

## What the source check changed

I reviewed one recent non-boilerplate exhibit for each of the six advisers with analytical pages in the first eligible pool. Preference went to trading comps, football fields and transaction overviews within the newest filing, then to pages with more than 150 characters. This was a diagnostic check on known material. It does not establish a visual ranking.

| Inspected image | Observation |
|---|---|
| Barclays, 0001213900-26-114469, c2 image 16 | Three grouped comp sections use tight consistent column alignment. Keep the two-level header structure when the metrics need it. |
| Centerview, 0001193125-26-377066, c6 image 15 | TD Cowen appears in the footer despite a single-bank page label. The full exhibit now fails the joint-credit check. |
| Houlihan Lokey, 0001104659-26-120740, cii image 5 | Different widths and subtotals distinguish transaction mechanics and premium analysis. |
| Jefferies, 0001213900-26-123393, cvii image 11 | The low and high assumptions align with their plotted range. Strong colored bands require a separate taste decision. |
| Moelis, 0001140361-26-045394, c10 image 3 | The reference markers pass through all valuation ranges and the supporting assumptions sit alongside them. |
| Morgan Stanley, 0001104659-26-120740, cix image 4 | The transaction summary uses five large blue blocks. The name alone cannot qualify this treatment for a lighter brief. |

## Enforcement and coverage

The [approved names and aliases](../../src/firm_memory/reference_firms.py) apply to new public visual library and cross-bank pack builds. Exact names are resolved before splitting compound credits. Missing adviser names never qualify a page. If any populated adviser label in an exhibit cannot be resolved completely, the entire exhibit is excluded. Separate exhibits in the same transaction remain eligible. The checks rely on available metadata and can miss credits absent from every record.

The source archive remains available for facts and historical comparison. Its 1,668 qualifying public pages represent 18 firms before benchmark exclusions. The current training split has 901 candidate pages. The first name-only pass admitted 684 from eight firms. Checking joint credits across the exhibit leaves 682 from seven firms across 11 accessions. Moelis contributes 295, Morgan Stanley 149, Houlihan Lokey 100, Barclays 58, Jefferies 56, Goldman Sachs 12 and Rothschild 12. The last two have only boilerplate in this split. Coverage is concentrated. Preserve holdouts and add original, dated books from missing firms.

The unrestricted control had 20 eligible types, nine with surviving layouts. The curated page-only pass yielded 13 types, four with layouts. For curated public descriptions that would otherwise disappear, the builder replaces the adviser name in place and requires at least six remaining words including the replacement. The final build has 13 types and 39 suggestions. A second build agreed, and all entries were read through visual_types and visual_type. Matching the returned layouts back to the source descriptions identifies five firms in the 39 suggestions. Moelis supplies 13, Jefferies 12, Houlihan Lokey 10, Morgan Stanley 3 and Barclays 1. This checks data availability. It does not establish a quality gain.

Run `firm-memory library build --root corpus --out corpus/library-adviser30.json` and supply that file to the server's `--library` option. Existing exported files are unchanged. Generated packs with metadata from an earlier roster must be rebuilt or omitted. Manually supplied Markdown without provenance is outside that guarantee. Use `curated=False` on the Python builders for a deliberate unrestricted research replay. No model call is required to build the visual library.
