# Protocol AF: native .pptx extraction, second confirmatory test (wave 5 AF)

Registered 23 December 2026 on branch `wave5-af`, before the profiles of this test were generated. Results are
appended to `docs/research/2026-12-23-wave5-af-native2.md` only. Rules below are not edited once data exists.
No model calls.

## Why a second test

Wave 5 AC (`docs/research/protocols/AC-native.md`) froze `style_extract.extract_pptx` and drew 3 random profiles
after the freeze. Recovery was 0.864 against a target of 0.90, with five named overfits. AF fixed them and read
master and layout furniture. Those 3 profiles were looked at while fixing, so they are spent: they are not used
here as a test (they appear in the write-up only as development data).

## Frozen extractor

`src/firm_memory/style_extract.py` at commit **80d7412911afe6715a6a479d5570958ec052d7ae** (`80d7412`). The
extractor is not changed between this registration and the run. A miss is reported as a miss.

## Profiles (confirmatory set, 5)

`scripts/wave5_ac.py heldout_profiles` with **seed 20261224** and **n = 5**, written to
`<workspace>/firm-memory-wave5-af/heldout-profiles/random-{1..5}.json` by
`scripts/wave5_af.py genheld`. It is the same generator AC used (a bundled profile's structure with every value
redrawn: positions ±0.01, sizes and ratios ±15%, random colours, booleans flipped with p 0.3, Z fields sampled).
AC used seed 20261223; a different seed gives different profiles. As a check, no generated profile may equal one
of AC's three (compared without `slug`); if one did, it would be reported and dropped.

## Decks, exercised fields, verdicts

Unchanged from AC and run by the same code (`scripts/wave5_af.py held`, which calls `scripts/wave5_ac.py`):
- the same 45 content pages and the same split into an extraction deck and a held-out deck;
- decks rendered with the current renderer. It now includes AF's fix for chart panels in the stacked fallback, so
  a page AC dropped for `KeyError: 'rows'` may now render. Pages that do not fit are dropped and logged, as in AC;
- exercised fields by single-leaf ablation (`ablate`);
- verdicts by `judge` (colours exact or within 0.02 RGB distance; type sizes to the half point or within 0.5 pt;
  line weights within 0.1 pt; ratios within 5%; page fractions within 0.002; absent fields fail).

## Measures and targets

- **Primary:** recovery = share of (profile, exercised field) cells that are exact or within tolerance, pooled over
  the 5 profiles. **Target ≥ 0.90.**
- **Per profile:** every one of the 5 profiles **≥ 0.85**.
- The test passes only if both hold.
- **Secondary (report only):** misses by field; the end-to-end share of held-out pages whose re-rendered slide XML is
  identical (`e2e`); the same measure on AC's 9 development profiles and AC's 3 spent profiles (not confirmatory).

## Part 2: external native decks (descriptive, no target)

The 7 decks in `<workspace>/firm-memory-native-decks/` (zipfile and
ElementTree only; never opened in an application; never committed; the Microsoft deck stays local). For each:
`extract_pptx`, geometry sketches of three slides (now with master and layout furniture, pictures as grey boxes and
the slide background), the deck's thumbnail, and one new page in the recovered style for the fictional
"Kestrel Lane Advisory" (`scripts/wave5_af.py native`). I look at the images and rate each deck **close / fair /
poor** on the same aspects as AC (title position, size, colour and weight; palette; font; header and footer rules;
notes; table style; logo and furniture), with one line of reasons. This is my look, not the owner's. The role
rules were tuned while looking at these same 7 decks, so this part is in-sample and says nothing about other decks.
