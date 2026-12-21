"""Freeze the historical controls and four unscored queries before ranking."""
from hashlib import sha256
import json

from scripts.studio_recovery import books, ROOT, STUDIO

EXTRA = [
    ('History','operating','0001193125-26-142359/d847314dex99c4','packet',5,1),
    ('Bridge','mechanics','0001104659-26-008735/tm2534023d8_ex99-ciii','ciii',10,1),
    ('Jewel','mechanics','0001104659-26-008735/tm2534023d8_ex99-cvi','packet',3,1),
]
QUERIES = [('History',5), ('Plan',6), ('Bridge',10), ('Jewel',3)]


def inputs():
    rows, files, targets = [], [], {}
    for name,sub,src,packet,start,_ in [*books(), *EXTRA]:
        path = STUDIO/sub/(packet+'.json')
        files.append(path)
        data = json.loads(path.read_text())
        directory = ROOT/'corpus/edgar'/src
        for i, page in enumerate(data['pages'], 1):
            image = directory/page['image']
            if page['number']!=i or sha256(image.read_bytes()).hexdigest()!=page['sha256']:
                raise ValueError('Check source page')
            if name in ('History','Bridge','Jewel') and i==start:
                targets[name]=len(rows)
            if name=='History' and i==6:
                targets['Plan']=len(rows)
            rows.append((image,page))
    if len(rows)!=289:
        raise ValueError('Unexpected reference pool')
    queries = []
    for name,n in QUERIES:
        path=STUDIO/('operating/final' if name in ('History','Plan') else 'mechanics')/(name+'.pdf')
        idx=targets[name]
        if rows[idx][1]['number']!=n or sum(p['sha256']==rows[idx][1]['sha256'] for _,p in rows)!=1:
            raise ValueError('Ambiguous target')
        files.append(path)
        queries.append((name,path,idx))
    manifest=[(str(f.relative_to(ROOT)),sha256(f.read_bytes()).hexdigest()) for f in files]
    digest=sha256(json.dumps(manifest).encode()).hexdigest()
    return rows,queries,digest


if __name__=='__main__':
    print(inputs()[2])
