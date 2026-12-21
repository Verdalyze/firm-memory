# Reading relative effort separately from closure

Open-reference study using [Surgery Partners, Centerview, Project Titan, October 18, 2026](https://www.sec.gov/Archives/edgar/data/1638833/000110465926134396/tm2630555d2_ex16-cxiii.htm), image 4, printed page 3. The generator saw the complete five-page packet and original image. The later preliminary proxy identified the issuer. It supplied no additional diligence observations. Party identifiers follow column order. The three withheld identities and one legal detail remain redacted.

The adviser shows half, three-quarter and fully shaded symbols under effort intensity. The key describes only the relative ordering of those three observed marks. No threshold, formula or calibrated percentage is given. We retained all four symbol positions and moved them above the call counts so they can be compared with question closure. The separate bars encode closed divided by submitted. Pending counts are derived. The two highest marks accompany 140 and five outstanding questions respectively. The critical-question percentage applies to a subset and has no reported denominator.

We checked every call total and rounded closure rate against the original. The first column contains six completed discussion topics but reports four completed calls. Neither value was changed. The audit note remains attached to the second party's billing topic. The first rendering crowded a morning time and its topic, and the last item nearly touched the management row. We widened the time column, tightened the topic spacing, removed accidental shadows and rerendered. The final PDF was visually reviewed and all four closure ratios and material qualifiers were extracted for comparison. Symbols, bars and labels are independent PowerPoint shapes. They require fresh review after edits.

```sh
d=corpus/research/studio/effort
b=corpus/edgar/0001104659-26-134396/tm2630555d2_ex16-cxiii
mkdir -p "$d"
python scripts/reference_book.py "$b/exhibit.htm" 4 > "$d/packet.json"
python scripts/effort_study.py
soffice --headless --convert-to pdf --outdir "$d" "$d/Titan.pptx"
```
