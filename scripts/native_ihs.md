# A concentration question that three rings leave open

Open-reference study using [J.P. Morgan, Project Mango, 16 February 2026](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3.htm), image 3, printed page 2. The generator saw the full 12-page packet, filing image, local proxy search and reviewed customer question. The proxy search supplied no extra figure. The exhibit has separate revenue shares by geography and customer. The exact joint share remains unknown from these marginals. Multiplying them would assume independence.

The two diagrams construct the minimum and maximum possible intersection at displayed precision. Hold the Nigeria allocation fixed and move the customer allocation. All cells remain nonnegative and both sets of totals reconcile. We checked all 10,201 pairs of whole percentage inputs by enumerating feasible allocations. These endpoints are illustrative bounds. They depend on a shared revenue denominator and ignore rounding and other operational constraints. The shareholder distribution totals 99% as printed. It remains a separate measure.

The source contains three doughnuts. The alternatives preserve all 18 displayed shares, the deal interpretation, reference period, Latin America qualification, 13 mark placements and the separate ownership denominator. They move concentration detail to a ranked ledger and highlight the derived overlap. The first pass omitted the transaction implication and did not make rounding clear enough. The revision restored both, removed connector shadows and used sentence case in the headline. We checked each logo at 1440-pixel slide width. The 9mobile lettering needed a separate label. The IFC expansion is very small, with its initials still readable.

The Georgia/teal and Rubik/indigo with ochre alternatives share geometry and content. LibreOffice PDF font inspection confirmed Rubik Regular and Bold for the second. The visuals are editable shapes with alternative text on marks. Shape widths and annotations are static. No bank preference has been established.

Use the same local public packet and reviewed crop mapping with python-pptx. To rebuild from a fresh local study directory, prepare marks.json from the visually reviewed page regions according to docs/reference-book.md. Keep all files under the ignored public research tree.

```sh
d=corpus/research/studio/ihs
b=corpus/edgar/0001104659-26-063825/tm2611054d2_ex99-c3
python scripts/reference_book.py "$b/exhibit.htm" 3 > "$d/packet.json"
python scripts/reference_marks.py "$d/packet.json" "$b" "$d/marks.json" "$d/logos"
python scripts/native_ihs.py
soffice --headless --convert-to pdf --outdir "$d" "$d/IHS.pptx" "$d/IHS-Alt.pptx"
```

## Annotated board option

The initial range could read as an exposure estimate. The third version uses the Rubik treatment and labels the 21% and 59% endpoints as bounds from the displayed shares. The exhibit omits the actual overlap. Both bars now name their scenarios, and the main panel identifies MTN’s separate 26% ownership stake. The second render narrowed the disclosure claim to this exhibit and clarified whose revenue the chart measures. A 1440-pixel review against page 2 checked the 18 shares, the 3% callout, the source and the transaction interpretation. This is an open-reference design judgment.

Run these commands with the same prepared inputs to leave both earlier variants untouched.

```sh
d=corpus/research/studio/ihs
python scripts/native_ihs.py --final
soffice --headless --convert-to pdf --outdir "$d" "$d/IHS-Final.pptx"
```
