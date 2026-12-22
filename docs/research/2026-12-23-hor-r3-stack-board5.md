# HOR-r3 stack-board5: stacking the tell fixes did not clear the bar

Protocol: `docs/research/protocols/HOR-r3-stack-board5.md` (registered before any after page, a7cd8c6; results
appended). Code: bd65d42 (`render_pptx`, `style_extract`, all opt-in). Driver, pages, sheets and numbers outside the
repo in `firm-memory-hor/r3-stack-board5/` (it reads bank pages).

## What was tried

On top of r2-combined (AG best + r1 tells + bank-chart grammar + r2 keys), five opt-in fixes aimed at the tells
still visible on the board-4 pages:
- `labels.echo`: do not print a label the page already prints (a marker label equal to a reference-line label; a
  panel title equal to the slide title; a first header cell equal to its panel title).
- `notes.marker_join`: put a footnote marker that wrapped onto its own header line back on its word.
- `fit.head_target: 2`: spend spare width to bring headers down to 2 lines.
- `notes.single: 0.8` (Morgan Stanley): one note column when it fits.
- `style_extract(body="baseline")`: measure body type to the baseline, so descenders stop inflating the house size
  (EV-PREM 0.0241 → 0.0197 of the page height, MO-DCF 0.0148 → 0.0131).

## Result: not supported

| criterion | bar | result |
|---|---|---|
| pages losing a tell, none added | ≥ 6 of 17 | **4** (MS-FF, CV-PREC, EV-PREM, MO-PREM) |
| new defects on 20 pages | 0 | **2** (MS-DCF one more wrapped cell; CV-COMPS type share 0.81 → 0.77) |
| K, 478 frames | ≤ 214 zero / ≥ 166 ≥2 picks / ≥ 131 choice / 0 lost | 214 / **164** / **130** / 0 lost |
| foreign number tokens | 0 | 0 (19 pages, 589 K pick pages) |
| suite + golden | green | 1363 passed, 8 skipped |

What worked, by eye: the stray VWAP label on MS-FF is gone; CV-PREC loses its echoed panel title and its headers
fall to the bank's 2 lines; EV-PREM's type now matches the bank's; MO-PREM no longer repeats each panel title in
the table's corner cell; MS-DCF's "1H'29⁽⁷⁾" marker sits on its word.

What went wrong:
- **`head_target` trades one page's wins for others' losses.** It fixed CV-PREC's headers but made "Mkt. Cap" wrap
  and shrank the type on CV-COMPS, and made "Net leverage²" wrap on JPM-COMPS. An unregistered ablation without it
  brings both pages back byte-identical to before. The rule "fewer header lines is more bank-like" is wrong for
  CV-COMPS, whose bank page uses 3-line headers.
- **"Panel title equals slide title" is not always a duplicate to drop.** Centerview's precedents page does not
  repeat it; Morgan Stanley's does. The rule needs to know the house, or to look at the real reference pages.
- **`notes.single` never fired.** One note column never fit at ≥ 0.8 of the type on the MS pages; the two-column
  notes tell stays.
- **The baseline re-measure moved KR-COMPS the wrong way** (row pitch 1.53 → 1.43; the table type grows, and the
  KR page's listed tell was type too large).
- MS-DCF's dark label cells grew in type (0.74 → 0.79) and one now wraps.
- K lost 2 frames' ≥ 2 picks and 1 choice of form; no frame lost all its picks.

## Board 5 kit (built, not shown)

`firm-memory-hor/r3-stack-board5/board5/index.html`, key at `firm-memory-human-pairs/board-5-key.json` (mode 600).
Draft protocol: `docs/research/protocols/Board5-human.md`. 19 items: 12 base pages, 4 side-swapped repeats, 3
attention items. Five pairs dropped because the real page's cue (client logos, hand-drawn circles, a reference
banner inside the chart) sits inside the content. Every grey box is now on both sides; marks only one side has are
filled in their ground colour. It shows the registered hor-stack pages, regressions included. With 12 base items the
Wilson interval is about ±25 points, so the board can show a large difference, not a small one.
`manifest.json` lists the 17 hor-stack pages for the bank_made scorer.

## What next

- Keep `labels.echo` (marker labels and header-cell echoes), `notes.marker_join` and the baseline measure for
  EV-PREM; make `head_target` and the slide-title echo house-specific (read the header line count and the panel
  title habit off the house's reference pages) before they go back in a stack.
- The remaining visible tells are mostly not renderer fit: chart form (JPM-FF vertical columns), logos as content,
  boxed summary blocks, banded panel titles. Those are content and house-grammar work.

Not checked: the board has not been shown, so nothing here says whether the owner can tell the pages apart; the
rescue by centring discussed elsewhere was not part of this experiment.
