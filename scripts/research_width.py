"""Test preflight text width models on native Office text with local fonts."""
import html
import os
import json
import subprocess
from research_fonts import export
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from PIL import ImageFont
from firm_memory import render_pptx as r

OUT=Path('corpus/research/width')
if os.environ.get('WIDTH_TEST_FONTS'):
    OUT=OUT/'fontconfig'
FACES=['Arial','Verdana','Times New Roman']
NAMES=sorted({html.unescape(json.loads(line)['company']) for line in Path('corpus/edgar/manifest.jsonl').read_text().splitlines()})
SAMPLES=[(font,bold,name) for font in FACES for bold in [False,True] for name in NAMES]


def add_text(slide, sample):
    for i,(face,bold,name) in enumerate(sample):
        with patch.dict(r.THEME,font=face):
            r.text(slide,'test',40*r.PT,(20+20*i)*r.PT,800*r.PT,18*r.PT,[name],9,bold=bold)


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    blocks=[SAMPLES[i:i+24] for i in range(0,len(SAMPLES),24)]
    pptx=OUT/'measure.pptx'
    slides=[dict(layout='tables',sample=block) for block in blocks]
    with patch.object(r,'_header',return_value=0),patch.object(r,'_notes',return_value=0),patch.object(r,'_footer'),patch.object(r,'_tables',lambda s,sl,*a:add_text(s,sl['sample'])):
        r.render(dict(spec=1,slides=slides),pptx)
    faces = ['ArialMT','Arial-BoldMT','Verdana','Verdana-Bold','TimesNewRomanPSMT','TimesNewRomanPS-BoldMT']
    export(r._soffice(),pptx,faces if os.environ.get('WIDTH_TEST_FONTS') else ())
    tree=ET.fromstring(subprocess.check_output(['pdftotext','-bbox',str(pptx.with_suffix('.pdf')),'-']))
    measured=[]
    for page,block in zip(tree.findall('.//{*}page'),blocks,strict=True):
        for i,(face,bold,name) in enumerate(block):
            words=[w for w in page.findall('{*}word') if abs(float(w.get('yMin'))-(20+20*i))<9]
            assert ''.join(w.text for w in words)==''.join(name.split()),(name,words)
            actual=max(float(w.get('xMax')) for w in words)-40
            font=ImageFont.truetype('/System/Library/Fonts/Supplemental/'+face+(' Bold' if bold else '')+'.ttf',90)
            width=font.getlength(name)/10
            measured.append(dict(face=face,bold=bold,name=name,actual=actual,chars=len(name)*9/2.3,
                                 repo=r.text_w(name,9,bold)/r.PT,advance=width,safe=width*1.03))
    (OUT/'measure.json').write_text(json.dumps(measured,indent=2))
    for font in [None,*FACES]:
        tests=[(v,w) for v in measured if not font or v['face']==font for w in [80,120,160]]
        print(font,len(tests),sum(v['actual']>w for v,w in tests))
        for key in ['chars','repo','advance','safe']:
            print(key,sum(v[key]<=w<v['actual'] for v,w in tests),sum(v['actual']<=w<v[key] for v,w in tests))


if __name__=='__main__':
    main()
