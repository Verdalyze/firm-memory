"""Offline label-position ablation. Run from the project root with the stored archive."""
import json
from pathlib import Path
import re
from unittest.mock import patch
from xml.etree import ElementTree as ET

OUT = Path('corpus/research/exchange/axis')
ROOT = Path('corpus/bench')
CASES = {
    84: ('Select Medical', 'Goldman Sachs, p. 4', 777, [(14.01, 690.4), (16.50, 781.7), (17.93, 834.1)]),
    144: ('Golden Entertainment', 'Macquarie, p. 7', 916, [(30, 1175)]),
    126: ('Surgery Partners', 'Centerview, p. 5', 992, [(15.75, 793.3), (25, 1191)]),
}


def scale(axis, value):
    (lo, x), (hi, y) = axis[0], axis[-1]
    if not lo <= value <= hi or lo == hi or x >= y:
        raise ValueError('Invalid USD per share domain')
    return x + (value-lo)*(y-x)/(hi-lo)


def verify(axis, marks):
    if any(abs(scale(axis, v)-x) > .1 for v, x in axis + marks):
        raise ValueError('USD marker or tick displaced')


def change(text, key, mode):
    if mode == 'Original' or key == 126:
        return text
    if key == 84:
        if mode.endswith('+'):
            text = text.replace('x="718" y="331" text-anchor="end"', 'x="728.1" y="295" text-anchor="middle"')
            text = text.replace('x="742" y="694" text-anchor="end"', 'x="752" y="659" text-anchor="middle"')
        # Keep the triangle over its white marker, with the rest of the label on the right.
        text = text.replace('x="834" y="729" font-size="13" class="n halo" text-anchor="middle"',
                            'x="828" y="729" font-size="13" class="n halo" text-anchor="start"')
        old = 'x="682" y="777" font-size="13" class="g halo" text-anchor="end"'
        pos = 'x="690.4" y="800" text-anchor="middle"' if mode.startswith('Row') else 'x="441" y="777" text-anchor="end"'
        new = pos+' font-size="13" class="g halo"'
    else:
        old = 'x="1175" y="918" class="m b"'
        new = 'x="1175" y="239" class="m b"' if mode.startswith('Row') else 'x="831" y="916" class="e b"'
    if text.count(old) != 1:
        raise ValueError('Unexpected archived markup')
    return text.replace(old, new)


# Independently read from the filed bank pages. Each tuple is USD per share.
PRICES = {
    84: [(15.04,25.33),(14.04,25.72),(9.99,29.87),(15.69,24.80)],
    144: [(27.96,33.33),(25.50,31.18),(24.76,30.56),(26.07,31.69),
          (25.45,31.11),(28.31,33.69),(28.39,35.62)],
    126: [(10.90,17.60),(15,24.40),(13.2,22.20),(18.9,22.1),(11.49,22.94),(14,24)],
}


def ranges(text, axis, prices):
    svg = ET.fromstring(text[text.index('<svg'):text.index('</svg>')+6])
    bars = [r for r in svg.findall('.//{*}rect')
            if not r.get('rx') and float(r.get('x',0)) >= axis[0][1] and float(r.get('x',0))+float(r.get('width')) <= axis[-1][1]
            and 24 <= float(r.get('height')) <= 42]
    deltas = []
    for bar, (low, high) in zip(bars, prices, strict=True):
        left, top = float(bar.get('x')), float(bar.get('y'))
        bottom = top + float(bar.get('height'))
        labels = [el.text for el in svg.findall('.//{*}text') if top <= float(el.get('y',0)) <= bottom
                  and re.fullmatch(r'\$[0-9]+\.[0-9]{2}',el.text or '')]
        if labels != [f'${low:.2f}', f'${high:.2f}']:
            raise ValueError('Check USD labels')
        deltas.extend([abs(left-scale(axis,low)),abs(left+float(bar.get('width'))-scale(axis,high))])
    if max(deltas) > .5:
        raise ValueError('Bar edge drift',deltas)
    return max(deltas)


def read(text, key):
    _, _, baseline, marks = CASES[key]
    svg = ET.fromstring(text[text.index('<svg'):text.index('</svg>')+6])
    labels = svg.findall('.//{*}text')
    axis = [(float(t.text[1:]), float(t.get('x'))) for t in labels
            if t.get('y') == str(baseline) and re.fullmatch(r'\$\d+', t.text or '')]
    verify(axis, marks)
    lines = svg.findall('.//{*}line')
    for v, x in marks:
        if not any(line.get('x1') == line.get('x2') == str(x) for line in lines):
            raise ValueError('Missing vertical marker')
        if not any(f'${v:.2f}' in (t.text or '') for t in labels):
            raise ValueError('Missing USD label')
    return axis, [t.text for t in svg.iter()], [t.attrib for t in svg.iter() if not t.tag.endswith('}text')]


MEASURE = """<script>
onload=()=>{
 const d=document.querySelector('iframe').contentDocument;
 const labels=[...d.querySelectorAll('svg text')].map(t=>[t.textContent,t.getBoundingClientRect()]);
 const lines=[...d.querySelectorAll('svg line')].filter(l=>l.getAttribute('x1')===l.getAttribute('x2'));
 const hits=[];
 for(const line of lines){
   const box=line.getBoundingClientRect(), x=+line.getAttribute('x1');
   if(!MARKS.includes(x))continue;
   const half=parseFloat(d.defaultView.getComputedStyle(line).strokeWidth)/2;
   for(const [t,r] of labels)
     if(r.left<box.x+half && r.right>box.x-half && r.top<box.bottom && r.bottom>box.top) hits.push([x,t]);
 }
 document.querySelector('output').textContent=JSON.stringify(hits);
}
</script>"""


def replay(key, record):
    from scripts import exchange_footer, exchange_svg
    from PIL import Image, ImageChops
    (folder, tid), _ = record
    name, bank, _, marks = CASES[key]
    src = ROOT/'runs'/folder
    task = json.loads((ROOT/'tasks'/(tid+'.json')).read_text())
    reference = Path('corpus')/task['slide']
    if not task['bank'].startswith(bank.split(',')[0]):
        raise ValueError('Check source')
    original = (src/(tid+'.html')).read_text()
    snapshot = read(original, key)
    drift = ranges(original, snapshot[0], PRICES[key])
    prior = Image.open(src/(tid+'.png')).convert('RGB')
    report = dict(drift=drift, reference=str(reference), proxy=task['facts_source'], source=str(src/(tid+'.html')))
    variants = ['Original'] if key == 126 else ['Original','Side','Row']
    if key == 84:
        variants.extend(['Side+','Row+'])
    slides = [(change(original, key, v), *prior.size) for v in variants]
    for v, (html,w,h), audit in zip(variants, slides, exchange_svg.inspect(slides), strict=True):
        if snapshot != read(html, key):
            raise ValueError('Text, tick or shape changed')
        target = OUT/f'{key}-{v}.png'
        (OUT/f'{key}-{v}.html').write_text(html)
        with patch.object(exchange_footer,'MEASURE',MEASURE.replace('MARKS',json.dumps([x for _,x in marks]))):
            line_hits = exchange_footer.render(html, (w,h), target)
        diff = ImageChops.difference(prior,Image.open(target).convert('RGB')).getbbox()
        report[v] = dict(text=audit['hits'],lines=line_hits,changed=diff)
    print(name,report)
    return report


def compare(results):
    from reportlab.pdfgen.canvas import Canvas
    from pptx import Presentation
    native = next((ROOT/'h25-chatgpt/bench/runs').glob('*native*180321/*cxiiiimg005.pptx'))
    ppt = Presentation(native)
    shapes = {s.name:s.left*1100/ppt.slide_width for s in ppt.slides[0].shapes}
    ticks = [(v,shapes[f'Gridline {v}']) for v in range(0,31,5)]
    verify(ticks, [(float(k.split('$')[-1]),x) for k,x in shapes.items() if k.startswith('Line: ')])
    pdf = Canvas(str(OUT/'Axis comparison.pdf'), pagesize=(1680,1400))
    for key, result in results.items():
        name, bank, _, _ = CASES[key]
        pdf.setFont('Helvetica-Bold',27)
        pdf.drawString(30,1360,name)
        labels = [(bank,result['reference']),('Archived HTML',OUT/f'{key}-Original.png')]
        if key != 126:
            suffix = '+' if key == 84 else ''
            labels.extend([('Side label',OUT/f'{key}-Side{suffix}.png'),
                           ('Dedicated row',OUT/f'{key}-Row{suffix}.png')])
        else:
            labels.extend([('Select Medical   /   Native control',native.with_suffix('.jpg')),
                           ('Select Medical   /   Row before endpoint adjustment',OUT/'84-Row.png')])
        for i,(label,path) in enumerate(labels):
            x,y=30+820*(i%2),680-660*(i//2)
            pdf.setFont('Helvetica',19)
            pdf.drawString(x,y+625,label)
            pdf.drawImage(str(path),x,y,795,610,preserveAspectRatio=True)
        pdf.showPage()
    pdf.save()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = json.loads((OUT.parent/'svg.json').read_text())
    results = {k:replay(k,data[k]) for k in CASES}
    compare(results)
    (OUT/'log.json').write_text(json.dumps(results,indent=2))


if __name__=='__main__':
    main()
