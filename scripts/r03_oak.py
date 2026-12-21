"""Post-review Oak variant. Keep the reviewed slide and packet unchanged."""
import json
import os
import subprocess

from pptx import Presentation

from scripts.alternatives import BOOK, OUT, STUDIO, px, rgb, INK
from scripts.reference_book import prepare, pdf_text


def build():
    packet=json.loads((OUT/'packet.json').read_text())
    current=prepare(BOOK/'exhibit.htm',[2])
    for row in packet['pages']:
        row.pop('prior_reading')
    packet['pages'][1].pop('reviewed')
    if current!=packet or 'Summary of Ithaca Proposal' not in packet['pages'][2]['text'] or '$ 2.54 $ 6.05' not in packet['pages'][2]['text']:
        raise ValueError('Recheck proposal attribution before editing')
    deck=Presentation(OUT/'Study.pptx')
    slide=deck.slides[0]

    def revise(prefix,value,size,bold=False):
        obj,=[s for s in slide.shapes if s.has_text_frame and s.text.startswith(prefix)]
        obj.text_frame.text=value
        for p in obj.text_frame.paragraphs:
            p.font.name='Arial'
            p.font.size=px(size)
            p.font.bold=bold
            p.font.color.rgb=rgb(INK)

    revise('Four of seven','Four bidders advanced to Round 2',17,True)
    revise('Diligence expanded','Round 2 diligence',17,True)
    revise('Two parties','Two bidders made final offers',17,True)
    revise('Participants attended','Bidders attended about 20 or more\nmanagement and diligence sessions.\nTheir 700+ additional questions covered\nperformance, outlook, subscriber and\nuser trends, marketing, go-to-market\nstrategy, legal, regulatory and tax issues.',17.5)
    revise('Management Meetings','Initial Management\nMeetings and\nDiligence Sessions',15,True)
    revise('Share of original','Share of all 40 original contacts¹',16,True)
    revise('4 of 7','Round 2 admission rate among initial bidders   4 of 7 (57%)',16)
    revise('2 of 4','Final bid rate among Round 2 participants   2 of 4 (50%)',16)
    revise('1. Counts','1. Each bar uses 40 original contacts. Funnel widths show stage order. The source redacts other bidder names.',15)
    revise('2. Ithaca','2. Oak Special Committee Materials, p. 3, confirms Ithaca’s $6.05 offer, $0.90 above the other bid on p. 2. Firm Memory reconstruction.',15)
    dest=STUDIO/'r03/revised'
    dest.mkdir(parents=True,exist_ok=True)
    deck.save(dest/'Oak.pptx')
    subprocess.run(['soffice',f'-env:UserInstallation=file:///tmp/fm-oak-review-{os.getpid()}','--headless','--convert-to','pdf','--outdir',dest,dest/'Oak.pptx'],check=True)
    text,=pdf_text(dest/'Oak.pdf')
    for term in ('p. 3','Initial Management','go-to-market','57%','50%','$6.05','$0.90','103%','138%'):
        if term not in text:
            raise ValueError(term)


if __name__=='__main__':
    build()
