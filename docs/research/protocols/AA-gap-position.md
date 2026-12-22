# AA: does the position of an empty band matter more than its height? Plus convention checks (wave 5 AA)

Registered 22 December 2026 on branch `wave5-aa`, before the thresholds below were fitted, before any held-out real
page was measured with the new features, before the new rule was run on the sweep, and before any convention check
was run on any page. Driver: `scripts/wave5_aa.py`. Outputs:
`<workspace>/firm-memory-wave5-aa/`. No model calls. Board-3 answers and its key
are not opened.

## What was looked at before registering (stated so the reader can discount it)

Exploration, step 1 of the brief, on: the calibration half of wave 4 Y's real pages (589 pages, 14 filings), Y's 12
admitted pages, wave 4 S's clean and seeded pages, and wave 3 K's 187 strict-valid picks. Pixel features only.
Findings that shaped the rule:
- On real calibration pages, almost every tall "mid-page" band (ink-free rows with something below them) sits above
  plain note or source text that `measure_page` did not recognise as notes. Read as a page, it is space after the last
  exhibit. A band with an exhibit below it is rare on real pages.
- Every one of Y's 9 bad admits has a band of 0.20 to 0.25 of the content height with an exhibit (ruled table or
  chart) below it. So do the 3 seeded band pages.
- 2 of Y's 3 fine admits also have one (GS6: projections table above sensitivity grids; SOHO1.4: precedents table
  above a summary row of tables). A position rule cannot tell those apart; it will flag them.

So the positives (Y's admits, S's seeds) are in-sample for the feature design. Only the held-out real pages (test 1)
are an out-of-sample test.

## Feature definitions (frozen)

**Pixel (real pages and our PNGs).** Content area as wave 4 Y (`measure_layout`: content top to notes top, a wide
low rule, or 0.93). A band is a maximal run of ink-free rows (ink between 1.5% and 98.5% of the width) taller than
0.10 of the content height. Position: *tail* if it reaches the content bottom; *lead* if it starts at the content
top; otherwise *mid*. A mid band is re-labelled *tail* unless an exhibit is below it: exhibit below means
`below_ink` (share of content rows below the band that have ink) >= 0.09 AND (`below_rule`, the widest single inked
row below, >= 0.40 of the width OR `below_tall`, the tallest run of inked rows below, >= 0.05 of the page height).
Notes and source lines are plain, short text; tables draw rules and fills, charts draw bars.

**Shape (our renders, for compose).** `compose.rule_values` occupancy grid (48 x 32 over the content box, whose bottom
is the lower of the last block and 2% above the notes). Each maximal run of empty rows taller than 0.10 is a band; it
is *tail* if it reaches the last grid row, *lead* if it starts at row 0, else *mid* (a body block is below it by
construction).

## The rule (G: gap position)

Fires if any **mid** band > `max_mid` OR any **tail** band > `max_tail`. Lead bands do not exist in shape space (the
grid starts at the first block) and are ignored in pixel space. It replaces STRICT's position-blind `max_band` 0.15;
every other STRICT rule is unchanged.

Fitting, on the pixel features of the calibration half only:
- `max_mid` = the smallest multiple of 0.01, at least 0.10, at which the mid part fires on <= 2.5% of calibration pages;
- `max_tail` = the smallest multiple of 0.01, at least 0.15, at which the tail part fires on <= 2.5% of them.
- Shape thresholds = pixel thresholds - 0.03 (wave 4 Y measured pixel bands 0.03 to 0.05 above shape bands on the
  same clean renders), floored at 0.10.

## Tests (all three must hold for "supported")

1. **False rejects, held out.** Pixel G fires on <= 5% of the 257 held-out real pages (12 filings; Y's split by filing).
   Reported with the per-filing spread.
2. **Y's bad admits.** Shape G (on Y's admitted `.pptx`) fires on >= 8 of the 9 pages Y's eye check called not fine.
   The brief's bar is ">= 10 of 12 bad admits"; Y called 9 of its 12 bad, so the bar is scaled to the same share
   (10/12 = 0.83; 8/9 = 0.89). Also reported: pixel G on the same pages, and how many of Y's 3 fine pages it flags.
3. **Seeded band pages.** Shape G fires on all 3 of wave 4 S's band pages (B4-band-mild, B2-band-strong,
   B7-band-strong). Reported, not required: the 2 sparse pages, and the 8 clean bases (expected: none fires).

If supported, compose gets the calibration `"gap"` (STRICT with `max_band` replaced by `max_mid` and `max_tail`). If
not, the calibration is still added, opt-in, labelled not supported. STRICT is unchanged either way.

## Sweep (re-run of wave 3 K's 478 frames)

Every candidate (Y's driver, today's renderer) measured with the band positions. Reported under STRICT and under
`gap`: frames with >= 1 / >= 2 valid, zero-valid frames, valid candidates, gained and lost frames. Eye check: 12
newly admitted (best `gap` pick of a frame zero-valid under STRICT) and up to 12 newly rejected (a STRICT pick now
blocked by G), seed 20261227, contact sheets in the output folder. Each called fine / not fine by the agent, with the
reason, before any total is computed.

## Convention checks (advisory, opt-in; from spec or slide XML)

Each check returns a list of findings; a page "fires" if the list is not empty.

- **C1 number formats** (table panels of the spec, or table cells of the slide XML). Numeric cells = cells with a
  digit, not the first column. Sub-checks, per table:
  - `neg`: both bracket negatives `(12)` and leading-minus negatives `-12`;
  - `sep`: numbers of 1,000 or more both with and without a thousands separator (4-digit integers 1900 to 2100 are
    years and ignored);
  - `dec`: percentage cells with different numbers of decimals, or multiple (`x`) cells with different numbers of
    decimals;
  - `dollar`: both `$(` and `($`, or both `$ 1` and `$1`;
  - `pct`: both `5%` and `5 %`; `mult`: both `5x` and `5 x`.
- **C2 source and units** (spec). `source`: the slide has numbers in a table or labelled panel and neither a
  `source` field nor a footnote starting "Source". `units`: a numeric table panel and no units statement anywhere on
  the slide (subtitle, panel title, panel units, first column header, footnotes) matching
  `\$|€|£|US\$|in (millions|thousands|billions)|\bmm\b|\bbn\b|%|\(x\)|per share`.
- **C3 off-palette colour** (slide XML vs the style). Palette = the renderer's THEME colours, every 6-hex colour in
  the style profile, and neutrals (channel spread <= 12). A colour (`srgbClr`) further than 6 on any channel from every
  palette colour fires.
- **C4 number-column alignment** (slide XML tables; spec `align` where given). Below the header row(s), numeric cells
  of one column must share one alignment, and it must be right (`r`). Spec variant (real pages): a column whose
  numeric cells are declared anything but right.

Positives: wave 4 S's seeded pages (formats, source, colour, align; mild and strong). Every check is also run on all
28 S pages to show cross-firing. False alarms: real = wave 4 Q's 20 transcribed specs (C1, C2, C4 spec variant; C3 has
no real analogue in a spec and is reported on clean renders only); clean = wave 3 K's 187 strict-valid picks
(spec + `.pptx`) and S's 8 clean bases.

Decision per check, stated now: **recommended on** if it catches both seeds of its defect (mild and strong), fires on
<= 2 of the 20 real specs, and on <= 5% of clean renders. Otherwise kept as advisory with its rates reported.
Transcription noise in Q's specs (inconsistent spacing typed by the transcriber) counts against the check; it is
reported, not excused.
