"""Offline Centerview Project Titan p5 reconstruction. Run as python -m scripts.axis_surgery."""
from pathlib import Path
from io import BytesIO
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile
from xml.etree import ElementTree as ET

from openpyxl import load_workbook
from openpyxl.styles import Font
from PIL import Image
from reportlab.pdfgen.canvas import Canvas

from scripts.exchange_bowhead import NODE, SKILL
from scripts.reference_book import prepare, pdf_text

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / 'corpus/edgar/0001104659-26-134396/tm2630555d2_ex16-cxxvi'
OUT = ROOT / 'corpus/research/axis-v2/surgery'
EARLIER = ROOT / 'corpus/research/exchange/axis/126-Original.png'
URL = 'https://www.sec.gov/Archives/edgar/data/1638833/000110465926134396/tm2630555d2_ex16-cxxvi.htm'
RANGES = [[10.90,17.60],[15,24.40],[13.20,22.20],[18.90,22.10],[11.49,22.94],[14,24]]


def packet():
    data = prepare(BOOK/'exhibit.htm', [6])
    pages = data['pages']
    if (len(pages) != 18 or data['sha256'] != 'a0667b28db2720b4c1ec9cd83b3f2f92c4fa34f662d6c63954e6baf9a5b8a7c8'
            or pages[0]['sha256'] != '0311e6d5561c9c5290a3436302927fd1ea58b6e2210c449e5e0075b1ae18dc12'
            or pages[5]['sha256'] != '11549c81be3111af1b7629bfb71d95b68d8529fab781fd359b91a35012a0fa37'):
        raise ValueError('Recheck book and source mapping')
    rows = pages[5]['text'].splitlines()
    if [[float(rows[j-i][1:]) for j in (42,48)] for i in range(6)] != RANGES:
        raise ValueError('Recheck price pairing')
    for page, value in [(3,'$25.00 per share in cash'), (15,'$2,566'), (18,'$15.75')]:
        if value not in pages[page-1]['text']:
            raise ValueError(value)
    return dict(**data,url=URL,ranges=RANGES)


def chart_data(work):
    """Style the auto-created Excel backing sheet and include source outside the plotted rows."""
    with ZipFile(work/'draft.pptx') as source, ZipFile(work/'candidate.pptx','w') as target:
        for info in source.infolist():
            payload = source.read(info)
            if info.filename.endswith('.xlsx'):
                wb = load_workbook(BytesIO(payload))
                sheet = wb.active
                sheet['A1'] = sheet['C1'] = 'Methodology'
                sheet['A9'] = 'Source: Centerview Partners, Project Titan, November 8, 2026, p. 5. ' + URL
                sheet['A10'] = 'High price equals low price plus range width. All amounts in USD per share.'
                for column, width in zip('ABCD', [50,24,50,32]):
                    sheet.column_dimensions[column].width = width
                for row in sheet:
                    for cell in row:
                        cell.font = Font(name='Gill Sans', size=12, bold=cell.row==1)
                        if cell.data_type == 'n' and cell.value is not None:
                            cell.number_format = '"$"0.00'
                buf = BytesIO()
                wb.save(buf)
                payload = buf.getvalue()
            target.writestr(info,payload)


BUILD = r"""
import fs from 'node:fs/promises';
import {Presentation,PresentationFile} from '@oai/artifact-tool';
const [out,skill,python] = process.argv.slice(2);
process.env.RUNTIME_NODE_MODULES=process.cwd()+"/node_modules";
const {makeSpeakerNotesParagraphs,finalizePresentation}=await import(skill+"/container_tools/artifact_tool_utils.mjs");
const {pages,url,ranges}=JSON.parse(await fs.readFile(out+"/packet.json","utf8"));
const t=pages[5].text.split("\n").map(x=>x.trim());
const family="Gill Sans";
const deck=Presentation.create({slideSize:{width:999,height:750}});
const slide=deck.slides.add();
const bounds=(left,top,width,height)=>({left,top,width,height});
const line=(fill,width=1,style="solid")=>({fill,width,style});
const none=line("none",0);
const zero={left:0,right:0,top:0,bottom:0};
const base={typeface:family,verticalAlignment:"middle",color:"#000000",alignment:"center",autoFit:"none",wrap:"none",insets:zero};
const emph={bold:true,italic:true};
function box(name,position,fill="none",edge=none,geometry="rect"){
    return slide.shapes.add({name,position,geometry,fill,line:edge});
}
function label(name,str,x,y,w,h,fontSize,options={}){
    const s=box(name,bounds(x,y-h/2,w,h),"none",none,"textbox");
    s.text=str;
    s.text.style={...base,fontSize,...options};
}
label("Confidentiality",t[1],350,8,300,16,"9.5pt",{...emph,color:"#BFBFBF"});
label("Title",t[49],67,68.2,840,39,"25.5pt",{alignment:"left",characterSpacing:10});
box("Title rule",bounds(67,91,882,1),"#19539B");
for (const [name,x,w] of [["Methodology",67,198],["Metric",277,115],["Assumptions",398,172],["Implied Per Share Price",576,374]]){
    label("Column "+name,name,x-2,111.5,w,19,"10.5pt",emph);
    box("Rule "+name,bounds(x,123,w,.85),"#335EBC");
}
const grey="#606060", orange="#ED7000";
for (const [x,top,bottom,color] of [[658,t[61],t[62],grey],[867,t[66],t[67],orange]]){
    label("Reference basis",top,x-86,130,172,12,"7.5pt",{...emph,color});
    label("Reference value",bottom,x-86,143.5,172,12,"7.5pt",{...emph,color});
}
const fill=["#D6E1FF","#FFF4CC","#CFEFE0","#F2F2F2","#F2F2F2","#F2F2F2"];
const stroke=["#3862DD","#EDC000","#329465","#808080","#808080","#808080"];
const row=(i)=>187.6+84*i;
const labels=[[29,30],[31],[32],[33,34],[35,36],[27,28]];
const metrics=[[3,4,5],[7,8,9],[11,12],[15,16],[18,19,20],[23,24]];
const assumptions=[[6],[10],[13,14],[17],[21,22],[25,26]];
const words=ids=>ids.map(k=>t[k]).join("\n");
for (let i=0;i<6;i++){
    const y=row(i);
    const values=[[words(labels[i]),words(metrics[i]),words(assumptions[i])]];
    const table=slide.tables.add({rows:1,columns:3,...bounds(68,y-36.5+.4*i,502,72),columnWidths:[196.5,134,171.5],values});
    table.styleOptions={headerRow:false,bandedRows:false,firstColumn:false};
    table.rows[0].height=72;
    for(let j=0;j<3;j++){
        const c=table.getCell(0,j);
        c.margins={...zero,bottom:3+.8*i,right:j===2?5:0}; c.anchor="center";
        c.fill=j?"#FFFFFF":fill[i];
        const e=line(j?"#FFFFFF":stroke[i],j ? .25 : 1);
        c.borders={left:j===1?line(stroke[i]):e,right:e,top:e,bottom:e};
        c.text.style={...base,bold:j===0,italic:true,fontSize:j?"9.5pt":"8.5pt",lineSpacing:j?1.25:1.35};
    }
    if(i<5) box("Separator "+i,bounds(68,y+41.5+.35*i,882,.1),"none",line("#787878",.85,"dotted"),"line");
}
for (const [i,x,y] of [[59,219,190],[60,253,265],[68,248,349],[71,357,445],[69,221,527],[70,224,612]]){
    label("Note "+t[i],t[i],x,y,11,10,"5.5pt",emph);
}
// Use one affine scale for endpoints and both price markers.
const price=v=>425+18*v;
for (const [v,color] of [[15.75,grey],[25,orange]]){
    for(let y=152;y<=635;y+=19.3){
        if(v===25 && [1,2,4,5].some(i=>Math.abs(y+5.5-row(i))<13))continue;
        box("Price marker "+v,bounds(price(v)-1.4,y,2.8,11),color);
    }
}
const order=[5,4,3,2,1,0];
const categories=order.map(i=>words(labels[i]).replaceAll("\n"," "));
const axis={visible:false,majorGridlines:null,minorGridlines:null,tickLabelPosition:"none",line:none};
slide.charts.add("bar",{
    position:bounds(562,135,357,525),categories,hasLegend:false,chartFill:"none",chartLine:none,plotAreaFill:"none",plotAreaLine:none,
    barOptions:{direction:"bar",grouping:"stacked",gapWidth:150,overlap:100,varyColors:false},
    series:[
        {name:"Low (USD per share)",categories,values:order.map(i=>ranges[i][0]),fill:"none",line:none},
        {name:"Range width (USD per share)",categories,values:order.map(i=>+(ranges[i][1]-ranges[i][0]).toFixed(2)),
         points:order.map((i,idx)=>({idx,fill:fill[i],line:line(stroke[i])}))}
    ],
    xAxis:axis,yAxis:{...axis,min:8,max:27}
});
for(let i=0;i<6;i++){
    const [lo,hi]=ranges[i];
    label("Low "+i,t[42-i],price(lo)-51,row(i),43,16,"8.5pt",{alignment:"right",bold:true});
    label("High "+i,t[48-i],price(hi)+8,row(i),43,16,"8.5pt",{alignment:"left",bold:true});
}
const comment=box("Tax asset treatment",bounds(915,327,62,59),"none",line(stroke[2]),"roundRect");
comment.text=words([63,64,65]);
comment.text.style={...base,fontSize:12,italic:true};
for(let n=50;n<=58;n++){
    const y=650.5+(n-50)*11.7, cut=n===55?-1:t[n].indexOf(" ");
    if(cut>0)label("Source marker",t[n].slice(0,cut),68,y,36,11,"7.5pt",{alignment:"left"});
    label("Footnote "+n,t[n].slice(cut+1),105,y,n<56?855:635,11,"7.5pt",{alignment:"left"});
}
slide.images.add({blob:await fs.readFile(out+"/centerview.png"),contentType:"image/png",position:bounds(754,706,156,28)});
label("Page",t[0],955,720,18,12,"7.5pt");
const source="Centerview Partners, Project Titan, November 8, 2026, p. 5. "+url;
slide.speakerNotes.text=makeSpeakerNotesParagraphs({sources:[source,"Cover logo from the same public exhibit. High endpoints equal low plus range width in dollars per share."]});
const candidatePath=process.cwd()+"/draft.pptx";
await (await PresentationFile.exportPptx(deck)).save(candidatePath);
await new Promise((resolve,reject)=>import("node:child_process").then(({execFile})=>
    execFile(python,["-c","from pathlib import Path; from scripts.axis_surgery import chart_data; chart_data(Path.cwd())"],
      {env:{...process.env,PYTHONPATH:process.argv[5]}},err=>err?reject(err):resolve())));
await finalizePresentation({workspaceDir:out,candidatePath:process.cwd()+"/candidate.pptx",finalPath:process.cwd()+"/delivery/Revised.pptx",
 pythonExecutable:python,requestedSlideCount:1,fontPolicy:{basis:"design",families:[family]},
 requiredNativeTableOwnerSlides:[1],requiredNativeChartOwnerSlides:[1],
 integrityValidatorPath:skill+"/container_tools/inspect_presentation_package_integrity.py",
 layoutValidatorPath:skill+"/container_tools/inspect_presentation_layout_geometry.py",
 layoutArgs:["--expected-slide-size-emu","9515475,7143750","--require-native-table-slide","1"],
 verifyArtifactToolImport:true,receiptPath:process.cwd()+"/validation.json"});
"""


def verify(path):
    pdf = path.with_suffix('.pdf')
    fonts = subprocess.check_output(['pdffonts',pdf],text=True).splitlines()[2:]
    names = {row.split()[0].split('+')[-1] for row in fonts}
    if names != {'GillSans', 'GillSans-Italic', 'GillSans-Bold', 'GillSans-BoldItalic'} or any(
            'yes yes yes' not in row for row in fonts):
        raise ValueError(f'Check local font configuration: {names}')
    with ZipFile(path) as package:
        slide = ET.fromstring(package.read('ppt/slides/slide1.xml'))
        if len(slide.findall('.//{*}tbl')) != 6 or len(slide.findall('.//{*}pic')) != 1:
            raise ValueError('Expected six editable rows and one logo')
        chart, = [n for n in package.namelist() if n.endswith('/chart1.xml')]
        series = ET.fromstring(package.read(chart)).findall('.//{*}ser')
        values = [[float(x.text) for x in item.findall('.//{*}val//{*}pt/{*}v')] for item in series]
        sheet, = [n for n in package.namelist() if n.endswith('.xlsx')]
        rows = list(load_workbook(BytesIO(package.read(sheet))).active.values)
        expected = [[low, round(high-low,2)] for low,high in reversed(RANGES)]
        if ([list(col) for col in zip(*values)] != expected or
                [[r[1],r[3]] for r in rows[1:7]] != expected or URL not in rows[8][0]):
            raise ValueError('Workbook or chart mismatch')
    text, = pdf_text(pdf)
    source = packet()['pages'][5]['text']
    def money(s):
        return sorted(re.findall(r'[$][0-9]+(?:,[0-9]+)*(?:[.][0-9]+)?',s))
    if money(text) != money(source):
        raise ValueError(money(text))
    for line in source.splitlines()[49:59]:
        if ''.join(line.split()) not in ''.join(text.split()):
            raise ValueError(line)


def build():
    OUT.mkdir(parents=True,exist_ok=True)
    data=packet()
    (OUT/'packet.json').write_text(json.dumps(data,indent=2))
    cover,image=[BOOK/data['pages'][i]['image'] for i in (0,5)]
    for name,path in [('Source',image),('Earlier',EARLIER)]:
        with Image.open(path) as im:
            w,h=im.size
        canvas=Canvas(str(OUT/f'{name}.pdf'),pagesize=(749.25,749.25*h/w))
        canvas.drawImage(str(path),0,0,749.25,749.25*h/w)
        canvas.save()
    subprocess.run(['sips','-c','44','246','--cropOffset','68','719','-s','format','png',
                    cover,'--out',OUT/'centerview.png'],check=True)
    work=Path(tempfile.mkdtemp(dir=OUT))
    (work/'node_modules').symlink_to(NODE/'node_modules')
    (work/'delivery').mkdir()
    (work/'build.mjs').write_text(BUILD)
    node=NODE/'bin/node'
    subprocess.run([node,'--check','build.mjs'],cwd=work,check=True)
    subprocess.run([node,'build.mjs',OUT,SKILL,sys.executable,ROOT],cwd=work,check=True)
    path=work/'delivery/Revised.pptx'
    subprocess.run(['soffice',f'-env:UserInstallation={work.as_uri()}/office','--headless',
                    '--convert-to','pdf','--outdir',path.parent,path],check=True,
                   env={**os.environ,'FONTCONFIG_FILE':'/opt/homebrew/etc/fonts/fonts.conf'})
    verify(path)
    for f in (path,path.with_suffix('.pdf')):
        shutil.copyfile(f,OUT/f.name)
    subprocess.run(['pdftoppm','-scale-to','999','-singlefile','-png',OUT/'Revised.pdf',OUT/'view'],check=True)


if __name__=='__main__':
    build()
