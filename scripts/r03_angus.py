"""Apply evidence-backed editorial revisions to the public CIBC pair, preserving R03 inputs."""
import json
import os
import subprocess
from zipfile import ZipFile

from pptx import Presentation

from scripts.reference_book import prepare, pdf_text
from scripts.synergy import BOOK, OUT, px

DEST = OUT.parent/'r03/revised'


def revise(source, name, changes):
    base=OUT/(source+'.pptx')
    dest=DEST/(name+'.pptx')
    deck=Presentation(base)
    shapes=deck.slides[0].shapes
    for prefix,lines in changes.items():
        obj,=[o for o in shapes if o.has_text_frame and o.text.startswith(prefix)]
        if prefix=='Source':
            obj.top=px(913 if name=='Contribution' else 882)
            obj.height=px(59 if name=='Contribution' else 84)
        for p,content in zip(obj.text_frame.paragraphs,lines,strict=True):
            run,=p.runs
            run.text=content
            if prefix=='Source':
                p.font.size=px(14)
    deck.save(dest)
    with ZipFile(base) as a,ZipFile(dest) as b:
        for part in a.namelist():
            if part.startswith(('ppt/embeddings/', 'ppt/charts/','ppt/notesSlides/')):
                assert a.read(part)==b.read(part)
    return dest


def build():
    packet=json.loads((OUT/'packet.json').read_text())
    if prepare(BOOK/'exhibit.htm',[48])!=packet:
        raise ValueError('Recheck original CIBC book')
    assert 'November 8, 2026 Project Angus' in packet['pages'][0]['text']
    assert 'Grizzly reserve adjusted to include Connacher' in packet['pages'][46]['text']
    assert 'Consolidated tax pools plus full run-rate synergies' in packet['pages'][47]['text']
    DEST.mkdir(exist_ok=True,parents=True)
    a=revise('Second','Contribution',{'Source':[
        'Source: Company disclosure. CIBC, Project Angus, November 8, 2026, p. 46. Firm Memory reconstruction.',
        '¹ Grizzly reserves include Connacher. Assumes YE2025 reserve report mechanically rolled forward to YE2026.   ² Assumes Evaluation Price Deck.',
        '³ Debt adjustment uses a blended multiple. The 1% label sits left of its segment. Both production totals exceed displayed sums by 1 Mboe/d.']})
    b=revise('Study','Synergies',{
        'If taxable income':[
            'If taxable income covers the $2.1 B closing non-capital loss balance (~$2.0 B from Grizzly), the present value of tax savings is',
            '~$443 MM (~$416 MM from Grizzly), discounted one year at 9.00%. This page does not reconcile that figure to the $92 MM tax synergy.'],
        'Full annual':[
            'Consolidated tax pools plus $75 MM of annual',
            'run-rate savings comprising $15 MM each in opex',
            'and capex, $5 MM in G&A and $40 MM in financing.'],
        'Source':[
            'Source: Company disclosure. CIBC, Project Angus, November 8, 2026, p. 47. Firm Memory reconstruction. Effective January 1, 2027.',
            '¹ Assumes YE2025 reserve reports for Hangingstone, Great Divide and Stallion mechanically rolled forward to YE2026.',
            'The $1 MM shortfall in the tax subtotal reverses in the next step ($395 MM vs. $394 MM shown). Chart baseline is $13,900 MM.']})
    subprocess.run(['soffice',f'-env:UserInstallation=file:///tmp/angus-review-{os.getpid()}','--headless',
                    '--convert-to','pdf','--outdir',DEST,a,b],check=True)
    for file,key in [(a,'Grizzly reserves include Connacher'),(b,'Consolidated tax pools plus $75 MM')]:
        text,=pdf_text(file.with_suffix('.pdf'))
        assert key in text and 'mechanically rolled forward to YE2026' in text


if __name__=='__main__':
    build()
