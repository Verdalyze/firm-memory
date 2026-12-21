"""Print the reviewed analytical comparisons with unmodified, linked public exhibits."""
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from scripts.visual_atlas import index
from scripts.atlas_cases import comparisons


def render(root):
    fonts=Path('/System/Library/Fonts/Supplemental')
    title,body='Times-Roman','Helvetica'
    if (fonts/'Georgia.ttf').exists() and (fonts/'Arial.ttf').exists():
        title,body='Georgia','Arial'
        for font in (title,body):
            pdfmetrics.registerFont(TTFont(font,fonts/(font+'.ttf')))
    rows=index(root)
    cases=comparisons(rows)
    if not cases:
        raise ValueError('No reviewed source pairs found')
    out=root/'research'/'atlas'/'What changed.pdf'
    out.parent.mkdir(parents=True,exist_ok=True)
    c=Canvas(str(out),pagesize=(1440,824))
    c.setTitle('What changed?')
    c.setAuthor('Verdalyze')
    for i,case in enumerate(cases,1):
        pair=[rows[case[side]] for side in ('left','right')]
        company=pair[0]['company']
        if company.isupper():
            company=company.title()
        c.bookmarkPage(str(i))
        c.addOutlineEntry(company+'  /  '+case['question'],str(i))
        c.setFillColor(HexColor('#122f3e'))
        c.setFont(title,33)
        c.drawString(42,763,case['question'])
        if pdfmetrics.stringWidth(case['question'],title,33)>1356:
            raise ValueError(case['question'])
        c.setFont(body,19)
        lines=simpleSplit(case['answer'],body,19,1340)
        if len(lines)>3:
            raise ValueError(case['answer'])
        for j,line in enumerate(lines):
            c.drawString(43,720-26*j,line)
        for x,row in zip((42,734),pair):
            image=ImageReader(row['image'])
            w,h=image.getSize()
            height=664*h/w
            if height>520:
                raise ValueError(row['image'])
            bottom=372-height/2
            c.drawImage(row['image'],x,bottom,664,height)
            c.setStrokeColor(HexColor('#b3c1c3'))
            c.setLineWidth(.55)
            c.rect(x,bottom,664,height)
            url=row['url']
            if not url.startswith('https://www.sec.gov/Archives/'):
                raise ValueError('Expected a public SEC exhibit')
            c.linkURL(url,(x,bottom-28,x+664,bottom+height),relative=0)
            c.setFillColor(HexColor('#345962'))
            c.setFont(body,13)
            c.drawString(x,bottom-20,'SEC exhibit   '+url.split('/')[-1]+'     /     Image '+str(row['page']))
        c.setStrokeColor(HexColor('#829b9d'))
        c.line(42,64,1398,64)
        c.setFont(body,15)
        c.drawString(42,35,company)
        c.drawRightString(1398,35,f'{i}   /   {len(cases)}')
        c.showPage()
    c.save()
    print(out,len(cases))


if __name__=='__main__':
    render(Path('corpus'))
