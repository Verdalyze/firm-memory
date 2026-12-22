"""AvidXchange p. 8. Standalone open-book chronology experiment, never used for blind scoring."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas

from scripts.exchange_guess import NODE, SKILL
from scripts.process_study import SOURCE, ROOT, OUT as ARCHIVE, packet
from scripts.reference_book import pdf_text
from scripts.studio_evidence import check_image
from scripts.studio_modern_review import sheet

OUT = ROOT/'corpus/research/exchange/process'
BOOK = 'https://www.sec.gov/Archives/edgar/data/1858257/000114036125022856/ny20049415x2_exc23.htm'
PROXY = 'https://www.sec.gov/Archives/edgar/data/1858257/000114036125031402/ny20049415x8_defm14a.htm'


def evidence():
    doc = packet()
    if doc != json.loads((ARCHIVE/'packet.json').read_text()):
        raise ValueError('Recheck transcriptions and original images')
    doc['targets'] = [8]
    ref = doc['pages'][7]
    if ref['sha256'] != '5aa20171d1ef658373091c7d293da3a1beb0e437e14b1169a6817ada8066c5a0':
        raise ValueError('Review printed page 8')
    # Printed page 7 conflicts with the dated submissions. Do not use its February marker.
    checks = {1:['May 5th, 2025'],3:['March 2025','4/17','Corpay'],
              7:['2/24/25','4/29/25'],8:['7/31/24','$10.75-$11.25','$12.00-$13.00','3/24',
              '$9.50-$10.00','4/17','4/28','5/6','5/7'],9:['TPG','Corpay']}
    for n,terms in checks.items():
        if any(term not in doc['pages'][n-1]['text'] for term in terms):
            raise ValueError(f'Check period or party on page {n}')
    (OUT/'packet.json').write_text(json.dumps(doc, indent=2))
    return ref, dict(title=ref['text'].split('.')[0],book=BOOK,proxy=PROXY,columns=[
        ['Heightened Inbound Activity After the Q2’24 Earnings Release','Q3/Q4 2024',[
            'AVDX reported Q2 results on July 31. Its share price fell from $12.72 on July 30 to a low of $7.44 in the second half of 2024.',
            'Several parties approached the Company during the second half about a potential investment or acquisition.']],
        ['Potential Buyers Invited to Review Data Room and Submit Proposals in First Round of Bidding','January 2025',[
            'The Company retained Barclays to advise alongside FT Partners before the formal sale process.',
            'The advisers invited prospective buyers to review the data room and submit bids by the end of January.',
            'Only two parties bid in the first round. REDACTED offered $10.75 to $11.25 per share. TPG offered $12.00 to $13.00.']],
        ['Cultivation of Additional Parties and Second Round of Bidding','February/March 2025',[
            'The advisers asked REDACTED and TPG to continue diligence and revise their bids.',
            'AVDX reported full-year results and initial 2025 guidance on February 26. Shares closed at $6.89 on March 12.',
            'Bloomberg reported a potential sale on March 13. AVDX closed at $8.68 on March 24.',
            'More parties approached the Company after the report.',
            'The first-round bidder identified as REDACTED withdrew.',
            'The advisers requested bids by March 24. A new bidder (REDACTED) offered $9.50 to $10.00 per share. TPG revised its bid to $10.00.']],
        ['Third and Fourth Round of Bid Submissions and Transaction Negotiation','April / May 2025',[
            'The advisers asked REDACTED and TPG to complete diligence, revise their bids and comment on the merger agreement by April 17.',
            'The Company continued talks with strategic buyers that had yet to bid.',
            'Only TPG submitted a proposal on April 17, at $10.00 per share.',
            'For the first time, TPG named Corpay as a potential minority investor in its written proposal.',
            'During the week of April 28, TPG reaffirmed its $10.00 bid and supplied transaction documents detailing its partnership with Corpay.',
            'As of May 5, the parties targeted signing on May 6 and an announcement after the market close on May 7.']]
    ])


BUILDER = r"""
import fs from 'node:fs/promises';
import {Presentation,PresentationFile} from '@oai/artifact-tool';
const [skill, python, work]=process.argv.slice(2);
process.env.RUNTIME_NODE_MODULES=work+'/node_modules';
const {finalizePresentation,makeSpeakerNotesParagraphs,makeNativeBulletParagraphs}=await import(skill+'/container_tools/artifact_tool_utils.mjs');
const src=JSON.parse(await fs.readFile('source.json','utf8'));
const face='Arial', fontPolicy={basis:'design',families:[face]};
const deck=Presentation.create({slideSize:{width:1280,height:720}});
const page=deck.slides.add();
const clear={style:'solid',width:0,fill:'none'};
const zero={top:0,left:0,bottom:0,right:0};
const pos=(left,top,width,height)=>({left,top,width,height});
function box(name,position,fill='none'){
  return page.shapes.add({name,geometry:'textbox',position,line:clear,fill});
}
function label(name,text,position,fontSize,color,bold=false){
  const b=box(name,position);
  b.text=text;
  b.text.style={typeface:face,fontSize,color,bold,insets:zero,autoFit:'none',verticalAlignment:'middle'};
}
label('Title',src.title,pos(36,22,1200,44),'18pt','#101010',true);
page.shapes.add({name:'Title rule',geometry:'rect',position:pos(36,65,375,4),line:clear,fill:'#C9C9C9'});
const table=page.tables.add({rows:2,columns:4,...pos(36,79,1208,90),
  values:[0,1].map(r=>src.columns.map(c=>c[r]))});
table.styleOptions={bandedRows:false,headerRow:false,firstColumn:false};
const white={style:'solid',width:2,fill:'#FFFFFF'};
for(let i=0;i<4;i++){
  for(let j=0;j<2;j++){
    table.rows[j].height=j?27:63;
    const c=table.getCell(j,i);
    c.fill=j?'#CBD1DD':'#064C93';
    c.margins={...zero,left:5,right:5};
    c.borders={top:white,bottom:white,left:white,right:white};
    c.text.style={typeface:face,fontSize:'11.5pt',bold:true,alignment:'center',
                  color:j?'#111111':'#FFFFFF',verticalAlignment:'middle'};
  }
  if(i)page.shapes.add({name:'Period rule '+i,geometry:'rect',position:pos(35+302*i,170,2,488),fill:'#D8D8D8',line:clear});
  const b=box('Events '+(i+1),pos(43+302*i,176,289,492));
  const items=makeNativeBulletParagraphs(src.columns[i][2],{marginLeftPoints:15,hangingPoints:15,spaceAfterPoints:5});
  for(const p of items)p.paragraphStyle={bulletCharacter:'▪',bulletSizePercent:95000};
  b.text=items;
  b.text.style={typeface:face,fontSize:'12.5pt',color:'#111111',insets:zero,wrap:'square',autoFit:'none'};
}
label('Filed page','8',pos(1237,673,25,19),'9pt','#064C93');
page.speakerNotes.text=makeSpeakerNotesParagraphs({
 cues:['The two rounds each attracted two bidders. A new bidder replaced the first-round withdrawal.',
       'March 24 was the deadline. The proxy records one submission on March 24 and TPG’s revision on March 25. Page 7 instead marks February 24.',
       'The April 29 joint proposal confirmed the price. The dates in the last bullet preserve page 8 targets. The proxy later recorded the announcement after market close on May 6.'],
 sources:['AvidXchange, May 5, 2025 process overview, pp. 3, 7–9. '+src.book,
          'AvidXchange definitive proxy, Background of the Merger. '+src.proxy]});
const candidatePath=work+'/draft.pptx';
await (await PresentationFile.exportPptx(deck)).save(candidatePath);
await fs.mkdir(work+'/validated');
await finalizePresentation({workspaceDir:work,candidatePath,finalPath:work+'/validated/Revised.pptx',
  pythonExecutable:python,requestedSlideCount:1,requiredNativeTableOwnerSlides:[1],requiredNativeChartOwnerSlides:[],
  integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',
  layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--require-native-table-slide','1'],
  fontPolicy,verifyArtifactToolImport:true,receiptPath:work+'/checks.json'});
"""


def build():
    OUT.mkdir(parents=True,exist_ok=True)
    ref,src = evidence()
    work = Path(tempfile.mkdtemp(dir=OUT,prefix='.build-'))
    (work/'node_modules').symlink_to(NODE/'node_modules',target_is_directory=True)
    (work/'source.json').write_text(json.dumps(src))
    (work/'build.mjs').write_text(BUILDER)
    node = NODE/'bin/node'
    subprocess.run([node,'--check','build.mjs'],cwd=work,check=True)
    subprocess.run([node,'build.mjs',SKILL,sys.executable,work],cwd=work,check=True)
    deck = work/'validated/Revised.pptx'
    with ZipFile(deck) as z:
        slide=ET.fromstring(z.read('ppt/slides/slide1.xml'))
        assert not slide.findall('.//{*}pic')
        assert len(slide.findall('.//{*}tbl//{*}tc'))==8
        assert len(slide.findall('.//{*}buChar'))==17
        assert b'March 25' in z.read('ppt/notesSlides/notesSlide1.xml')
    subprocess.run(['soffice','-env:UserInstallation='+(work/'lo').as_uri(),'--headless',
                    '--convert-to','pdf','--outdir',work,deck],check=True)
    pdf = work/'Revised.pdf'
    text, = pdf_text(pdf)
    for heading,dates,items in src['columns']:
        for term in [heading,dates,*items]:
            if ''.join(term.split()) not in ''.join(text.split()):
                raise ValueError(term)
    image = SOURCE/ref['image']
    canvas = Canvas(str(OUT/'Source.pdf'), pagesize=(700,394))
    canvas.drawImage(str(image),0,0,700,394)
    canvas.save()
    compare=PdfWriter()
    compare.add_page(sheet('AvidXchange   /   May 5, 2025','Filed page 8','Revised exhibit',image,pdf,
                           'March 24 was the bid deadline. The proxy records submissions on March 24 and 25. The final column preserves the signing and announcement targets as of May 5.'))
    compare.write(OUT/'Comparison.pdf')
    for name in ('Source','Comparison'):
        check_image(PdfReader(OUT/(name+'.pdf')).pages[0],{'image':ref['sha256']})
    for path in (pdf,deck):
        shutil.copyfile(path,OUT/path.name)


if __name__ == '__main__':
    build()
