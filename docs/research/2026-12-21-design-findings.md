# Reproducing an existing valuation design

## What to look at

Open the local file `corpus/research/rebuild/Valuation-Design-Study.html`. It contains four exhibits across Morgan Stanley and Centerview. Switch among the filing, the first GPT draft, a hand-mapped version and a reconstruction fitted to measured geometry. Drag the comparison control to inspect placement. Each reconstruction can be saved as editable HTML. The comparison uses screenshots of the rendered outputs. Text, tables and range bars are HTML in the underlying examples.

The [four examples](2026-12-21-rebuild.md) show what explicit reference access buys. They used manual region selection and case-specific code. Their similarity is evidence of feasibility on two books. It does not establish a general automatic copying capability.

## Findings that change design decisions

1. **Start with the source page or native template when available.** [Native edits](2026-12-21-body.md) preserved the original layout in 15 of 24 tested substitutions. Shrinking text locally rescued another six. Three required review. All four browser slots accepted 43 of 44 names at their original size.
2. **Verify the rendered fonts.** [The width study](2026-12-21-width.md) found six silent substitutions. With the requested faces verified, font-specific widths plus 3% headroom produced zero false fits in 792 conditions, with 27 unnecessary rejections. [Title fitting](2026-12-21-type.md) improved matching on the 34 of 65 titles with adequate OCR coverage.
3. **Use repeated examples to locate stable elements.** Across [1,774 pages](2026-12-21-master.md), five-page agreement out of six located footer ink with .924 precision and .334 recall. Combining actual images left ghosted text. Recreate the verified elements separately.
4. **Check the layout before reusing another page.** The [410-page review](2026-12-21-structure.md) found no reliable gain from combining text metadata and appearance. Even the best available choice in the same bank and type could match the layout class only 76.4% of the time on an equal-issuer basis.
5. **Replot from source figures.** On two types of chart the fitted axis improved visual agreement. [Broader detection](2026-12-21-bars.md) got only 24 of 59 eligible counts exactly right. Require a source-backed row list and compare each endpoint with the chart scale.
6. **Check local regions separately.** [Synthetic visual faults](2026-12-21-perception.md) disappeared in whole-page averages. The strongest 16-pixel tile detected 238 of 270 attempts on held-out pages with zero flags in 90 JPEG controls. Use it only for areas expected to stay fixed.

## What the financial review caught

The [source study](2026-12-21-sources.md) recovered both Soho House price bases and ten annual cash-flow projections for Select Medical. The advantage over unrelated filings did not clearly repeat on the other set. The original transactions draft listed 16 deals but omitted two implied ranges. The reconstructed page shows both. The new comparables exhibit explains why changing the forecast at the same multiple moves value twice as much as changing the multiple across the selected budget range. On Mister Car Wash the reported low differs by five cents from a calculation using displayed inputs. Keep both with a reconciliation note.

## Limits

The benchmark groups overlap. Avoid adding counts across studies. The native studies use synthetic or reconstructed templates and LibreOffice. The interactive demonstrations use Chrome. Microsoft PowerPoint behavior, human preference and end-to-end performance on unfamiliar layouts need independent testing. The H25 ChatGPT route comparison remains separate and incomplete. No production defaults were changed.

The design work used locally installed open-source tools and source code, including Tesseract, Pillow, Poppler, LibreOffice, Playwright, pixelmatch and PptxGenJS. Network timeouts prevented a broader live repository review.
