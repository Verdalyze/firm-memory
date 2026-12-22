# When did the investor day typography change?

Exploratory follow-up to the [issuer exhibit survey](modern-ir.md), 22 December 2026. The observed Brookfield Infrastructure investor day redesign falls between September 2024 and September 2025. Its new heading system was still in use in September 2026. Worley shows a different pattern. Two heading sizes coexist across both years, with a shift in frequency.

## Brookfield Infrastructure

[The issuer archive](https://bip.brookfield.com/news-events/investor-presentations) dates all three events. Each original is 960 × 540 points. Counts below refer to an interior page containing a qualifying upper-page text run, with the rule given below.

| Original PDF and comparable FFO discussion | Most frequent upper-page treatment | Title origin on inspected page |
|---|---|---|
| [Sep 2024, p. 5](https://bip.brookfield.com/sites/brookfield-bip-v2/files/Brookfield-BIP-IR-V2/news-events/presentation/bip-investor-day-vfinal.pdf#page=5) | Open Sans Semibold 24, 49/66 | x93 y55, #0F3556, beside an 80 pt light numeral |
| [Sep 2025, p. 9](https://bip.brookfield.com/sites/bip-brookfield-ir/files/Brookfield-BIP-IR-V2/2025/Q2/2025-bip-investor-day-sept-24-consolidated.pdf#page=9) | SeasonMix Regular 32, 46/64 | x45 y39, #002440, second line y73 |
| [Sep 2026, p. 8](https://bip.brookfield.com/sites/brookfield-bip-v2/files/Brookfield-BIP-IR-V2/2026/Q2/bip-investor-day-2026-presentation.pdf#page=8) | SeasonMix Regular 32, 39/52 | x97 y39, #002440, second line y73, beside a small boxed numeral |

The three discussions use different evidence forms, respectively paired bars, a table and three metrics. A stronger within-template match is the full-cycle strategy page in [2025, p. 5](https://bip.brookfield.com/sites/bip-brookfield-ir/files/Brookfield-BIP-IR-V2/2025/Q2/2025-bip-investor-day-sept-24-consolidated.pdf#page=5) and [2026, p. 4](https://bip.brookfield.com/sites/brookfield-bip-v2/files/Brookfield-BIP-IR-V2/2026/Q2/bip-investor-day-2026-presentation.pdf#page=4). Both start the same 32 pt regular heading at x45 y39. Three outlined columns keep the same handshake, recycling and bank icons. The 2026 page moves the bank first, drops the numbered boxes and lowers the exhibit to accommodate a second title line. A fixed mapping between column number and meaning would scramble the argument.

The repeated heading and icon treatment supports retrieving both years together. Do not transfer a 2024 title size just because the issuer matches. This bracket concerns the sampled investor day series. It does not establish a firm-wide brand launch date.

## Worley

The [May 2025 investor day, p. 38](https://www.worley.com/-/media/files/worley/investors/results-and-presentations/2025/wor-investor-day-presentation-fy25.pdf#page=38) places a 32 pt dark Verdana Bold heading at x52 y37 over a light background. An arrow connects two lists of digital priorities and outcomes. The [May 2026 digital capability page, p. 43](https://www.worley.com/-/media/files/worley/investors/results-and-presentations/2026/wor-investor-day-presentation-fy26.pdf#page=43) places a 28 pt teal and white Verdana Bold heading at x70 y44 on a dark field, then uses a lifecycle strip above three outcomes. The short red rule persists. Both dates are on the covers.

| Upper-page treatment | May 2025 | May 2026 |
|---|---:|---:|
| Verdana Bold 28 | 20/55 | 35/62 |
| Verdana Bold 32 | 23/55 | 14/62 |

These are overlapping page counts. A higher share of dark process diagrams or other changes in subject mix could shift the total. There is no clean first appearance of a new type family or size here. Keep both options available and check the relevant page role.

## Replay and limits

Searched the Brookfield issuer domain for BIP investor day 2024 and 2025 and the Worley domain for investor day 2025, with PDF filters. Retained adjacent annual events matching the two 2026 books. A 2021 Marvell deck was too distant for this comparison. SHA-256 prefixes in time order are a8d9c74d39be5f9b, 3e4e913572f6acfe, b896ef1bef3f5778 for Brookfield and f382a79a45d51f18, 7e6ec4032bcd928d for Worley.

Render selected pages and cross-check embedded face names as in the [issuer survey](modern-ir.md). For counts, run Poppler `pdftohtml -zoom 1 -xml -hidden book.pdf all.xml` and use the following screen. Exclude first and final pages. Include section pages in the denominator. Count a treatment at most once per page. This screen can miss split headings or include unrelated text, especially in hidden layers. The visual checks above cover the selected examples only.

```python
from collections import Counter
from xml.etree import ElementTree as ET

doc = ET.parse("all.xml")
fonts = {s.get("id"): s for s in doc.iter("fontspec")}
pages = doc.findall("page")[1:-1]
counts = Counter()
for page in pages:
    seen = set()
    for t in page.findall("text"):
        if int(t.get("top")) >= 100 or sum(c.isalpha() for c in "".join(t.itertext())) < 6:
            continue
        face = fonts[t.get("font")]
        size = int(face.get("size"))
        if size >= 20:
            seen.add((face.get("family").split("+")[-1], size, t.find("b") is not None))
    counts.update(seen)
print(len(pages), counts.most_common())
```
