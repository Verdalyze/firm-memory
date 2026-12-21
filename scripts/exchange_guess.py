"""Open-reference repair of GUESS, Solomon Partners page 17, isolated from H25."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas

from scripts.reference_book import digest, prepare, pdf_text
from scripts.studio_modern_review import ROOT, sheet
from scripts.studio_evidence import check_image

DEAL = ROOT/'corpus/edgar/0001193125-25-230454'
BOOK = DEAL/'d10665dex99c1'
OUT = ROOT/'corpus/research/exchange/guess'
MARK = ROOT/'corpus/research/studio/ownership/marks/solomon.png'
BENCH = ROOT/'corpus/bench/h25-chatgpt'
SKILL = Path.home()/'.codex/plugins/cache/openai-primary-runtime/presentations/26.1218.11356/skills/presentations'
NODE = Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'


def sources():
    packet = prepare(BOOK/'exhibit.htm', [17])
    page = packet['pages'][16]
    if page['sha256'] != '911c2a0d33367a1fb60996ff9cf5e7c43db150e3db5d0e6b7f702817a66a43cd':
        raise ValueError('Check page 17 mapping')
    if digest(MARK) != 'e1144ef429efa17eeaa9171d1aa1a796628444a00f6acba7968c9f8487018d29':
        raise ValueError('Check Solomon Partners mark')
    proxy = ' '.join((DEAL/'proxy.txt').read_text().split())
    sample = proxy.split('acquisition premiums for 48 transactions announced ')[1].split('Solomon applied this premium')[0]
    for term in ['August 19, 2020 to August 18, 2025', '$500 million to $1.0 billion',
                 'at least a 50% stake', 'one trading day prior', 'median premium of 34.2%']:
        if term not in sample:
            raise ValueError(term)
    text = ' '.join(page['text'].split()).replace('—', ' - ')
    if 'Premium One-Day Median 34.2% Deal Points 48' not in text:
        raise ValueError('Recheck sample and units')
    (OUT/'packet.json').write_text(json.dumps(packet, indent=2))
    return BOOK/page['image'], dict(
        title=text.split(' SHARE PRICE')[0],
        subtitle=text[text.index('SHARE PRICE'):text.index(' Premium One-Day')].replace(' MARKET ', ' MARKET\n', 1),
        notes=text[text.index('Note:'):text.index(' 17 Private')].replace(' Source:', '\nSource:'),
        url=json.loads((DEAL/'proxy.json').read_text())['url'])


BUILDER = r"""
import fs from 'node:fs/promises';
import {Presentation,PresentationFile} from '@oai/artifact-tool';
const [skill, python, mark, work] = process.argv.slice(2);
process.env.RUNTIME_NODE_MODULES=work+"/node_modules";
const {finalizePresentation,makeSpeakerNotesParagraphs} = await import(skill+'/container_tools/artifact_tool_utils.mjs');
const src = JSON.parse(await fs.readFile('source.json','utf8'));
const face='Arial', purple='#500878', blue='#003C92';
const fontPolicy={basis:'design',families:[face]};
const px=v=>v*4/3;
const pos=(x,y,w,h)=>({left:px(x),top:px(y),width:px(w),height:px(h)});
const deck=Presentation.create({slideSize:{width:px(880),height:px(660)}});
const slide=deck.slides.add();
const clear={style:'solid',fill:'none',width:0};
const zero={left:0,right:0,bottom:0,top:0};
function box(name,text,bounds,size,color,fill='none',alignment='left'){
  const b=slide.shapes.add({name,geometry:'textbox',position:bounds,fill,line:clear});
  b.text=text;
  b.text.style={typeface:face,fontSize:size+'pt',color,alignment,verticalAlignment:'middle',
                wrap:'square',autoFit:'none',insets:zero};
}
box('Title',src.title,pos(11,27,855,39),26,purple);
slide.shapes.add({name:'Title rule',geometry:'rect',position:pos(0,67,94,1.5),fill:'#8D4FB1',line:clear});
box('Subtitle',src.subtitle,pos(11,71,858,49),17.5,blue);
const table=slide.tables.add({rows:4,columns:2,...pos(281,274,322,112),columnWidths:[px(126),px(196)],
 values:[['','Premium'],['','One-Day'],['Median','34.2%'],['Deal Points','48']]});
table.styleOptions={bandedRows:false,headerRow:false,firstColumn:false};
for(let i=0;i<4;i++){
  table.rows[i].height=px([27,25,34,26][i]);
  for(let j=0;j<2;j++){
    const c=table.getCell(i,j);
    const header=i===0 && j===1;
    c.fill=header?purple:'#FFFFFF';
    c.margins={...zero,top:i===2?px(8):0};
    c.anchor='center';
    c.borders={left:clear,right:clear,top:clear,bottom:i===1&&j?{style:'solid',fill:'#000000',width:px(1.4)}:clear};
    c.text.style={typeface:face,fontSize:'18pt',bold:i===2||header,alignment:j?'center':'left',
                  color:header?'#FFFFFF':'#000000',verticalAlignment:'middle'};
  }
}
box('Source',src.notes,pos(111,584,620,75),9.5,'#414141');
box('Classification','Private and Confidential',pos(740,639,95,18),8,'#707070','none','right');
box('Filed page','17',pos(838,628,32,32),8,'#FFFFFF',purple,'center');
slide.images.add({blob:await fs.readFile(mark),contentType:'image/png',alt:'Solomon Partners',
                  position:pos(9,627,92,23),fit:'contain'});
slide.speakerNotes.text=makeSpeakerNotesParagraphs({sources:[
 'Solomon Partners, GUESS committee materials, p. 17. SEC accession 0001193125-25-230454, exhibit (c)(1). Reconstructed for research.',
 'Solomon Partners mark from exhibit (c)(2), page 7.',
 'GUESS definitive proxy, Premiums Paid Analysis. '+src.url]});
const draft=work+'/draft.pptx';
await (await PresentationFile.exportPptx(deck)).save(draft);
await fs.mkdir(work+'/validated');
await finalizePresentation({workspaceDir:work,candidatePath:draft,finalPath:work+'/validated/Revised.pptx',
  pythonExecutable:python,requestedSlideCount:1,requiredNativeTableOwnerSlides:[1],requiredNativeChartOwnerSlides:[],
  integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',
  layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',
  layoutArgs:['--expected-slide-size-emu','11176000,8382000','--require-native-table-slide','1'],
  fontPolicy,verifyArtifactToolImport:true,receiptPath:work+'/checks.json'});
"""


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    image, src = sources()
    work = Path(tempfile.mkdtemp(dir=OUT,prefix='.build-'))
    (work/'node_modules').symlink_to(NODE/'node_modules',target_is_directory=True)
    (work/'source.json').write_text(json.dumps(src))
    (work/'build.mjs').write_text(BUILDER)
    node = NODE/'bin/node'
    subprocess.run([node,'--check','build.mjs'],cwd=work,check=True)
    subprocess.run([node,'build.mjs',SKILL,sys.executable,MARK,work],cwd=work,check=True)
    deck = work/'validated/Revised.pptx'
    with ZipFile(deck) as z:
        assert b'Premiums Paid Analysis' in z.read('ppt/notesSlides/notesSlide1.xml')
        assert b'<a:tbl>' in z.read('ppt/slides/slide1.xml')
    subprocess.run(['soffice','-env:UserInstallation='+(work/'lo').as_uri(),'--headless',
                    '--convert-to','pdf','--outdir',work,deck],check=True)
    revised = work/'Revised.pdf'
    text, = pdf_text(revised)
    for term in [src['title'],src['subtitle'],src['notes'],'34.2%','48','One-Day','Deal Points']:
        if ''.join(term.split()) not in ''.join(text.split()):
            raise ValueError(term)
    run = json.loads((BENCH/'results.json').read_text())['runs'][1][0]
    prior = BENCH/'bench/runs'/run/'0001193125-25-230454-g10665dsp037.jpg'
    for name, jpg in [('Source',image),('Earlier',prior)]:
        canvas = Canvas(str(OUT/(name+'.pdf')), pagesize=(880,660))
        canvas.drawImage(str(jpg),0,0,880,660,preserveAspectRatio=True)
        canvas.save()
    pdf=PdfWriter()
    for label,source,caption in [
        ('Earlier native draft',prior,'The earlier draft compares EBITDA multiples for three retail deals. The source asks what premium buyers paid across 48 deals.'),
        ('Solomon Partners, filed page 17',image,'The original and the new draft report a 34.2% median premium to the prior trading day’s close. The new draft enlarges the selection criteria.')]:
        pdf.add_page(sheet('GUESS, Inc.   /   Premiums paid',label,'Revised exhibit',source,revised,caption))
    pdf.write(OUT/'Comparison.pdf')
    for i, (stem, jpg) in enumerate([('Earlier',prior),('Source',image)]):
        reference = {'image': digest(jpg)}
        check_image(PdfReader(OUT/(stem+'.pdf')).pages[0], reference)
        check_image(PdfReader(OUT/'Comparison.pdf').pages[i], reference)
    for path in [revised,deck]:
        shutil.copyfile(path,OUT/path.name)


if __name__ == '__main__':
    build()
