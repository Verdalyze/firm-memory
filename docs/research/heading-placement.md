# Can the exhibit start before the heading?

Exploratory, 23 December 2026. The native renderer currently clamps the start of a measured frame to the bottom of the global header. This prevents a full-height chart beside a heading even if the measured rectangles do not overlap. The [source census](heading-census.md) found a whole book using that arrangement. None of the four primary books supported moving analytical titles to the foot of the page.

## Placement trial

Reuse the three [mapped column studies](column-link.md), including their simplifications and local original books. Open reference, one author, existing data and native shapes. Main check is whether an arrangement exports with all intended visible words. Competing explanation for any apparent benefit is that changing available width or repeating fewer keys changes plot size and type. Only the top and bottom pair directly exchange equal bands. Left and inset also change geometry. Local removes the title. Shared and rail are subsequent exploratory revisions.

Run from the repository root with the existing one-slide inputs. Use the default style for PJT, `--style citi` for Citi and `--style jp-morgan` for IHS. For example:

```
PYTHONPATH=src .venv/bin/python scripts/heading_trial.py corpus/research/column-link/pjt.json corpus/research/heading-trial
```

Use a fresh output directory per rerun. Export PPTX files with LibreOffice headless. The local check in `corpus/research/heading-trial/result.py` compares PyMuPDF word multisets to the top control by case and shape, subtracting only omitted titles or redundant legend copies. Each cell counts successful exports out of two shapes, 16:9 and 4:3.

| Arrangement | PJT | Citi | IHS |
|---|---:|---:|---:|
| Top | 2 | 2 | 2 |
| Bottom | 2 | 2 | 2 |
| Centered left, 25.5% of body width | 2 | 2 | 1 |
| Beside first row, full-width second row | 2 | 2 | 1 |
| Local panel titles only | 2 | 2 | 2 |
| High left with shared key | 2 | 0 | 1 |
| High left, key and notes, 21% width | 2 | 0 | 1 |

All 34 exports matched the expected word counts. Four Citi attempts had no meaningful shared key because each panel had one distinct series. One also failed the narrower title fit before the key check. The other four failures were IHS 4:3 panel fits. The fixed-width canvas sets type partly from height, so a taller page can still fail horizontally. Reading order, correct associations, overlap and preference cannot be inferred from token counts. We inspected selected widescreen renders and did not conduct a human preference test.

## What changed after inspection

- PJT image 12. A centered title alone wastes the side column. The source uses it for comparison context, legend and notes. Consolidating the two keys and relocating notes removes repetition and gives the chart its full height. The reconstruction still lacks the original subtitle, logo and comparison marks.
- Citi image 18. The long title takes five lines at left. The inset also shifts company positions across the two years. Removing the title loses the mid-cap food universe. Keep the common heading above both panels here.
- IHS image 4. Losing the title leaves the company name in the source note. The centered rail squeezes a four-chart comparison. In the widescreen PDF the smallest nonblank span starting right of x=260 pt and above y=400 pt fell from 7 to 6.5 pt. The narrower shared rail restored 7 pt in that window, but failed at 4:3. Multiple changes prevent attributing the recovery to width alone.

Keep production unchanged. Test a local title by checking what scope a reader can recover when the page is detached. For geometry, compare a header rectangle to each content rectangle and protect shared axes across rows. Retain the early, full-width heading as a fallback. Do not sample heading positions randomly.

## Method source

Searched 23 December 2026 for “visualization title placement text chart layout eye tracking integrated annotations study chart readers title position”. Selected the empirical [Striking a Balance](https://vis.csail.mit.edu/pubs/vis-text-balance/) for its distinction between chart titles and nearby explanatory text. Its univariate line-chart tasks do not establish a preferred M&A page layout. Excluded generic slide advice. The placement variants above are local hypotheses.
