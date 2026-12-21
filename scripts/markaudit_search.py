"""Local-only search for two historical horizontal wordmarks in related public books."""
from hashlib import sha256
import json
import re

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from scripts.markaudit import OUT, REVERT, ROOT, feature, samples

EDGAR = ROOT/'corpus/edgar'


def starts(im):
    # Both historical symbols have a continuous saturated blue top edge.
    r,g,b = np.asarray(im).transpose(2,0,1)
    mask = (r < 100) & (b > 122) & (g < 190) & (b > g.astype(int)+25)
    y,x = np.nonzero(np.diff(mask,axis=1,prepend=False,append=False))
    seen = set()
    for row, left, right in zip(y[::2],x[::2],x[1::2]):
        w = right-left
        if w<13 or w>im.width/4 or (row//6,left//6,w//4) in seen:
            continue
        seen.add((row//6,left//6,w//4))
        yield int(left),int(row),int(w)


def search():
    models={n:feature(old, True, 1) for _,_,n,old,_ in samples() if n in REVERT}
    filings={p.parent.parent for p in EDGAR.glob('*/*/exhibit.htm')
             if re.search(rb'\b(abbott|caris)\b',p.read_bytes(),re.I)}
    results={n:[] for n in models}
    pages=sorted(path for filing in filings for path in filing.glob('*/*.jpg'))
    print(len(filings),len(pages))
    for path in pages:
        with Image.open(path) as src:
            im=src.convert('RGB')
        for x,y,w in starts(im):
            for n,q in models.items():
                aspect=3.65 if n.startswith('Caris') else 4.05
                box=(x-2,y-2,x+round(w*aspect),y+w+2)
                if box[0]<0 or box[1]<0 or box[2]>im.width or box[3]>im.height:
                    continue
                score=float(feature(im.crop(box),True,1)@q)
                results[n].append((score,str(path.relative_to(EDGAR)),box))
    return results


def reviewed():
    # Manually inspected the complete marks, including the registration symbol.
    selected={
        'Caris Life Sciences': ('d81410dex99c4','g81410exc4p12g1.jpg',(124,397,223,428)),
        'Abbott': ('d81410dex99c5','g81410exc5p41g1.jpg',(114,450,214,474)),
    }
    result={}
    for name,(book,page,box) in selected.items():
        path=EDGAR/'0001193125-26-377066'/book/page
        file=name.split()[0]+'.png'
        with Image.open(path) as im:
            im.crop(box).save(OUT/file)
        result[name]=dict(file=file,source=str(path.relative_to(EDGAR)),box=box,
            url=f'https://www.sec.gov/Archives/edgar/data/1527753/000119312526377066/{book}.htm',
            sha256=sha256(path.read_bytes()).hexdigest(),rights='Local research only. Reuse rights unverified.')
    (OUT/'historical.json').write_text(json.dumps(result,indent=2))


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    reviewed()
    sheet=Image.new('RGB',(980,930),'white')
    pen=ImageDraw.Draw(sheet)
    ranked={}
    for i,(n,rows) in enumerate(search().items()):
        ranked[n]=[]
        x=20+480*i
        pen.text((x,12),n,fill='black',font_size=18)
        seen=set()
        for score,path,box in sorted(rows,reverse=True):
            if path in seen:
                continue
            seen.add(path)
            y=50+86*len(ranked[n])
            with Image.open(EDGAR/path) as im:
                crop=im.crop(box)
            sheet.paste(ImageOps.contain(crop,(215,70)),(x,y))
            info=f'{score:.3f}    {crop.width} x {crop.height} px\n{path.split("/")[-1]}'
            pen.text((x+225,y+10),info,fill='black',font_size=13)
            ranked[n].append((score,path,box))
            if len(ranked[n])==10:
                break
    sheet.save(OUT/'Candidates.png')
    (OUT/'candidates.json').write_text(json.dumps(ranked,indent=2))
