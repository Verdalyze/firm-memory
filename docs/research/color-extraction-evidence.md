# Recovering the fill behind a grid label

Exploratory literature note, 22 December 2026. The [Moelis comparison](color-roles.md) shows why a page-wide palette can omit a pale strip. A second failure is assigning a nearby panel title's color to a correctly detected label.

## Methods worth testing

- [Poco, Mayhua and Heer, IEEE TVCG 2018](https://idl.uw.edu/papers/extracting-color-mappings) start with a supplied chart legend location and recover mappings using color analysis and OCR. Score recovery with verified locations separately from the full detection pipeline. Their scientific chart legends encode data. Their evaluation cannot establish automatic localization of bank table headings.
- [InfoColorizer, IEEE TVCG](https://ieeexplore.ieee.org/abstract/document/9444798) models spatial relationships between elements. The [authors’ manuscript, appendix A.2](https://arxiv.org/pdf/2102.02041#page=15) removes foreground elements before growing contiguous regions in Lab using a CIEDE2000 threshold of 4. The authors already need a background estimate for that removal. The threshold concerns infographic segmentation and needs separate validation for JPEG table crops.

## Proposed check

Keep the seven viewed pages for development. For each label compare the whole-crop RGB mode against samples immediately outside the text on both ends of its reading axis, excluding rules. Test region growth from those samples separately. Retain white and near-neutral candidates. Flag disagreement for review. A white background alone cannot establish an explicit white fill.

Repeat with OCR boxes, shifted boxes and compressed copies. Include adjacent darker titles, vertical labels and genuine navy. Independently annotate clean interior patches. Report median CIEDE2000 error per deal alongside missing labels, rejected samples and wrong-role matches. Keep all copies of a deal together. No preference prediction follows from a lower color error.

## Search scope

Web queries on 22 December 2026 included “infographics color extraction text background color bounding box visualization recolor histogram academic paper infographic Colorization InfoColorizer”, “table image reconstruction cell background color histogram image to Excel background color paper raster style recognition” and “InfoColorizer doi IEEE Pubmed”. Selected primary methods with explicit spatial color handling. Excluded palette galleries and text-only table recovery. Neither paper directly validates this procedure for DCF tables.

## First OCR check

Local exploratory replay on seven Wave Q DCFs, using each spec's first horizontal variable label. Tesseract sparse text (PSM 11, TSV) on the native JPEG and a 3,000-pixel-wide grayscale copy. Match exact consecutive words ignoring case on one line. Sample the original RGB mode one word height beyond each end. See ignored corpus/research/b2-review/colour/locate.py. A path read error produced empty resized TSVs initially. Rerunning through stdin corrected the input.

Native / resized candidate counts were Moelis 3/1, Morgan Stanley 2/1, Goldman Sachs 0/0, Centerview 1/3, Citi 1/2, J.P. Morgan 0/5 and Evercore 0/0. Moelis returned E2E6F2 on both sides for all three native labels. Morgan Stanley returned white on the title and C4EDFF / C6ECFF on the actual axis. Resizing retained only the title. Repetition and side agreement cannot validate a role. Retain review and test a neighboring numeric row as a locator. The Goldman navy control remains undetected.

A second reviewer caught a manual J.P. Morgan box between labels. Rechecking the first TVGR at thumbnail coordinates (155,244,229,249) preserves the white observation. Evercore gray continues across the surrounding panel. Label background does not establish a separately drawn strip.
