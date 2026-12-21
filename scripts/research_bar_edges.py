"""Exploratory horizontal range recovery with paired top and bottom edges."""
import numpy as np
from PIL import Image
from research_bars import OUT, spans, json, report


def rectangles(pixels,strict=False):
    h,w,_=pixels.shape
    # Look for horizontal transitions that bound uniform, non-paper rectangles.
    change=np.max(abs(pixels[2:]-pixels[:-2]),axis=2)
    colored=pixels[2:].mean(axis=2)<243
    edge=(change>=12)&colored
    rects=[]
    for i,row in enumerate(edge):
        if i<86 or i>613:
            continue
        for l,r in spans(row):
            if r-l<13 or r-l>500 or l<125 or r>w-30:
                continue
            patch=pixels[i+3:min(i+130,h),l+2:r-2]
            center=np.median(patch[1],axis=0)
            if center.mean()>242: continue
            inside=(np.max(abs(patch-center),axis=2)<14).mean(axis=1)
            ends=np.flatnonzero(inside<.54)
            if not len(ends) or ends[0]<4: continue
            b=i+3+int(ends[0])
            if (change[b-2:b+1,l:r].max(axis=0)>10).mean()<.6:continue
            if any(abs(i-t)<3 and abs(l-x)<4 for t,d,x,y in rects):continue
            if strict:
                # Require vertical boundaries too. Reject partial rectangles cut from a larger fill.
                if b-i<9 or l<160:continue
                vertical=pixels[i+3:b-1]
                if any((np.max(abs(vertical[:,col]-center),axis=1)>17).mean()<.65 for col in [l-3,r+2]):continue
            rects.append(tuple(map(int,(i,b,l,r))))
    return rects


def cluster(rects):
    groups=[]
    for t,b,l,r in rects:
        candidates=[]
        for y,z,x,u in rects:
            if abs((b-t)-(z-y))>max(4,(b-t)*.33): continue
            if abs((l+r)-(x+u))>400:continue
            if abs(t-y)<5 and abs(l-x)>4:continue
            candidates.append((y,z,x,u))
        group=[]
        for item in sorted(candidates,key=lambda a:a[2]-a[3]):
            if all(abs(item[0]-g[0])>4 for g in group):group.append(item)
        xs=[(i[2],i[3]) for i in group]
        variable=sum(not any(abs(l-x)<4 and abs(r-u)<4 for x,u in xs[:j]) for j,(l,r) in enumerate(xs))
        score=variable+.1*len(group)-.002*abs(l+r-960)
        groups.append((score,group))
    return sorted(max(groups,default=(0,[]))[1])


def main():
    labels=json.loads((OUT/'labels.json').read_text())
    results={}
    for path in labels:
        with Image.open(path) as im:
            im.draft('RGB',(960,720))
            pix=np.asarray(im.convert('RGB').resize((960,720)),dtype='int16')
        rects=rectangles(pix)
        results[path]=[rects,cluster(rects),cluster(rectangles(pix,True))]
    (OUT/'edges.json').write_text(json.dumps(results))
    report(results,labels)


if __name__=='__main__':
    main()
