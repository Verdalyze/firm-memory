# Protocol AC: house style from native .pptx (wave 5 AC)

Registered 23 December 2026 on branch `wave5-ac`, before `extract_pptx` was run on any deck in this wave. Results
are appended to `docs/research/2026-12-23-wave5-ac-native.md` only. Rules below are not edited once data exists.
No model calls.

## Question

Firm Memory's real input is a firm's own Office files. How completely does `style_extract.extract_pptx` recover a
house-style profile (docs/design/house-style.md, schema 1) from a native .pptx, and how far can it be extended?

## Part 1: round trip on our own renderer

**Profiles (development set, 9).** The 4 bundled profiles (`src/firm_memory/styles/*.json`); the 3 auto profiles
of swarm A (`firm-memory-style-extract/auto-*.json`, already `renderable` over the neutral base); two wave 4 Z
variants that switch on the table and number fields no bundled profile uses:
`goldman-sachs+zA` (band_fill, subtotal_bold false, ratio_italic false, indent 0.02, max_width 0.8, header_rule
null, numbers.negative parens, numbers.dollar first_total) and `morgan-stanley+zB` (band_fill, subtotal_bold true,
ratio_italic true, indent 0.012, a 1.5 pt header rule, a row rule, numbers.negative minus).

**Content (fixed, 45 pages).** The 35 bench pages of `corpus/bench/runs/claude-sonnet-5-5-xbank-v3b-native-
20261222081803` (tables, labelled panels and football fields); two pages written for this wave (`summary`:
ratio rows, negatives both ways, `$` on every row, a subtotal and a highlight; `bridge`: an EV-to-equity build);
and the first redraw of each wave 4 V form that `compose.redrawn(slide, wide=True)` yields over those pages
(ranges table, peer columns, peer strip, premia columns, cards, columns, bridge, bridge beside). The content is split
by position: indices 0 and 1 of every 3 form the **extraction deck** (31 pages); index 2 forms the **held-out
deck** (15 pages); `summary` is in both. A page that does not render under a profile is dropped for that profile
and logged.

**Exercised fields (the denominator).** A leaf of a profile (list items are leaves: `rules.0.y`,
`families.1.0`, `table.header_rule.1`) counts only if it is exercised: perturbing it alone (`perturb` in
`scripts/wave5_ac.py`) changes the rendered extraction deck's package (all parts but docProps) or stops it from
rendering. A field the content never exercises cannot be recovered from that content by any method; idle fields are
listed, not scored. The ablation was run before this protocol was written (it involves no extraction).

**Verdicts (`judge` in `scripts/wave5_ac.py`, committed with this protocol).**
- colours: exact hex match = exact; RGB distance (`cdist`) ≤ 0.02 = tolerance;
- booleans, enums, strings, integer counts and lists compared whole: exact only;
- type sizes (em of page height): the same half point as rendered = exact; within 0.5 pt = tolerance;
- line weights (pt): within 0.1 pt;
- ratios (row_pitch, bar_height, justify, air, max_stretch, max_width, width_scale): within 5%;
- every other number is a page fraction: within 0.002 (about 1.4 px at 720 px high);
- a null in the source matches an absent field, except where the renderer reads null as "no rule"
  (`table.header_rule`, `row_rule`, `last_rule`, `highlight_rule`, `key_fill`): there it must be present and null;
- a field the extractor does not write is "absent" (a failure).

**Primary measure.** Recovery = share of (profile, exercised field) cells that are exact or within tolerance,
pooled over the 9 development profiles. **Target: ≥ 0.90** after the extension. The current extractor (as merged
from swarm A) is measured first as the baseline.

**Confirmatory measure (guards against fitting the extractor to 9 profiles).** After the extension is frozen
(commit recorded in the results), `heldout_profiles` (seed 20261223) draws 3 random profiles: a bundled profile's
structure with every value redrawn (positions ±0.01, sizes and ratios ±15%, random colours, booleans flipped with
p 0.3, Z fields sampled). Same decks, ablation and verdicts. **Target: ≥ 0.90** pooled over the 3. The extractor
is not changed after this run; a miss is reported as a miss.

**Integrity rule.** The extractor may not read shape names (`cNvPr/@name`), custom document properties, or anything
else only our renderer writes. It may use OOXML semantics: placeholder types, geometry, run, paragraph, line and
table-cell properties, the theme, and the text itself. A test asserts that renaming every shape leaves the recovered
profile unchanged.

**Secondary (report only).** End to end: the held-out deck re-rendered with `renderable(recovered, base="neutral")`
against the source profile: the share of held-out pages whose slide XML is identical, and contact sheets
(source | recovered) that I look at.

**Unrecoverable fields** are listed with the reason (a field may be exercised yet leave no unambiguous trace, for
instance a cap that the content never reaches).

## Part 2: external native decks (descriptive, no target)

Up to 10 real advisory, banking, consulting or public-sector decks published as native .pptx, found with Firecrawl
(unsuffixed tools only) and web search. Before any download the licence or terms are read and recorded with the URL;
only decks whose terms allow download and analysis are fetched. Files go to
`<workspace>/firm-memory-native-decks/<deck>/`, are parsed with `zipfile` and
ElementTree only, and nothing in them is executed. For each deck: `extract_pptx`, the share of profile fields
recovered (non-default), and one new page rendered in the recovered style under the fictional "Kestrel Lane
Advisory" (no real logo or name), compared by eye with a page of the source deck on: title position, size, colour
and weight; palette; font; header and footer rules; notes; table style. Each is marked same / close / different
in a table; this is my look, not the owner's.
