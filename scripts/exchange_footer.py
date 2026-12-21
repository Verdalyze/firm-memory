"""Two-page diagnostic on the surviving H25-GPT HTML collisions. Never edit archived outputs."""
import html
import json
from pathlib import Path
import re
import subprocess
import tempfile

from PIL import Image, ImageChops
from pypdf import PdfWriter

from scripts.layout_audit import CHROME, ROOT, inspect, warning
from scripts.studio_modern_review import sheet

OUT = Path('corpus/research/exchange/footer')
GPT = ROOT/'h25-chatgpt'
BLOCK = GPT/'bench/runs'/(GPT/'2-html/run.txt').read_text().strip()
CASES = {'0001193125-26-067535-g95008ex99_c2p5g1':'Clearwater', '0001193125-26-362085-g75151ex16cxxvp18g1':'Utz'}

MEASURE = """<script>
onload=()=>{
 const d=document.querySelector('iframe').contentDocument;
 const rect=s=>d.querySelector(s).getBoundingClientRect();
 const notes=rect('.notes');
 const body=rect('table,.chart');
 const footer=rect('.footer');
 const last=Math.max(body.bottom,...Array.from(d.querySelectorAll('.row>*'),el=>el.getBoundingClientRect().bottom));
 const overflow=Array.from(d.querySelectorAll('.row')).filter(row=>
   Array.from(row.children).some(el=>el.getBoundingClientRect().bottom>row.getBoundingClientRect().bottom+1));
 const values={text:d.body.innerText, bodyGap:notes.top-last, footerGap:footer.top-notes.bottom,
   rowOverruns:overflow.length,
   marks:[...d.querySelectorAll('.bar,.value')].map(e=>{
     const r=e.getBoundingClientRect();return [r.x,r.width,r.height];
   })};
 document.querySelector('output').textContent=JSON.stringify(values);
}
</script>"""


def render(text, size, out):
    width,height = size
    policy = """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:">"""
    src = html.escape('<!doctype html>'+policy+re.sub(r'(?i)<!doctype[^>]*>', '', text))
    doc = (f'<!doctype html><meta charset="utf-8"><body style="margin:0"><iframe style="border:0;display:block" '
           f'sandbox="allow-same-origin" width="{width}" height="{height}" srcdoc="{src}"></iframe>'
           '<output style="display:none"></output>'+MEASURE)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp,'frame.html')
        path.write_text(doc)
        cmd = [CHROME,'--headless','--hide-scrollbars','--user-data-dir='+tmp,
               f'--window-size={width},{height}', '--force-device-scale-factor=1']
        data = subprocess.check_output([*cmd,'--dump-dom',path.as_uri()],text=True,stderr=subprocess.PIPE,timeout=120)
        result = json.loads(html.unescape(data.split('<output style="display:none">')[1].split('</output>')[0]))
        if out:
            subprocess.run([*cmd,'--screenshot='+str(out.resolve()),path.as_uri()],capture_output=True,check=True,timeout=120)
        return result


def variants(text):
    yield 'original', text
    shared = '.slide{padding-top:27px}.exhibit,.banner{margin-top:15px}.notes{margin-top:10px}'
    cells = 'td,th{padding-block:4px!important;height:auto!important}'
    body = cells if '<table' in text else ('.row{height:auto;min-height:59px}.label{padding-block:5px}'
                                              '.family{padding-block:4px}.bar{top:calc(50% - 9.5px)}.value{top:calc(50% - 9px)}')
    modes = [('body',body),('margins',shared),('both',shared+body)]
    for label,css in modes:
        yield label, text.replace('</head>', '<style>'+css+'</style></head>')


def audit(task,name,baseline):
    source = (BLOCK/(task+'.html')).read_text()
    original = BLOCK/(task+'.png')
    with Image.open(original) as im:
        size = im.size
    options = list(variants(source))
    checks = inspect([(text,*size) for _,text in options])
    if not all(baseline[key] == value for key,value in checks[0].items()):
        raise ValueError('Archive mismatch')
    results = {}
    for (label,text),check in zip(options,checks,strict=True):
        boxes = render(text,size,None)
        visible = boxes.pop('text')
        positions = boxes.pop('marks')
        if label=='original':
            content,marks = visible,positions
        stable = (visible==content and marks==positions and check['characters']==baseline['characters']
                  and check['lines']>=baseline['lines'])
        ok = stable and not warning(check) and min(boxes['bodyGap'],boxes['footerGap'])>=8 and not boxes['rowOverruns']
        results[label] = dict(**boxes,lines=check['lines'],characters=check['characters'],
                              hits=len(check['hits']),crop=len(check['crop']),stable=stable,ok=ok)
        print(name,label,results[label],flush=True)
    for label,text in options:
        if label not in ('original','both'):
            continue
        path = OUT/f'{name}-{label}.png'
        render(text,size,path)
        if label=='original':
            with Image.open(original) as a, Image.open(path) as b:
                delta = ImageChops.difference(a.convert('RGB'), b.convert('RGB'))
                if delta.getbbox():
                    raise ValueError(f'{name} baseline differs at {delta.getbbox()}')
        elif not results[label]['ok']:
            raise ValueError('Spacing repair failed')
    return results


def comparison():
    writer = PdfWriter()
    for task,name in CASES.items():
        revised = OUT/f'{name}-both.png'
        source = Path('corpus')/json.loads((ROOT/'tasks'/(task+'.json')).read_text())['slide']
        caption = ('Variable row heights keep the two wrapped labels clear of the following rows. The chart retains every range endpoint.'
                   if name=='Clearwater' else
                   'The final valuation rows now end 18 pixels above the notes. All three notes and every financial value remain intact.')
        for label,left,note in [('Archived HTML',OUT/f'{name}-original.png',caption),
                                ('Filed exhibit',source,'The repair changes spacing only. Differences in analysis and house style remain.')]:
            writer.add_page(sheet(name+'   /   Footer clearance',label,'Adjusted HTML',left,revised,note))
    writer.write(OUT/'Comparison.pdf')


if __name__ == '__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    baseline = json.loads((OUT.parent/'spacing.json').read_text())[1]
    assert {t for t,r in baseline.items() if r.get('pass')==[]}==CASES.keys()
    results = {name:audit(task,name,baseline[task]) for task,name in CASES.items()}
    (OUT/'audit.json').write_text(json.dumps(results,indent=2))
    comparison()
