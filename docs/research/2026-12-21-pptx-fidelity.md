# Native PowerPoint title replacement study

## Protocol frozen before measurement

Use tests/test_render_pptx.py's synthetic Soho House example. Cross its two layouts with two aspect ratios (16:9 and 4:3), three nondefault palettes and three headline lengths (short, medium and >100 characters). These 36 title edits repeat two underlying layouts. They do not estimate generalization across firms.

Compare a targeted OOXML replacement, a default reconstruction, a reconstruction supplied the correct palette, and a width guard that selects targeted replacement when the title fits and palette-aware reconstruction otherwise. Keep the body data fixed. Expect targeted replacement to preserve the original best on short edits but clip long edits. Prefer complete edits to higher pixel agreement.

Render through LibreOffice. Record PDF title words fully present within page bounds before the subtitle, changed RGB pixels below 20% page height vs the source, and exact preservation of every uncompressed package part after reversing the targeted edit. Treat reconstruction with known palette as an optimistic control, never a ground truth design. Report by length. No private decks or provider calls.

## Exploratory follow-up

After seeing the upward displacement of the long edits, try one compact paraphrase on the same twelve cases retaining the offer, comparable high and DCF midpoint. Check its top coordinate against the source within 1 pt and require zero changed pixels below the header. This is copy editing and needs approval whenever the exact text is binding.

## Results

All tested titles were complete within page bounds above the subtitle. The clipping prediction failed. Direct replacement wrapped upwards in the bottom-anchored text box. Measuring only pixel changes outside the title would miss a 24 pt loss of top margin on all 12 long cases.

| Method | Mean body pixels changed, short or medium (24) | Mean body pixels changed, long (12) | Long title top shift | Reversible edits out of 36 |
|---|---:|---:|---:|---:|
| Direct replacement | 0% | 0% | −24.01 pt | 36 |
| Default reconstruction | 3.39% | 11.15% | −0.03 pt | 0 |
| Known palette reconstruction | 0% | 10.16% | −0.03 pt | 24 |
| Width guard | 0% | 10.16% | −0.03 pt | 24 |

The width guard selects a measured candidate per slide. It has no independent renders. Reversibility checks each selected slide XML after replacing the single edited text run with its original content, plus every shared package part and the list of entries. Other slides are checked in their own rows. Pixel comparisons use exact RGB differences at 72 dpi over the lower 80% of each page. Top shift is an exploratory diagnostic from PDF word boxes.

The exploratory wording “The $9 offer tops the $7.23 comps high but trails the $9.47 DCF midpoint” kept all three figures and both comparisons. Direct replacement achieved zero body differences and zero top shift on 12/12. This is one manually written paraphrase repeated across layouts. The tables fixture lacks the DCF detail on that page, so the compact title needs the companion valuation page as evidence.

Prefer a native edit with a width check and a rendered top-margin check. When space runs out, test a shorter, evidence-preserving headline if wording is flexible. Otherwise flag the conflict or use a compatible two-line template. Changing the title height and regenerating the body affects the whole page. These trials cover single-run edits in a known synthetic renderer, one font and LibreOffice 26.8.1.1. They cannot establish Microsoft PowerPoint fidelity, general template extraction, body correctness or visual preference.

## Reproduction

Run from the repository root using Python with NumPy, Pillow and pypdfium2, plus pdftotext and soffice on PATH. Choose fresh output names. Results are local to the ignored corpus folder. The original outputs use run1 and run2.

```sh
export PYTHONPATH=src
study=scripts/research_pptx_fidelity.py
python "$study" base generate
python "$study" compact compact-generate
for folder in base compact; do
  (cd "corpus/research/pptx-fidelity/$folder" && soffice "-env:UserInstallation=file://$PWD/profile" --headless --convert-to pdf --outdir . *.pptx)
done
python "$study" base measure
python "$study" compact compact-measure
python "$study" base compare compact
```

Each run writes results.csv. The comparison writes comparison.png under the first run.
