"""Estimate title conventions on unseen issuers using only archived public material."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess

OUT = Path('corpus/research/house-transfer')
SKIP = {'cover', 'section divider', 'disclaimer', 'agenda', 'appendix divider', 'unknown'}


def ocr(row):
    from PIL import Image
    path = Path(row['file'])
    cache = OUT / path.parent.parent.name / path.parent.name / (path.stem+'.tsv')
    if not cache.exists():
        cache.parent.mkdir(exist_ok=True, parents=True)
        with Image.open(path) as im:
            strip = im.crop((0,0,im.width,int(.20*im.height))).convert('L')
        buf = BytesIO()
        strip.save(buf,'PNG')
        result = subprocess.run(['tesseract','stdin','stdout','--psm','11','tsv'],
                                input=buf.getvalue(), capture_output=True, check=True, timeout=60)
        cache.write_bytes(result.stdout)
    return cache


def archive():
    from scripts.research_visual_retrieval import records
    rows = [r for r in records() if r['kind'] not in SKIP]
    with ThreadPoolExecutor(6) as pool:
        return list(zip(rows,pool.map(ocr,rows)))


def role(kind):
    if re.search('valuation|premium|wacc|multiple|discounted|precedent|dcf|lbo|trading comp',kind):
        return None
    for category,pattern in [
        ('process','process|timeline|workstream|diligence|next steps|calendar'),
        ('operations','projection|forecast|operating|financial summary|company overview|business overview'),
        ('market','industry overview|market overview|share price performance|stock price performance|research analyst|analyst research'),
        ('transaction','transaction overview|situation overview|situation update|ownership|shareholder|transaction terms|proposal summary'),
    ]:
        if re.search(pattern,kind):
            return category
    return None


def title_boxes(title, lines):
    key = lambda s: re.sub('[^a-z0-9]','',s.lower())
    words = [key(w) for w in title.split() if len(key(w))>=2]
    if len(words)<2:
        return []
    found = defaultdict(list)
    for line in lines:
        cols=line.split('\t')
        if len(cols)==12 and cols[0]=='5' and float(cols[10])>=65 and key(cols[11]) in words:
            box=tuple(map(int,cols[6:10]))
            if box[3]>=10:
                found[tuple(cols[1:5])].append((key(cols[11]),box))
    matches=[]
    for line in found.values():
        if line[0][0]==words[0] and len(set(w for w,_ in line))>=max(2,.5*len(set(words))):
            matches.append([box for w,box in line])
    return max(matches,key=lambda boxes:sum(b[3] for b in boxes),default=[])


def measure(row, cache):
    import numpy as np
    from PIL import Image
    from statistics import median
    path=Path(row['file'])
    title=json.loads(path.with_suffix('.json').read_text()).get('title') or ''
    boxes=title_boxes(title, cache.read_text().splitlines())
    if not boxes:
        return None
    with Image.open(path) as im:
        w,h=im.size
        pixels=np.concatenate([np.asarray(im.crop((x,y,x+a,y+b)).convert('RGB')).reshape(-1,3)
                               for x,y,a,b in boxes])
    luminance=pixels.mean(axis=1)
    if np.median(luminance)<150:
        return None
    color=np.median(pixels[luminance<=np.percentile(luminance,15)],axis=0)
    return [100*boxes[0][0]/w,100*min(b[1] for b in boxes)/h,
            100*median(b[3] for b in boxes)/h,*color.tolist()]


def midpoint(vectors):
    from statistics import median
    return list(map(median,zip(*vectors)))


def prediction(rows, target, method):
    cik,bank,topic,_,*aspect=target
    all_refs=defaultdict(list)
    firm=defaultdict(list)
    same=defaultdict(list)
    shape=defaultdict(list)
    joint=defaultdict(list)
    for company,adviser,role_name,vector,*ratio in rows:
        if company==cik:
            continue
        all_refs[company].append(vector)
        if adviser==bank:
            firm[company].append(vector)
            if ratio==aspect:
                shape[company].append(vector)
                if role_name==topic:
                    joint[company].append(vector)
            if role_name==topic:
                same[company].append(vector)
    pool=all_refs
    if method!='global' and len(firm)>=(2 if method=='two' else 1):
        pool=same if method=='topic' and same else firm
    if method=='aspect':
        pool=shape or firm or all_refs
    if method=='joint':
        pool=joint or shape or same or firm or all_refs
    return midpoint([midpoint(vectors) for vectors in pool.values()])


def main():
    import numpy as np
    pairs=archive()
    rows=[]
    kept=[]
    for row,cache in pairs:
        vector=measure(row,cache)
        if vector:
            dim=cache.read_text().splitlines()[1].split('\t')
            wide=int(dim[8]) / (5*int(dim[9])) > 1.5
            rows.append((row['cik'],row['bank'],role(row['kind']),vector,wide))
            kept.append(dict(file=row['file'],vector=vector))
    (OUT/'measured.json').write_text(json.dumps(kept))
    print('archive',len(pairs),'measured',len(rows),'nonvaluation inputs',sum(bool(role(r['kind'])) for r,_ in pairs))
    report=[]
    for row in rows:
        cik,bank,topic,value,wide=row
        if not topic:
            continue
        n=len({c for c,b,_,_,_ in rows if b==bank and c!=cik})
        result=dict(cik=cik,bank=bank,category=topic,refs=n)
        for method in ['global','house','two','topic','aspect','joint']:
            err=np.abs(np.array(value)-prediction(rows,row,method))
            result[method]=[*err[:3],err[3:].mean()]
        report.append(result)
    (OUT/'results.json').write_text(json.dumps(report))
    for group,select in [('all',lambda n:True),('supported',lambda n:n>=1),('one',lambda n:n==1),('two+',lambda n:n>=2)]:
        chosen=[r for r in report if select(r['refs'])]
        ids=sorted({r['cik'] for r in chosen})
        if not chosen:
            continue
        print(group,len(chosen),len(ids),len(set(r['bank'] for r in chosen)),Counter(r['category'] for r in chosen))
        for method in ['global','house','two','topic','aspect','joint']:
            means=np.array([np.mean([r[method] for r in chosen if r['cik']==c],axis=0) for c in ids])
            if method=='global':
                base=means
            print(method,means.mean(axis=0).round(3), 'wins', (means<base).sum(axis=0))


if __name__=='__main__':
    main()
