# Q-teardown: reconstruction teardown of real bank pages (wave 4 Q)

Registered 23 December 2026 on branch `wave4-q`, before any page was transcribed, rendered or measured.
Driver: `scripts/wave4_q_teardown.py`. Outputs: `<workspace>/firm-memory-wave4-q/`.

## Question

When the content is the real page's own content, how does our render still differ from the real page, and which
differences cost the most? Content is held fixed by transcription, so every residual is the renderer's, the
profile's or the spec vocabulary's.

## Pages (fixed now; 20 pages, 8 banks, 5 page types)

| key | bank | type | page (under `corpus/edgar/`) | profile |
|---|---|---|---|---|
| GS-FF | Goldman Sachs | football field | 0001104659-26-043531 … cxiiiimg005 | bundled `goldman-sachs` |
| GS-DCF | Goldman Sachs | DCF | … cxiiiimg006 | bundled |
| GS-PREC | Goldman Sachs | precedents | … cxiiiimg008 | bundled |
| MS-FF | Morgan Stanley | football field | 0001140361-25-035726 … ciislide9 | bundled `morgan-stanley` |
| MS-DCF | Morgan Stanley | DCF | … ciislide21 | bundled |
| MS-PREC | Morgan Stanley | precedents + premiums | … ciislide19 | bundled |
| CITI-FF | Citi | football field | 0001193125-26-362085 … p11g1 | bundled `citi` |
| CITI-DCF | Citi | DCF | … p14g1 | bundled |
| CITI-PREM | Citi | premiums | … p20g1 | bundled |
| JPM-FF | J.P. Morgan | football field | 0001104659-26-063825 … c3img005 | bundled `jp-morgan` |
| JPM-COMPS | J.P. Morgan | comps | … c3img006 | bundled |
| JPM-DCF | J.P. Morgan | DCF | … c3img007 | bundled |
| CV-COMPS | Centerview | comps | 0001193125-26-142359 … g00g08 | auto |
| CV-DCF | Centerview | DCF | … g00g09 | auto |
| CV-PREC | Centerview | precedents | 0001193125-26-377066 … exc6p27g1 | auto |
| EV-PREM | Evercore | premiums | 0001140361-25-040576 … exc8img06 | auto |
| EV-DCF | Evercore | DCF | … exc4img34 | auto |
| KR-COMPS | Kroll | comps | 0001213900-25-102147 … ex99c1_020 | auto |
| MO-PREM | Moelis | premiums | 0001140361-26-045394 … exc7img35 | auto |
| MO-DCF | Moelis | DCF | … exc12img07 | auto |

"Bundled" is the hand-measured profile in `src/firm_memory/styles/`, each measured on that same filing. "Auto" is
`style_extract.extract` on up to 5 other pages of the same bank and filing (wave 2 G's `references`, never the
target, never its slide type). A page that cannot be used (unreadable, no reference pages) is reported and not
replaced silently.

**Dev / test split.** Keys sorted, shuffled with `random.Random(20261225)`; the first 12 are dev, the last 8 test.
The taxonomy counts all 20 "before" renders. Fix parameters are chosen looking at dev pages only. The test pages'
"after" renders are produced once, after the fixes are frozen (commit recorded in the write-up).

## Transcription

One `claude-sonnet-5-5` call per page through `llm.ask` with the Read tool on the page image, asking for a slide
spec v2 that copies the page: same panels, same side-by-side arrangement, every label and number as printed, the
bank's name replaced by Kestrel Lane Advisory. The reply also lists what the spec could not express (`omitted`)
and how many table row labels wrap on the real page (`wrapped_labels`). One repair call only for schema errors
(not for "does not fit": content is never cut to fit). Hard cap 40 calls.

Verification: every number in the spec is looked up in the page's stored text (`<page>.json`); numbers not found
are listed and checked by eye against the page image. A wrong number is corrected by hand and counted.

## Renders

- **Before:** `render_pptx.render(spec, style=profile)` at the real page's pixel size, the transcribed arrangement,
  no option switched on. If it raises, the page is counted as defect `no-render`, and the body type is scaled down
  in steps of 10% (to 50%) until it draws; the scale is recorded and that render is measured.
- **After:** the same spec with every fix of this wave switched on.

## Structured diff (each render against its own real page, both at 1600 px wide)

A residual is a **defect** when it crosses the threshold below. Thresholds are fixed now.

| id | measure | defect when |
|---|---|---|
| density | dark share (min channel < 128), ours / real | < 0.75 or > 1.33 |
| band-density | dark share in each of 8 horizontal bands of the body (title and footer zones excluded) | 2+ bands where ours < 0.5 × real and real ≥ 0.5% |
| empty-band | tallest empty band between first and last ink (`fidelity.gap`) | ours > real + 0.05 H |
| body-type | body size (`style_extract.measure_page`), ours / real | < 0.85 or > 1.18 |
| title-type | title size, ours / real | < 0.85 or > 1.18 |
| row-pitch | median text-line pitch in the body, fraction of H, ours / real | < 0.80 or > 1.25 |
| lines | text lines in the busiest third (`bands`), ours / real: wrapped labels add lines | > 1.25 (wrap) or < 0.75 (lost rows) |
| columns | half-L1 distance between 32-bin column ink profiles | > 0.20 |
| number-align | share of line ends on the 3 most used right edges, ours − real | < −0.15 |
| rules | horizontal rules (run ≥ 25% W, ≤ 0.6% H thick): count ours − real; median thickness ours / real | \|count diff\| ≥ 4, or thickness ratio < 0.5 or > 2 |
| fill | share of the page under tinted fill (non-white, non-ink) and under solid fill (ink rows thicker than a rule, run ≥ 10% W), ours − real | \|diff\| > 0.04 either |
| vertical | half-L1 distance between 16-bin row ink profiles; share of ink in the lower half, ours − real | profile > 0.25 or \|lower diff\| > 0.15 |
| vocabulary | elements the spec could not express (`omitted`, checked by eye) | any chart, table or panel left out |
| no-render | the before render raised | yes |

Severity of a defect = residual / threshold, capped at 3. **Visual cost of a defect type = pages with the defect ×
mean severity.** A second ranking, by eye from the contact sheets (real | before), is reported beside it; where
they disagree both are shown.

## Pre-registered success metric for the fixes

Fixes target the top residuals by cost. Each is opt-in (a switch or a profile field; the default path and the
golden byte-identical test stay unchanged) and has a test.

1. **Primary:** total defects over the 12 measured types (all but `vocabulary` and `no-render`) on the 8 **test**
   pages, after vs before. Success: a fall of 25% or more, with no test page losing its render. Dev and all-20
   figures are reported beside it and are in-sample.
2. **Per fix:** the residual it targets improves on at least 2/3 of the pages that had the defect, and no other
   defect type gains more than 1 page over the 20.
3. **Layout distance** (`fidelity.layout_distance` to the page's own original): median after < median before, and
   a sign test over pages is reported (wins / losses).
4. **Style %** (`fidelity.py`: `set_distance` to the filing's other real pages, floor and scale from
   `firm-memory-fidelity`, as wave 2 G): reported before and after on the same pages. Prediction: it moves by
   less than 5 points either way, because the style distance leaves out density and body layout. A fall of more
   than 5 points in the median counts against the fixes.
5. **Out of sample:** the surviving wave 2 G and wave 3 L specs (generated content, not transcriptions) are
   re-rendered with the fixes off and on and compared with their real targets on density, empty band and layout
   distance. No model call.

No judge call decides anything here. Eye checks are the agent's, not the owner's, and are reported as such.

## Reporting

Negatives are reported. A fix that fails rule 2 is reported as failed and left switched off. Results are appended
to `docs/research/2026-12-23-wave4-q-teardown.md`; this file is not edited after data exists.
