"""Stratified visual review for specialist components in the private local atlas cache."""
from pathlib import Path
from collections import Counter, defaultdict
import re
import hashlib
import json
from scripts.visual_atlas import index

OUT = Path('corpus/research/studio/visual-missing')
RULES = {
 'Ring':r'donut|doughnut|pie chart',
 'Timeline':r'timeline|milestone|chronology',
 'Schedule':r'gantt|calendar|charter schedule',
 'Flow':r'flow diagram|process flow|process status diagram|chevron|structure diagram|org chart|venn',
 'Funnel':r'funnel|bidder.*stage',
 'Logo':r'logo',
 'Quotes':r'quote|quotation',
 'Strip':r'ownership.*strip|effort pie|bubble row|growth.*bubble|scorecard|gauge',
 'Map':r'\bmap\b|geographic footprint',
 'Tombstone':r'tombstone',
 'Product':r'product panel|product image|icon-based|photo',
 'Panels':r'four.panel|4.panel|2x2|4 charts|4 line|4 bar',
}
CUES = {
 'Map': r'geographic footprint|branch footprint|across \d+ states|our footprint|operating footprint|global footprint|branch network|geographic presence|geographic distribution',
 'Tombstone': r'selected (?:recent |relevant )?(?:advisory |m&a )?(?:transactions|experience)|transaction credentials|recent transactions|track record of',
 'Product':r'product portfolio|our products|product offerings|product suite|digital platform|our platform|mobile app|user experience|our brands',
 'Flow':r'transaction structure|organizational structure|process flow|operating model',
 'Funnel':r'parties contacted|potential bidders|parties approached|bidder outreach',
}
EXCLUDE = r'valuation|multiples?|discounted cash|\bdcf\b|\bwacc\b|premium[s]? paid|precedent transaction|trading comp|\blbo\b|fairness opinion|disclaimer'


def candidates(row):
    if re.search(EXCLUDE,row['kind']+' '+row['title'],re.I):
        return
    tags = ','.join(row['tags'])
    for key,pattern in RULES.items():
        if re.search(pattern,tags,re.I):
            yield key
        elif key in CUES and re.search(CUES[key],row.get('body',''),re.I):
            yield key


def select(rows):
    buckets = defaultdict(list)
    for r in rows:
        for key in candidates(r):
            tag = bool(re.search(RULES[key],','.join(r['tags']),re.I))
            buckets[key].append((not tag, r['image'], r))
    used, sample = set(), []
    for key in RULES:
        counts = Counter()
        for cap in (1,2,4,12):
            for cue, image, row in sorted(buckets[key]):
                if image in used or counts[row['cik']] >= cap or counts.total() >= 12:
                    continue
                used.add(image)
                counts[row['cik']] += 1
                digest = hashlib.sha256(Path(image).read_bytes()).hexdigest()[:12]
                sample.append(dict(key=key, cue=cue, id=digest, **{k: row[k] for k in ('company','title','page','image','collection','url')}))
        print(key, len(buckets[key]),counts.total(),len(counts))
    return sample


def supplemental():
    base = Path('corpus/research/investor')
    pages = json.loads((base/'pages.json').read_text())
    for key,pattern in [('Product',r'payments? (?:platforms?|ecosystem)|mobile|digital experience|credit card|app\b|platform solutions|consumer platforms|refresh.*branches|enterprise partnerships|new product'),
                        ('Map',r'markets? (?:globally|worldwide)|across .*? countries|global reach|global presence|global network|location[s]?|geograph|footprint|states\b')]:
        for r in pages:
            if re.search(pattern,r['text'][:315],re.I) and not re.search(r'^\s*(?:footnotes|end notes)',r['text'],re.I):
                path = base/r['image']
                yield dict(key=key,cue=True,company=r['company'],title='',page=r['page'],url=r['url'],
                           image=str(path),collection='Investor supplement',id=hashlib.sha256(path.read_bytes()).hexdigest()[:12])


def sheets(sample):
    from PIL import Image, ImageDraw
    for start in range(0,len(sample),24):
        grid = Image.new('RGB',(1280,1260),'#dae5ed')
        draw = ImageDraw.Draw(grid)
        for n,r in enumerate(sample[start:start+24]):
            x,y = (n%4)*320,(n//4)*210
            with Image.open(r['image']) as im:
                im.draft('RGB',(316,188))
                im.thumbnail((316,188))
                grid.paste(im,(x,y+19))
            draw.text((x+2,y+2),f"{n+start} {r['key']} {'cue' if r['cue'] else 'tag'} {r['company'][:25]}",fill='black')
        grid.save(OUT/f'sheet-{start}.jpg',quality=92)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    rows=index(Path('corpus'))
    print('pages',len(rows))
    sample=select(rows)+list(supplemental())
    (OUT/'sample.json').write_text(json.dumps(sample))
    sheets(sample)
