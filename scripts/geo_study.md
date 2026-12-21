# VICI footprint and contractual gaming rent

Open-reference trial using [Golden Entertainment, Macquarie Capital, October 23, 2025](https://www.sec.gov/Archives/edgar/data/1071255/000119312525310152/d63318dex99c3.htm). The generator had the full 14-page local packet, access to the later proxy and the original image 5, printed page 5. The page covers VICI. We preserved that distinction and the exhibit date.

The original map is one movable raster object. Its state boundaries, fill and labels are fixed. The source lacks pin positions. We preserved the two photo keys, checked each against the bank page and avoided placing properties by guesswork. The 22 pictures can be replaced independently and their captions are editable. They are selected examples, including a multi-location brand. The total property count cannot be inferred from this list.

The additional state count subtracts overlap once. It excludes Alberta. The native stacked chart separates contractual gaming rent from geographic coverage and retains the MGM allocation assumption and rent date. The chart cache and its embedded workbook agree. Label positions are static. The first render lost part of a long name at the left edge. We split long names at city or property boundaries and checked the revised export at presentation and full size. Enlarging the low-resolution filing image softens the state abbreviations and photographs.

Use python-pptx and the local reviewed mapping with the map last. Keep originals, the mapping, crops and output under ignored research directories. Confirm rights before reuse. For a new local research directory, run the following.

```sh
b=corpus/edgar/0001193125-25-310152/d63318dex99c3
d=corpus/research/studio/geo
python scripts/reference_book.py "$b/exhibit.htm" 5 > "$d/packet.json"
python scripts/reference_marks.py "$d/packet.json" "$b" "$d/mapping.json" "$d/images"
python scripts/geo_study.py
python scripts/native_consistency.py "$d/VICI.pptx"
soffice --headless --convert-to pdf --outdir "$d" "$d/VICI.pptx"
```
