"""Graphics-only panel proposals. Usage: python3 baseline.py input.jsonl > predictions.jsonl"""
import json
import sys


def area(p):
    return (p[2]-p[0])*(p[3]-p[1])


def union(parts):
    return [op(p[i] for p in parts) for i, op in enumerate((min,min,max,max))]


def overlap(a,b):
    return (max(0,min(a[2],b[2])-max(a[0],b[0])) *
            max(0,min(a[3],b[3])-max(a[1],b[1])) / min(area(a),area(b)))


def detect(record):
    aspect = record['aspect']
    paths = [p for p in record['paths'] if min(p[:2]) >= -.002 and max(p[2:4]) <= 1.002]
    strokes = [p for p in paths if 's' in p[4]]
    vertical = [p for p in strokes if (p[2]-p[0])*aspect < .003 and p[3]-p[1] >= .10]
    frames = [p for p in strokes if (p[2]-p[0])*aspect >= .17 and .08 <= p[3]-p[1] <= .8]
    candidates = []
    for l,y,r,b,*_ in strokes:
        width = r-l
        if width*aspect < .17 or b-y > .003:
            continue
        for x,t,_,bottom,*_ in vertical:
            if abs(x-l)*aspect < .01 and t-.005 <= y <= bottom+.005:
                candidates.append((0,'axes',[l,t,r,bottom]))
        bars = [p for p in paths if 'f' in p[4] and l <= p[0] < p[2] <= r
                and .001 < (p[2]-p[0])/width < .48 and p[3]-p[1] > .02
                and min(abs(y-p[3]),abs(y-p[1])) < .006]
        borders = [p for p in frames if abs(p[0]-l)+abs(p[2]-r) < .16*width
                   and abs(p[3]-y) < .035]
        if len(bars) >= 2 or borders:
            candidates.append((1,'baseline',union([[l,y,r,b],*bars,*borders])))
    candidates.extend((2,'series',p[:4]) for p in frames if p[5] >= 6)
    candidates.extend((3,'raster',p[:4]) for p in record['images']
                      if .15 <= p[3]-p[1] <= .75 and (p[2]-p[0])*aspect >= .25
                      and min(p[:2]) >= 0 and max(p[2:4]) <= 1)
    accepted = []
    reasons = []
    for _,kind,p in sorted(candidates,key=lambda c:(c[0],-area(c[2]),c[2])):
        if area(p) <= .005 or any(overlap(p,q) > .55 for q in accepted):
            continue
        accepted.append(p)
        reasons.append(kind)
    boxes = []
    for (l,t,r,b),kind in zip(accepted,reasons):
        dx = min(.05/aspect,.10*(r-l))
        left = min(.08/aspect,.18*(r-l)) if kind=='axes' else dx
        top = .018 if kind=='axes' else .034
        boxes.append([round(max(0,min(1,z)),6) for z in (l-left,t-top,r+dx,b+.047)])
    return dict(id=record['id'],boxes=boxes,reason=', '.join(reasons) or 'no supported geometry')


if __name__ == '__main__':
    with open(sys.argv[1]) as source:
        for line in source:
            print(json.dumps(detect(json.loads(line)),allow_nan=False))
