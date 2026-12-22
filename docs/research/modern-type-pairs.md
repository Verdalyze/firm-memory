# What changed in Deutsche Bank’s fixed income decks?

Exploratory measurement, 22 December 2026. The [quarterly results archive](https://investor-relations.db.com/reports-and-events/quarterly-results/) supplies five consecutive third-quarter fixed income calls. I searched for Deutsche Bank fixed income presentations on its own investor relations domain, then used the latest quarter with a complete five-year run. Excluded analyst calls and transcripts. Ratings and liquidity appeared throughout. Page numbers count the PDF cover. Dates come from covers.

| Call and PDF | Ratings / liquidity | Page pt | Title pt / height | Left offset, ratings | Body mode, ratings / liquidity | Note pt |
|---|---|---|---|---|---|---|
| [28 Oct 2022](https://investor-relations.db.com/files/documents/quarterly-results/2022/Q3_2022_Fixed_Income_Call.pdf) | 18 / 9 | 780 × 540 | 24 / 4.44% | 5.00% | 12 / 12 | 8 |
| [27 Oct 2023](https://investor-relations.db.com/files/documents/quarterly-results/2023/Deutsche-Bank-Q3-2023-Fixed-Income-Call.pdf) | 16 / 7 | 720 × 405 | 24 / 5.93% | 5.14% | 9 / 8 | 6 |
| [24 Oct 2024](https://investor-relations.db.com/files/documents/quarterly-results/2024/Q3-2024-Fixed-Income-Call-presentation.pdf) | 19 / 15 | 960 × 540 | 22 / 4.07% | 3.75% | 12 / 11 | 8 |
| [30 Oct 2025](https://investor-relations.db.com/files/documents/quarterly-results/2025/Q3-2025-Fixed-Income-Call.pdf) | 19 / 9 | 960 × 540 | 22 / 4.07% | 3.75% | 12 / 11 | 8 |
| [29 Oct 2026](https://investor-relations.db.com/files/documents/quarterly-results/2026/Q3-2026-Fixed-Income-Call.pdf) | 18 / 13 | 960 × 540 | 22 / 4.07% | 3.65% | 11 / 11 | 8 |

In 2022 and 2023 the titles use DeutscheBankDisplay Regular. The next three calls use DeutscheBank Bold. Ratings body type holds at 2.22% of height for four calls and reaches 2.04% in 2026. A smaller title with more weight can establish hierarchy while keeping body type stable. Note size stays at about 1.48% of height, though a pointer to the notes appendix replaces longer on-page notes.

I inspected the two endpoint page pairs visually. The 2022 ratings grid colors each cell. In 2026, navy section labels and rules divide bank and product ratings, with fine lines on white separating instruments. The 2022 liquidity page puts commentary beside two stacked charts. The 2026 page aligns three narrow trend strips above two bar series and a central donut. A useful test for a financing exhibit would keep units and qualification anchors fixed and vary the section rules and alignment of the comparison. Preserve material explanations when changing the chart arrangement. These examples describe one issuer, with changes in content and page shape. They do not establish banker preference.

## Replay

Save each linked file as YEAR.pdf. Run pdffonts to check embedded font names and the following with Poppler 26.11.0 and Python. Size is the rounded PDF font size. Title is the largest span starting in the top 13%. Left offset divides the span's left by page width. The body mode weights size and bold combinations by stripped character count in a fixed vertical band, so includes chart labels. Inspect the final list for the note line, excluding superscript numbers and the firm footer. The endpoint visual checks used pdftoppm at 650 px wide.

```python
import collections, subprocess, xml.etree.ElementTree as ET
for y, pages in enumerate([(18,9),(16,7),(19,15),(19,9),(18,13)],2022):
 for p in pages:
  xml=subprocess.check_output(['pdftohtml','-xml','-i','-zoom','1','-f',str(p),'-l',str(p),'-stdout',f'{y}.pdf'])
  page=ET.fromstring(xml).find('page')
  W,H=int(page.get('width')),int(page.get('height'))
  fonts={f.get('id'):f for f in page.findall('fontspec')}
  spans=[(int(n.get('top'))/H, int(fonts[n.get('font')].get('size')), int(n.get('left'))/W,fonts[n.get('font')].get('family').split('+')[-1],n.find('b') is not None, ''.join(n.itertext()).strip()) for n in page.findall('text') if ''.join(n.itertext()).strip()]
  title=max((n for n in spans if n[0]<.13),key=lambda n:n[1])
  body=collections.Counter()
  for t,s,x,f,b,text in spans:
   if .18<=t<.85: body[s,b]+=len(text)
  print(y,p,W,H,title[:5],body.most_common(2),sum(v for (s,b),v in body.items() if b)/body.total(),[(s,t[:10]) for top,s,x,f,b,t in spans if .85<=top<.922 and x<.1][:3])
```

## Pinning down the design change

I checked the intervening calls after measuring the Q3 series. In [Q1 2024, April 26](https://investor-relations.db.com/files/documents/quarterly-results/2024/Deutsche-Bank-Q1-2024-Fixed-Income-Call.pdf), pages 16 and 8 still use DeutscheBankDisplay Regular 24/405. [Q2 2024, July 25](https://investor-relations.db.com/files/documents/quarterly-results/2024/Q2-2024-Fixed-Income-Call.pdf), pages 16 and 8, changes to DeutscheBankText Regular 20/405 or 4.94%. This was the last regular heading in these calls. The [October 24 Q3 deck](https://investor-relations.db.com/files/documents/quarterly-results/2024/Q3-2024-Fixed-Income-Call-presentation.pdf), pages 19 and 15, is the first observed use of the 22/540 bold treatment in that sequence. To replay, substitute the respective PDFs as 2024.pdf in turn and change the 2024 page pair to (16,8) for Q1 and Q2. A calendar-year filter alone mixes three title treatments here.
