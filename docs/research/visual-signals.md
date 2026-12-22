# What makes an exhibit feel generic?

22 December 2026 • Project Seam, second pass

The [first pass audit](seam-critique.md) found that every substantive page gave the same emphasis to an orange subtitle. A twenty-page sequence included a native table on every page. The larger issue on the heat balance page was that the reader had to work out which inputs combined and where they were lost.

## Evidence and exclusions

Firecrawl discovery and accessible web text, sampled in December 2026. Searches combined AI generated presentations, decks look the same, AI slop, slide design and template terms with platform filters. These are purposive examples. Search ranking, platform access, promotion and unverified occupations preclude prevalence estimates.

- [PowerPoint discussion](https://www.reddit.com/r/powerpoint/comments/1u3xxm9/is_it_just_me_or_do_all_ai_generated_decks_look/) gave the clearest slide-specific criticism. Repeated card arrangements, columns, icons and gradients were recognizable across unrelated content. Some contributors want consistency. Test whether different questions get the same answer structure while preserving the firm's page furniture.
- [Wall Street Oasis, November 2026](https://www.wallstreetoasis.com/forum/investment-banking/ai-is-insane) includes concern about explaining formulas. Separate the financial trace from style preference. A persuasive chart can still be wrong.
- [Shawn Kanungo on Instagram](https://www.instagram.com/reel/Df7SRwFzWjR/) expresses aversion without identifying a reliable visual test. [FlytBase](https://www.instagram.com/reel/DSZeRYMiHEZ/) describes its own assets and template. Neither provides a controlled preference comparison.
- [X discussion of generic UI criticism](https://x.com/edo_lunardi/status/2115920320603533771) concerns interfaces. Exclude it from slide scoring. No usable X evidence supported a color blacklist.
- [many-ppt-skills](https://github.com/brycewang-stanford/many-ppt-skills/blob/main/principles/02-anti-ai-slop.md) flags the risk of enforcing bans against a firm template. [SlideSpeak](https://github.com/SlideSpeak/slide-design-skill) separates style intake from rendering. Both supply implementation hypotheses, with no measured owner preference here.

## Intervention and verification

The original is preserved locally. The new 30-page illustrative CIM is in corpus/research/seam/second-output/Project-Seam-Revised.pptx. Local source is in second/prepare.py and second/exhibits.mjs. The comparison PDF starts with the seven substantive redraws and then shows the remaining pages. Each spread has the original on the left. The previously inspected [public sources and deal context](seam-cim.md) informed the design. There is no matched original bank deck for this fictional business.

| Page | Reading task | Check |
|---|---|---|
| 5 | Compare growth with economics | 2030 revenue of £19.6m over 150 GWh gives £130.7/MWh |
| 10 | Locate physical headroom | 32 MW less 30 MW reserved leaves 1 MW each at Calder and Trent |
| 11 | Trace thermal flows | 75 + 25 + 10 = 100 sold + 10 lost, in GWh. Boiler input is measured as delivered heat |
| 16 | Locate renewal risk | The first two fees sum to £1.92m of £4.8m. Step lengths follow elapsed years |
| 18 | Distinguish interim and permanent costs | 25,000 MWh times £20 less 75% recovery leaves £125,000 annual exposure |
| 25 | Separate project and underlying growth | £5.2m + £1.4m + £1.3m + £0.9m = £8.8m |
| 27 | Size the year-end funding gap | £17m cumulative spend less £8.4m available gives £8.6m. Monthly peak unknown |

The longest run containing native tables fell from 20 to 8 pages. Pages containing native tables fell from 25 to 22. The capacity exhibit still reads as a table despite using shapes. Treat these counts as package diagnostics only. The redesign retains eight workbook-backed charts versus thirteen originally. The custom diagrams are editable shapes and require regeneration to reflect new figures. The step, bridge and gap geometries use the tested scripts/exhibit_geometry.mjs. Manual choices of labels and layout still limit transfer.

Package and geometry validation passed. Inspected all rendered pages, moved the recovery label away from the price line and removed duplicate year headers on page 5. Checked the final PDF against text runs longer than four characters in each slide XML after removing whitespace and ignoring case. This does not catch all overlap or chart defects.

## Preference and transfer

The offline Review.html compares ten pairs at the same raster size. Seven change content organization and styling together. Three retain the underlying table layout (4, 23, 29). Synthetic browser interaction checked zoom, voting, navigation and export. No human votes were generated. Viewing the comparison first can reveal the identity of a treatment. Keep this as development feedback. The gallery cannot establish a cross-deal preference.

[Cross-deal retrieval](visual-transfer-probe.md) found virtually identical top-two coverage for the subject alone and blended retrieval when the adviser differed. [R06](protocols/R06-results.md) found similar choices between two models. Neither experiment establishes owner taste. The earlier local R05 aggregate comparison with an archived Opus judge showed 54/66 shared choices. On the 32 overlapping owner pairs, R05 matched 21 and historical Opus matched 17. No winner established. No live Claude call or owner-label access.

Next test on unseen issuers with new advisers. Hold underlying numbers and prose fixed, vary typography and exhibit form independently, and ask a reviewer to find a specified number before asking for preference. Record answer correctness, reading time and acceptability separately. Include table-only tasks and cases where the required series cross. A shaded gap must abstain on crossings unless split into signed regions.
