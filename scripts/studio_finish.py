"""Targeted type corrections and opt-in replacement of manually verified public marks."""
from io import BytesIO
import json
from pathlib import Path
import os
import subprocess
from zipfile import ZipFile

from PIL import Image
from pptx import Presentation
from pptx.util import Pt
from pptx.oxml.ns import qn

from scripts.studio_depth_review import STUDIO,TRIALS,CASES

HD=STUDIO/'hd'
OUT=STUDIO/'finish'


def assets():
    approved={}
    for key in ['peers','ihs','personalis']:
        path=HD/(key+'.json')
        if not path.exists():
            continue
        for name,entry in json.loads(path.read_text()).items():
            target=(HD/entry['file']).resolve(strict=True)
            if not target.is_relative_to(HD.resolve()) or target.suffix.lower()!='.png':
                raise ValueError('Expected a reviewed PNG')
            approved[name]=target
    return approved


def replace(slide,obj,file,*,historical=False):
    data=file.read_bytes()
    with Image.open(BytesIO(data)) as im:
        w,h=im.size
        if im.format!='PNG' or w*h>16_000_000:
            raise ValueError('Recheck mark format and dimensions')
    if not historical and w<1.2*obj.image.size[0]:
        return False
    cx,cy=obj.left+obj.width/2,obj.top+obj.height/2
    scale=min(obj.width/w,obj.height/h)
    if obj.name in ['TPG','Corpay']:
        scale=min(Pt(77)/w,Pt(25)/h)
    obj.left,obj.top=int(cx-w*scale/2),int(cy-h*scale/2)
    obj.width,obj.height=int(w*scale),int(h*scale)
    _,rid=slide.part.get_or_add_image_part(BytesIO(data))
    obj._element.xpath('.//a:blip')[0].set(qn('r:embed'),rid)
    return True


def build():
    OUT.mkdir(exist_ok=True)
    marks=assets()
    files=[]
    used=[]
    for pos,(idx,src,_) in enumerate(TRIALS,1):
        company=CASES[idx][0]
        source=STUDIO/(src+'.pptx')
        deck=Presentation(source)
        slide=deck.slides[0]
        changed=0
        for obj in slide.shapes:
            if obj.shape_type==13 and obj.name in marks:
                if replace(slide,obj,marks[obj.name]):
                    used.append([company,obj.name])
            if not obj.has_text_frame or not obj.text:
                continue
            p=obj.text_frame.paragraphs[0]
            if pos==1 and obj.text.startswith('IHS customer'):
                p.font.bold=False
            if pos==1 and obj.text in ('62%','59%','26%') and p.font.size.pt>25:
                p.font.size=Pt(25.5)
                p.font.bold=False
                changed+=1
            if pos==3 and ('59% of target' in obj.text or obj.text=='$3.5 gap'):
                p.font.bold=False
                p.font.size=Pt(14)
                changed+=1
            if pos==3 and obj.text=='2026 new business revenue':
                p.font.bold=False
        if changed!={1:3,3:2}.get(pos,0):
            raise ValueError(f'Review edits on {company}: {changed}')
        target=OUT/(company+'.pptx')
        deck.save(target)
        files.append(target)
        with ZipFile(target) as z,ZipFile(source) as original:
            for path in original.namelist():
                if path.startswith('ppt/embeddings/'):
                    assert z.read(path)==original.read(path)
    print('Marks',used)
    (OUT/'replacements.json').write_text(json.dumps(used,indent=2))
    subprocess.run(['soffice','-env:UserInstallation=file:///tmp/fm-marks-'+str(os.getpid()),
                    '--headless','--convert-to','pdf','--outdir',OUT,*files],check=True)


if __name__=='__main__':
    build()
