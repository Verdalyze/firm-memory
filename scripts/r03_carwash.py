"""Exploratory rendering after verification of the R03 model reviews."""
from hashlib import sha256
import json
import os
import re
import subprocess
from zipfile import ZipFile

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR
from pptx.util import Pt
import pdfplumber

from scripts.operating import folder,out,STUDIO
from scripts.crosscheck import check,revenue

DEST=STUDIO/'r03/revised'


def revise(name,src):
    deck=Presentation(src)
    slide=deck.slides[0]
    for obj in slide.shapes:
        if not obj.has_text_frame:
            continue
        if obj.name=='Source':
            lines=(
                ['Source: Management. Dollars in millions. 2025E reflects preliminary, unaudited flash financials.',
                 '¹ Greenfields enter comparable sales after 12 calendar months open. Acquired sites enter 12 months after acquisition.',
                 'Centerview, Jan. 16, 2026, p. 4. Revenue CAGR is 6.2% as printed and 6.3% using rounded amounts.']
                if name=='History' else
                ['Source: Management’s August 2025 long-range plan. Dollars in millions. CAGRs span 2026E to 2030E.',
                 'Centerview, Jan. 16, 2026. Preliminary 2025 figures appear on p. 4 and the plan on p. 5.',
                 'Rounded components exceed 2028E revenue by $1m and fall $1m short of 2030E EBITDA.'])
            for p,v in zip(obj.text_frame.paragraphs,lines,strict=True):
                p.text=v
                p.font.size=Pt(11)
                p.font.name='Arial'
        if obj.name in ('Small greenfield count','M&A revenue','Site mix','Bridge'):
            for p in obj.text_frame.paragraphs:
                for run in p.runs:
                    run.font.color.rgb=RGBColor.from_string('243548')
        if obj.name=='Row':
            for p in obj.text_frame.paragraphs:
                for run in p.runs:
                    run.font.italic=True
    if name=='Plan':
        # The greenfield segment itself is only 8.6 points high.
        box=slide.shapes.add_textbox(Pt(342),Pt(340),Pt(22),Pt(16))
        frame=box.text_frame
        frame.margin_top=frame.margin_bottom=frame.margin_left=frame.margin_right=0
        p=frame.paragraphs[0]
        p.text='58'
        p.font.name='Arial'
        p.font.size=Pt(12)
        connector=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Pt(358),Pt(348),Pt(371),Pt(348))
        connector.line.color.rgb=RGBColor.from_string('13744A')
        connector.line.width=Pt(.9)
        connector._element.xpath('p:style/a:effectRef')[0].set('idx','0')
    target=DEST/(name+'.pptx')
    deck.save(target)
    with ZipFile(src) as a,ZipFile(target) as b:
        for path in a.namelist():
            if path.endswith('.xlsx'):
                assert a.read(path)==b.read(path)
    return target


def build():
    packet=json.loads((out/'packet.json').read_text())
    assert len(packet['pages'])==18
    assert sha256((folder/'exhibit.htm').read_bytes()).hexdigest()==packet['sha256']
    assert all(sha256((folder/r['image']).read_bytes()).hexdigest()==r['sha256'] for r in packet['pages'])
    assert 'January 16, 2026' in ' '.join(packet['pages'][0]['text'].split())
    DEST.mkdir(exist_ok=True,parents=True)
    files=[revise('History',out/'final/History.pptx'),revise('Plan',STUDIO/'crosscheck/Plan.pptx')]
    subprocess.run(['soffice',f'-env:UserInstallation=file:///tmp/r03car-{os.getpid()}','--headless',
                    '--convert-to','pdf','--outdir',DEST,*files],check=True)
    for ppt in files:
        with pdfplumber.open(ppt.with_suffix('.pdf')) as d:
            page,=d.pages
            assert all(0<=w['x0']<w['x1']<=page.width and 0<=w['top']<w['bottom']<=page.height for w in page.extract_words())
            if ppt.stem=='Plan':
                growth=packet["pages"][16]["text"].split("Growth (%)")[1]
                check(page,[1124,1221,1337,1472,1620],re.findall(r"\d+\.\d%",growth)[:5])
                assert 'p. 4 and the plan on p. 5' in page.extract_text()
            else:
                assert revenue(Presentation(ppt).slides[0])[-1]==1052
                assert 'unaudited flash financials' in page.extract_text()


if __name__=='__main__':
    build()
