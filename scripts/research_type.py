"""Local recognition and leave-words-out font comparison on archived slide titles."""
import json
import re
import subprocess
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from statistics import median,mean

import numpy as np
from PIL import Image,ImageDraw,ImageFont

OUT=Path('corpus/research/type')
BENCH=Path('corpus/bench')
FONTS=[name+w for name in ['Arial','Arial Narrow','Verdana','Times New Roman','Georgia','Trebuchet MS'] for w in (' Bold','')]


def normalize(s):
    return re.sub('[^a-z0-9]','',s.lower())


def read(tid):
    info=json.loads((BENCH/'tasks'/(tid+'.json')).read_text())
    path=Path('corpus')/info['slide']
    title=json.loads(path.with_suffix('.json').read_text())['title']
    image=Image.open(path).convert('L')
    image=image.crop((0,0,image.width,int(.30*image.height)))
    scale=2 if image.width<1400 else 1
    image=image.resize((image.width*scale,image.height*scale))
    cache=OUT/(tid+'.tsv')
    if not cache.exists():
        buf=BytesIO()
        image.save(buf,'PNG')
        result=subprocess.run(['tesseract','stdin','stdout','--psm','11','tsv'],input=buf.getvalue(),capture_output=True,check=True,timeout=60)
        cache.write_bytes(result.stdout)
    words=Counter(normalize(w) for w in title.split())
    lines=defaultdict(list)
    for line in cache.read_text().splitlines()[1:]:
        parts=line.split('\t')
        if len(parts)!=12 or parts[0]!='5' or float(parts[10])<65:
            continue
        x,y,w,h=map(int,parts[6:10])
        word=parts[-1]
        if len(normalize(word))>=2 and normalize(word) in words and h>=10:
            lines[tuple(parts[1:5])].append((word,(x,y,x+w,y+h)))
    best=max(lines.values(),key=lambda r:len(r),default=[])
    if len(best)<4 or len(best)<.5*len(words):
        return None
    return image,best,info['accession']


@lru_cache(None)
def font(name):
    return ImageFont.truetype('/System/Library/Fonts/Supplemental/'+name+'.ttf',64)


@lru_cache(4000)
def render(word,name):
    face=font(name)
    x,y,r,b=face.getbbox(word)
    im=Image.new('L',(r-x,b-y))
    ImageDraw.Draw(im).text((-x,-y),word,fill=255,font=face)
    im=im.crop(im.getbbox())
    return im.width/im.height,im


def features(im):
    return np.asarray(im.resize((96,32),Image.Resampling.LANCZOS),float)/255


def mask(im,box):
    x,y,r,b=box
    a=np.array(im.crop(box),float)
    bg=np.median(np.asarray(im.crop((x,y-4,r,y))))
    v=abs(a-bg)
    return Image.fromarray(np.uint8(np.minimum(255,v*255/max(1,np.percentile(v,98)))))


def trim(image):
    a=np.array(image)
    valid=a>100
    # Ignore thin horizontal dividers caught in a title box.
    valid[valid.mean(axis=1)>.90]=False
    box=Image.fromarray(valid).getbbox()
    return image.crop(box) if box else image


def fit(row,clean=False):
    im,words,deal=row
    errors=[]
    for word,box in words:
        actual=mask(im,box)
        if clean:
            actual=trim(actual)
        target=features(actual)
        arr=[]
        for name in FONTS:
            ratio,img=render(word,name)
            arr.append([np.mean(abs(features(img)-target)),abs(np.log(ratio*actual.height/actual.width))])
        errors.append(arr)
    data=np.array(errors)
    train=data[::2].mean(axis=0)
    test=data[1::2].mean(axis=0)
    choices=[0,int(train[:,1].argmin()),int((train[:,0]+.2*train[:,1]).argmin())]
    return dict(deal=deal,words=words,faces=[FONTS[i] for i in choices],errors=[float(test[i,0]) for i in choices],aspect=[float(test[i,1]) for i in choices])


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    for name,clean in [('a',False),('r',False),('a',True),('r',True)]:
        ids=(BENCH/f'set-{name}.txt').read_text().splitlines()
        with ThreadPoolExecutor(3) as pool:
            rows={t:fit(row,clean) for t,row in zip(ids,pool.map(read,ids)) if row}
        if clean:
            name+='-trim'
        (OUT/f'{name}.json').write_text(json.dumps(rows,indent=2))
        print(name,len(rows),Counter(r['faces'][-1] for r in rows.values()))
        for k in ['errors','aspect']:
            print(k,[round(median(col),4) for col in zip(*(r[k] for r in rows.values()))])
        changes=defaultdict(list)
        for r in rows.values():
            changes[r['deal']].append(r['errors'][-1]-r['errors'][0])
        print(len(changes),sum(mean(x)<0 for x in changes.values()),mean(map(mean,changes.values())))


if __name__=='__main__':
    main()
