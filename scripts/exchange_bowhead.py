"""Rebuild one public KBW exhibit with a richer evidence budget than H25."""
import json
from pathlib import Path
import shutil
import re
import subprocess
import sys
import tempfile
from xml.etree import ElementTree
from zipfile import ZipFile

from PIL import Image
from reportlab.pdfgen.canvas import Canvas

from scripts.reference_book import Exhibit, digest, pdf_text

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'corpus/research/exchange/bowhead'
BOOK = ROOT / 'corpus/edgar/0001140361-26-034886/ny20080231x2_ex-c12'
ARCHIVE = ROOT / 'corpus/bench/h25-chatgpt/bench/runs/gpt-6.1-sol-xbank-v3b-native-20261221180321'
TASK = '0001140361-26-034886-ny20080231x2_exc12-img20'
URL = 'https://www.sec.gov/Archives/edgar/data/2002473/000114036126034886/ny20080231x2_ex-c12.htm'
NODE = Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
SKILL = next((Path.home()/'.codex/plugins/cache/openai-primary-runtime/presentations').glob('*/skills/presentations'))
SCHEDULE = [[88, 95, 121, 141, 160], [353, 403, 448, 490, 526]]


def packet():
    source = BOOK / 'exhibit.htm'
    parser = Exhibit(BOOK)
    parser.feed(source.read_text())
    parser.close()
    pages = parser.pages
    if parser.depth or len(pages) != 30 or [i for i, row in enumerate(pages) if not row.get('text', '').strip()] != [29]:
        raise ValueError('Reconcile text layers with printed pages')
    for n, row in enumerate(pages, 1):
        row['number'] = n
    if pages[-1]['sha256'] != '59624325ec9a6ebf32ff99f5f13ddf47d1f48384d8ea22b817b59d796d558ac1':
        raise ValueError('Recheck the logo-only closing page')
    pages[-1]['text'] = 'KBW   KEEFE, BRUYETTE & WOODS   A Stifel Company'
    pages[-1]['method'] = 'Manual reading of image 30'
    image = BOOK / pages[19]['image']
    if digest(image) != 'bca4518cbb413da6af58c37465483f43b2bde456dfc6f59cef1a53de10573aeb':
        raise ValueError('Recheck the source image and logo bounds')
    lines = json.loads(image.with_suffix('.json').read_text())['text'].splitlines()
    pages[19]['verified_reading'] = lines
    pages[19]['folio'] = 'Printed 20, text layer 19. Follow printed image.'
    pages[26]['folio'] = 'Printed 27, text layer 26. Follow printed image.'
    if [int(n) for n in re.findall(r'\$(\d+)\s+million', pages[19]['text'])] != sum(SCHEDULE, []):
        raise ValueError('SEC schedule mismatch')
    precise = [88.3, 95.0, 120.6, 141.1, 160.0]
    adjusted = 'Adjusted Net Income1 $78.8 ' + ' '.join(f'${x:.1f}' for x in precise)
    if (pages[26]['sha256'] != '16a8b742fb9478c8afa2cc15ff887aba2edc9b40d48bbaa202d20e2549de580f'
            or [round(x) for x in precise] != SCHEDULE[0]
            or adjusted not in ' '.join(pages[26]['text'].split())):
        raise ValueError('Check adjusted earnings on printed page 27')
    proxy = json.loads((ROOT / 'corpus/bench/tasks' / (TASK + '.json')).read_text())
    if any(str(value) in proxy['facts'] for value in sum(SCHEDULE, [])):
        raise ValueError('Re-evaluate the historical input budget')
    return dict(pages=pages, source=URL, sha256=digest(source), target=20, proxy=proxy['facts_source'],
                prior=digest(ARCHIVE / (TASK + '.jpg')), schedule=SCHEDULE), image


def sensitivity(pages):
    """Offline diagnostic. Never overwrite the bank's displayed cells."""
    if (pages[20]['sha256'] != '2c14a4b3f4060c4b11b9ea0783f4ad0fc0bc452479095d47f95643bdc1e9f0bf'
            or pages[24]['sha256'] != 'a2fe7536aed2909d88f0b5aeae6a4ed37267cddd424be9a67360896746700199'):
        raise ValueError('Recheck printed pages 21 and 25')
    grid, plan, bridge = [' '.join(pages[i]['text'].split()) for i in (20, 24, 26)]
    earnings = [88.3, 95.0, 120.6, 141.1, 160.0]
    equity = [353.1, 402.6, 448.3, 490.1, 526.2]
    dividends = [200.6, 33.2, 65.6, 96.5, 121.1]
    for name, values in [('Adjusted Net Income (Non-GAAP)1 $78.8', earnings),
                         ('Total Equity4 $524.2', equity), ('Dividends3 -', dividends)]:
        if name + ''.join(f' ${x:.1f}' for x in values) not in plan:
            raise ValueError('Missing forecast row ' + name)
    if [list(map(round, v)) for v in (earnings, equity)] != SCHEDULE:
        raise ValueError('Schedule cannot be confirmed against page 25')
    if any('34,698,212 shares' not in text for text in (plan, bridge)):
        raise ValueError('Share basis')
    rates = [7.5, 8.5, 9.5, 10.5, 11.5]
    multiples = [1.75, 2.00, 2.25, 2.50, 2.75]
    if (' '.join(f'{r}%' for r in rates) not in grid
            or ' '.join(f'{m:.2f}x' for m in multiples) not in grid):
        raise ValueError('Axes')
    cents = [int(a+b) for a, b in re.findall(r'\$(\d+)\.(\d\d)', grid)]
    if len(cents) != 25:
        raise ValueError('Expected 25 sensitivity cells')

    def value(rate, multiple, *, shift=0, terminal=equity[-1], shares=34.698212, flows=dividends):
        factor = 1 + rate / 100
        pv = sum(d / factor ** (year - shift) for year, d in enumerate(flows, 1))
        return (pv + terminal * multiple / factor ** 5) / shares

    scenarios = dict(year_end={}, midyear_dividends=dict(shift=0.5), rounded_equity=dict(terminal=526),
                     rounded_shares=dict(shares=34.7), earnings_as_dividends=dict(flows=earnings))
    rows = []
    for i, rate in enumerate(rates):
        for j, multiple in enumerate(multiples):
            row = dict(rate_pct=rate, multiple=multiple, filed_cents=cents[i*5+j])
            for key, options in scenarios.items():
                row[key] = round(value(rate, multiple, **options)*100)
            rows.append(row)
    counts = {k: sum(r[k] == r['filed_cents'] for r in rows) for k in scenarios}
    if counts['year_end'] != 20 or any(rows[i]['year_end'] != rows[i]['filed_cents'] for i in (4, 20)):
        raise ValueError('Recheck DDM reconstruction')
    return dict(matches=counts, rows=rows)


def verify(path, expected):
    with ZipFile(path) as z:
        slide = ElementTree.fromstring(z.read('ppt/slides/slide1.xml'))
        tables = slide.findall('.//{*}tbl')
        if len(tables) != 2 or len(slide.findall('.//{*}pic')) != 1:
            raise ValueError('Expected two editable schedules and one KBW logo')
        for table, values in zip(tables, expected, strict=True):
            rows = [[''.join(cell.itertext()).strip() for cell in row.findall('{*}tc')]
                    for row in table.findall('{*}tr')]
            if rows != [[f'{y}:', f'${v} million'] for y, v in enumerate(values, 2027)]:
                raise ValueError(rows)
        if URL not in z.read('ppt/notesSlides/notesSlide1.xml').decode():
            raise ValueError('Missing source')
    text, = pdf_text(path.with_suffix('.pdf'))
    pairs = re.findall(r'(20\d\d):\s*\$(\d+) million', ' '.join(text.split()))
    if pairs != [(str(y), str(v)) for series in expected for y, v in enumerate(series, 2027)]:
        raise ValueError(pairs)
    for word in ('1.50x', '21%', 'prior to purchase accounting', '1.75x', '2.75x', '7.5%', '11.5%', 'Page 20'):
        if word not in text:
            raise ValueError(word)


# Positions are in the filed 3300 x 2482 image's coordinates.
BUILD = r"""
import fs from "node:fs/promises";
import {Presentation, PresentationFile} from "@oai/artifact-tool";
const [out, skill, python] = process.argv.slice(2);
process.env.RUNTIME_NODE_MODULES=process.cwd()+"/node_modules";
const {makeSpeakerNotesParagraphs, finalizePresentation} = await import(skill + "/container_tools/artifact_tool_utils.mjs");
const {source, schedule, pages} = JSON.parse(await fs.readFile(out+"/packet.json","utf8"));
const lines = pages[19].verified_reading;
const family = "Carlito";
const fontPolicy = {basis:"design",families:[family]};
const deck = Presentation.create({slideSize:{width:1100,height:2482/3}});
const slide = deck.slides.add();
const navy = "#032F53";
const edge = {style:"solid",fill:"none",width:0};
const bounds = (x,y,w,h)=>({left:x/3,top:y/3,width:w/3,height:h/3});
const none = {left:0,top:0,right:0,bottom:0};
const style = {typeface:family,fontSize:"12pt",characterSpacing:12,color:navy,alignment:"left",verticalAlignment:"middle",
               autoFit:"none",wrap:"none",insets:none};
function para(text, mark, gap=56) {
    const offset = Math.round(gap/3*9525);
    return {runs:typeof text === "string" ? [text] : text,
            marginLeft:offset,indent:-offset,spaceBefore:0,spaceAfter:0,
            paragraphStyle:{bulletCharacter:mark,bulletSizePercent:100000}};
}
function label(name,text,x,y,w,h,format={}) {
    const box=slide.shapes.add({name,geometry:"textbox",position:bounds(x,y-h/2,w,h),fill:"none",line:edge});
    box.text=text;
    box.text.style={...style,...format};
}
label("Title",lines[0],138,246,2600,89,{fontSize:"19.5pt",characterSpacing:5,bold:true});
slide.shapes.add({name:"Title rule",geometry:"rect",position:bounds(138,295,3025,10),fill:navy,line:edge});
label("Subtitle",lines[1],178,375,2600,85,{fontSize:"17.5pt",characterSpacing:0,bold:true,italic:true});
function bullet(y,text) {
    label("Assumption", [para(text,"•")],180,y,2990,55);
}
bullet(514,lines[2]);
const [first,second]=lines[3].replaceAll("'","’").split(" to reflect ");
bullet(641,first+" to");
label("Continuation","reflect "+second,236,696,2900,54);
function section(i,y,split) {
    const line=lines[i], k=line.indexOf(split);
    bullet(y,[{run:line.slice(0,k),style:{bold:true}},{run:line.slice(k),style:{italic:true}}]);
}
section(4,823," Bowhead");
section(10,1266," prior");
for (const [k,series] of schedule.entries()){
    const values=series.map((v,i)=>[""+(2027+i)+":","$"+v+" million"]);
    const table=slide.tables.add({rows:5,columns:2,...bounds(332,856+443*k,850,317),columnWidths:[150,400/3],values});
    table.styleOptions={headerRow:false,bandedRows:false,firstColumn:false};
    const border={style:"solid",width:0.5,fill:"#FFFFFF"};
    table.cells.block({row:0,column:0,rowCount:5,columnCount:2}).assign({margins:none,anchor:"center",fill:"#FFFFFF"});
    for (let i=0;i<5;i++){
        table.rows[i].height=317/15;
        table.getCell(i,0).text.set([para("\u2002\u2009"+values[i][0],"–")]);
        for (let j=0;j<2;j++) {
            const cell=table.getCell(i,j);
            cell.borders={left:border,right:border,top:border,bottom:border};
            cell.text.style={...style,bold:false};
        }
    }
}
[1710,1837,1964].forEach((y,k)=>bullet(y,lines[16+k]));
label("Note marker","(1)",180,2222,70,54,{fontSize:"9pt",italic:true});
label("Footnote",lines[19].slice(4),255,2222,1920,54,{fontSize:"9pt",italic:true});
label("Filed folio","Page 20",150,2323,195,60,{fontSize:"11pt",characterSpacing:0});
label("Classification","PRIVATE AND CONFIDENTIAL",357,2323,1740,60,{fontSize:"11pt",characterSpacing:0});
slide.images.add({blob:await fs.readFile(out+"/kbw.png"),contentType:"image/png",position:bounds(2440,2216,700,144)});
slide.speakerNotes.text=makeSpeakerNotesParagraphs({sources:[
    "KBW, Project Trident fairness opinion presentation, July 30, 2026, printed pages 20 and 27. "+source,
    "Page 27 reconciles projected net income to adjusted net income. The schedule rounds the adjusted figures to the nearest million dollars.",
    "The GAAP equity figures exclude purchase accounting adjustments. The average equity row on page 27 uses a different basis."
]});
const candidatePath=process.cwd()+"/draft.pptx";
await (await PresentationFile.exportPptx(deck)).save(candidatePath);
await finalizePresentation({workspaceDir:out,candidatePath,finalPath:process.cwd()+"/delivery/Revised.pptx",
  pythonExecutable:python,requestedSlideCount:1,fontPolicy,requiredNativeTableOwnerSlides:[1],
  integrityValidatorPath:skill+"/container_tools/inspect_presentation_package_integrity.py",
  layoutValidatorPath:skill+"/container_tools/inspect_presentation_layout_geometry.py",
  layoutArgs:["--expected-slide-size-emu","10477500,7880350","--validate-bullet-geometry","--require-native-table-slide","1"],
  verifyArtifactToolImport:true,receiptPath:process.cwd()+"/validation.json"});
"""


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    data, image = packet()
    (OUT/'packet.json').write_text(json.dumps(data, indent=2))
    (OUT/'sensitivity.json').write_text(json.dumps(sensitivity(data['pages']), indent=2))
    for name, jpg in [('Source', image), ('Earlier', ARCHIVE / (TASK + '.jpg'))]:
        with Image.open(jpg) as im:
            w, h = im.size
        c = Canvas(str(OUT / f'{name}.pdf'), pagesize=(825, 825 * h / w))
        c.drawImage(str(jpg), 0, 0, 825, 825 * h / w)
        c.save()
    subprocess.run(['sips','-c','144','700','--cropOffset','2216','2440','-s','format','png',
                    image,'--out',OUT/'kbw.png'],check=True)
    work = Path(tempfile.mkdtemp(dir=OUT))
    (work/'node_modules').symlink_to(NODE/'node_modules')
    (work/'delivery').mkdir()
    (work/'build.mjs').write_text(BUILD)
    node = NODE/'bin/node'
    subprocess.run([node, '--check', 'build.mjs'], cwd=work, check=True)
    subprocess.run([node, 'build.mjs', OUT, SKILL, sys.executable], cwd=work, check=True)
    path = work/'delivery/Revised.pptx'
    subprocess.run(['soffice', f'-env:UserInstallation={work.as_uri()}/office','--headless',
                    '--convert-to','pdf','--outdir',path.parent,path],check=True)
    verify(path, SCHEDULE)
    for f in (path,path.with_suffix('.pdf')):
        shutil.copyfile(f, OUT/f.name)


if __name__ == '__main__':
    build()
