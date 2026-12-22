"""Reconstruct the Macquarie summary as one editable table in a local research export."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile
from xml.etree import ElementTree as ET

from pypdf import PdfReader
from reportlab.pdfgen.canvas import Canvas

from scripts.exchange_guess import NODE, SKILL
from scripts.reference_book import digest, prepare, pdf_text
from scripts.studio_evidence import check_image
from scripts.studio_modern_review import ROOT

BOOK = ROOT/'corpus/edgar/0001193125-25-310152/d63318dex99c5'
OUT = ROOT/'corpus/research/axis-v2/golden'
EARLIER = ROOT/'corpus/research/exchange/axis/144-Row.png'
URL = 'https://www.sec.gov/Archives/edgar/data/1071255/000119312525310152/d63318dex99c5.htm'


def source():
    book = prepare(BOOK/'exhibit.htm',[7])
    page = book['pages'][6]
    if len(book['pages'])!=13 or page['sha256']!='9a54ed1f8affbb09f9ff9bc4d3241db8e53799ed6d499727bd69fdd1a063a7a8':
        raise ValueError('Verify dated Macquarie exhibit')
    text=' '.join(page['text'].split())
    proxy=' '.join((BOOK.parent/'proxy.txt').read_text().split())
    # Follow the printed row order, including the separate NTM analysis and blank DCF metric.
    public='Select Public Company Trading Analysis'
    ntm='Golden NTM Trading Analysis'
    precedent='Selected Precedent Transactions Analysis'
    dcf='Discounted Cash Flow Analysis'
    rows=[
        ['','Financial','','',''],
        ['$ in millions except per share data','Metric','Range','Enterprise Value','Price Per Share ⁽¹⁾'],
        [public],
        ['EV / 2025E EBITDAR','$146','7.7x—8.7x','$1,125—$1,270','$27.96—$33.33'],
        ['EV / 2026E EBITDAR','$154','6.9x—7.9x','$1,058—$1,212','$25.50—$31.18'],
        ['EV / 2027E EBITDAR','$158','6.6x—7.6x','$1,038—$1,195','$24.76—$30.56'],
        [public+' Range','','','$1,073—$1,226','$26.07—$31.69'],
        [],[ntm],
        ['EV / NTM EBITDAR','$154','6.9x—7.9x','$1,056—$1,210','$25.45—$31.11'],
        [ntm,'','','$1,056—$1,210','$25.45—$31.11'],
        [],[precedent],
        ['EV / LTM Q3 2025E EBITDAR','$146','7.8x—8.8x','$1,134—$1,280','$28.31—$33.69'],
        [precedent+' Range','','','$1,134—$1,280','$28.31—$33.69'],
        [],[dcf],
        ['Exit Multiple Method','','6.9x—7.9x','$1,136—$1,332','$28.39—$35.62'],
        [dcf+' Range (2)','','','$1,136—$1,332','$28.39—$35.62']]
    body=' '.join(' '.join(v for v in r if v) for r in rows[2:] if r)
    if body!=text[text.index(public):text.index(' Source:')]:
        raise ValueError('Row or value changed')
    for r in rows[2:]:
        if len(r)==5 and any(v not in proxy for v in r[-1].split('—')):
            raise ValueError('Check proxy endpoints')
    if not all(v in proxy for v in ['8.6% to 10.6%', '0.902 exchange ratio','$27.25','$2.75']):
        raise ValueError('Review assumptions')
    rows[-1][0]=dcf+' Range ⁽²⁾'
    cells=[]
    for j,r in enumerate(rows):
        parts=r[:2]
        for v in r[2:]:
            parts.extend([v.split('—')[0],'-',v.split('—')[1]] if v and j>=2 else ['',v,''])
        cells.append(parts+['']*(11-len(parts)))
    (OUT/'packet.json').write_text(json.dumps(book,indent=2))
    return BOOK/page['image'],dict(title=text.split(' Financial $')[0],cells=cells,
        foot=text[text.index('Source:'):text.index(' Strictly confidential')].replace('—',' – '),
        book=URL,proxy=json.loads((BOOK.parent/'proxy.json').read_text())['url'])


BUILDER=r"""
import fs from 'node:fs/promises';
import {Presentation,PresentationFile} from '@oai/artifact-tool';
const [skill,python,work]=process.argv.slice(2);
process.env.RUNTIME_NODE_MODULES=work+'/node_modules';
const {finalizePresentation,makeSpeakerNotesParagraphs}=await import(skill+'/container_tools/artifact_tool_utils.mjs');
const src=JSON.parse(await fs.readFile('source.json','utf8'));
const face='Carlito', light='DejaVu Sans Light';
const fontPolicy={basis:'user_request',families:[face,light],requestQuote:'Match Macquarie type and title weight, subtle sizes, table color, exact header contrast.'};
const px=v=>v*4/3;
const pos=(x,y,w,h)=>({left:px(x),top:px(y),width:px(w),height:px(h)});
const deck=Presentation.create({slideSize:{width:px(880),height:px(680)}});
const page=deck.slides.add();
const blank={style:'solid',width:0,fill:'none'};
const zero={top:0,bottom:0,left:0,right:0};
function box(name,text,position,size,typeface=face){
 const b=page.shapes.add({name,geometry:'textbox',line:blank,fill:'none',position});
 b.text=text;
 b.text.style={typeface,fontSize:size+'pt',insets:zero,autoFit:'none',color:'#090909',verticalAlignment:'middle'};
}
box('Title',src.title,pos(48,66,785,52),27.5,light);
// Empty runs inherit a larger type size in Impress and expand all spacer rows.
const table=page.tables.add({rows:19,columns:11,...pos(48,170.5,774,304),
 columnWidths:[309,38,69,38,32,80,22,50,72,21,43].map(px),values:src.cells.map(row=>row.map(v=>v||"\u00a0"))});
table.styleOptions={headerRow:false,bandedRows:false,firstColumn:false};
const edge={style:'solid',width:px(.7),fill:'#000000'};
for(let r=0;r<19;r++){
 table.rows[r].height=px(16);
 for(let j=0;j<11;j++){
  const c=table.getCell(r,j),head=r<2,section=[2,8,12,16].includes(r),summary=[6,10,14,18].includes(r);
  c.fill=head?'#00406E':summary?'#C5ECFF':(r===17&&j===1?'#F5F5F5':'#FFFFFF');
  c.margins={...zero,left:j===0?px(1.5):0,right:head?0:px(({1:5,2:10,5:12,8:14,10:6})[j]||0)};
  c.borders={top:summary?edge:blank,bottom:summary?edge:blank,
   left:summary&&j===0?edge:blank,right:summary&&j===10?edge:blank};
  c.text.style={typeface:face,fontSize:'10pt',bold:section||summary||(head&&j!==0),
   italic:head&&j===0,underline:(section&&j===0)||(r===1&&[1,6,9].includes(j))?'sng':'none',
   alignment:j===0?'left':[1,2,5,8,10].includes(j)&&!head?'right':'center',verticalAlignment:'middle',color:head?'#FFFFFF':'#050505'};
 }
}
for(const j of [2,5,8]){
 table.merge({startRow:1,endRow:1,startColumn:j,endColumn:j+2});
 const c=table.getCell(1,j);
 c.value=src.cells[1][j+1];
 c.margins={...zero,left:px(j===2?38:30)};
 c.text.style={typeface:face,fontSize:'10pt',bold:true,color:'#FFFFFF',alignment:'center',underline:j===2?'none':'sng'};
}
box('Footnotes',src.foot,pos(48,607,770,40),7.5);
box('Classification','Strictly confidential | © Macquarie Group Limited',pos(48,644,560,15),11);
box('Filed page','7',pos(827,644,15,15),11);
page.speakerNotes.text=makeSpeakerNotesParagraphs({sources:[
 'Macquarie Capital, Golden Entertainment discussion materials, November 5, 2025, pp. 6–12. '+src.book,
 'Golden Entertainment proxy, opinion of Macquarie Capital. '+src.proxy]});
const candidatePath=work+'/draft.pptx';
await (await PresentationFile.exportPptx(deck)).save(candidatePath);
await fs.mkdir(work+'/validated');
await finalizePresentation({workspaceDir:work,candidatePath,finalPath:work+'/validated/Revised.pptx',
 pythonExecutable:python,requestedSlideCount:1,requiredNativeTableOwnerSlides:[1],requiredNativeChartOwnerSlides:[],
 integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',
 layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',
 layoutArgs:['--expected-slide-size-emu','11176000,8636000','--require-native-table-slide','1'],
 fontPolicy,verifyArtifactToolImport:true,receiptPath:work+'/checks.json'});
"""


def build():
    OUT.mkdir(parents=True,exist_ok=True)
    image,src=source()
    work=Path(tempfile.mkdtemp(dir=OUT,prefix='.build-'))
    (work/'node_modules').symlink_to(NODE/'node_modules',target_is_directory=True)
    (work/'source.json').write_text(json.dumps(src))
    (work/'build.mjs').write_text(BUILDER)
    node=NODE/'bin/node'
    subprocess.run([node,'--check','build.mjs'],cwd=work,check=True)
    subprocess.run([node,'build.mjs',SKILL,sys.executable,work],cwd=work,check=True)
    deck=work/'validated/Revised.pptx'
    subprocess.run(['soffice','-env:UserInstallation='+(work/'lo').as_uri(),'--headless',
                    '--convert-to','pdf','--outdir',work,deck],check=True)
    pdf=work/'Revised.pdf'
    text,=pdf_text(pdf)
    expected = [src['title'], *[s for row in src['cells'] for s in row], src['foot'],
                'Strictly confidential | © Macquarie Group Limited', '7']
    if ''.join(text.split()) != ''.join(''.join(expected).split()):
        raise ValueError('Rendered words differ from the source')
    with ZipFile(deck) as package:
        slide = ET.fromstring(package.read('ppt/slides/slide1.xml'))
    if len(slide.findall('.//{*}tr')) != 19 or slide.findall('.//{*}pic'):
        raise ValueError('Expected editable table with no background image')
    for name,jpg in [('Source',image),('Earlier',EARLIER)]:
        canvas=Canvas(str(OUT/(name+'.pdf')),pagesize=(880,680))
        canvas.drawImage(str(jpg),0,0,880,680,preserveAspectRatio=True)
        canvas.save()
    check_image(PdfReader(OUT/'Source.pdf').pages[0],{'image':digest(image)})
    for path in (pdf,deck):
        shutil.copyfile(path,OUT/path.name)


if __name__=='__main__':
    build()
