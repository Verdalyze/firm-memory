"""Open-reference transfer of Project Mango's four-panel forecast."""
from hashlib import sha256
from io import BytesIO
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

BOOK = Path('corpus/edgar/0001104659-26-063825/tm2611054d2_ex99-c3')
OUT = Path('corpus/research/exchange/business').resolve()
NODE = Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
SKILL = next((Path.home()/'.codex/plugins/cache/openai-primary-runtime/presentations').glob('*/skills/presentations'))


def validate(years, panels):
    if len(panels) != 4 or not years or years != sorted(set(years)):
        raise ValueError('Expected four panels with distinct ascending years')
    for panel in panels:
        for key in ('amounts','rates'):
            rows = panel[key]
            if len(rows) != 2 or any(len(row) != len(years) for row in rows):
                raise ValueError('Missing value or series')
            if any(not math.isfinite(v) or (key == 'amounts' and v < 0) for row in rows for v in row):
                raise ValueError('Invalid forecast')


def extract(text):
    if 'Conversion calculated on EBITDA (post-IFRS, pre-SBC)' not in text:
        raise ValueError('Check conversion denominator')
    labels = re.findall(r'^(?:20\d\dE ?)+$', text, re.M)
    if len(labels) != 4 or len(set(labels)) != 1:
        raise ValueError('Check date alignment')
    years = labels[0].split()
    rows = re.findall(r'^(Mgmt|Consensus) (.+)$',text,re.M)
    if [k for k,_ in rows] != ['Mgmt','Consensus']*4:
        raise ValueError('Check series order')
    rates = [[float(s.removesuffix('%')) for s in v.split() if s.endswith('%')] for _,v in rows]
    values = [float(v) for v in re.findall(r'\$(\d+\.\d)\b',text)]
    n = len(years)
    if len(values) != 8*n:
        raise ValueError('Incomplete amount rows')
    # Filed text serializes the chart and rate blocks in different orders.
    panels = [dict(amounts=[values[i*n:(i+1)*n] for i in (2*a,2*a+1)],rates=rates[2*b:2*b+2])
              for a,b in [(3,0),(0,1),(2,3),(1,2)]]
    validate(years,panels)
    return years,panels


def source():
    packet = json.loads(Path('corpus/research/studio/ihs/packet.json').read_text())
    pages = packet['pages']
    for item in [packet,*pages]:
        if sha256((BOOK/item.get('image','exhibit.htm')).read_bytes()).hexdigest() != item['sha256']:
            raise ValueError('Verify bank source')
    text = pages[3]['text']
    years,panels = extract(text)
    audit = json.loads((OUT/'audit.json').read_text())
    if {key:[p[key] for p in panels] for key in ('amounts','rates')} != audit:
        raise ValueError('Disagreement with visual ledger')
    lines = pages[6]['text'].splitlines()
    for panel, prefix in zip(panels,['Revenue $','EBITDA (post-IFRS) $','EBITDA (pre-IFRS) $','UFCF $']):
        row, = [l for l in lines if l.startswith(prefix)]
        mm = [int(v.replace(',','')) for v in re.findall(r'\$([0-9,]+)',row)][-7:-1]
        if [round(v/1000,1) for v in mm] != panel['amounts'][0]:
            raise ValueError('Check printed p.6 management data')
    return dict(years=years, panels=panels, title=text.splitlines()[1], subtitle=text.splitlines()[2],
                notes=text.splitlines()[7:9]), BOOK/pages[0]['image'], BOOK/pages[3]['image']


BUILD = r"""
import fs from 'node:fs/promises'
import {Presentation,PresentationFile} from '@oai/artifact-tool'
const [skill,python] = process.argv.slice(2)
process.env.RUNTIME_NODE_MODULES=process.cwd()+'/node_modules'
const {makeSpeakerNotesParagraphs,finalizePresentation}=await import(skill+'/container_tools/artifact_tool_utils.mjs')
const {years,panels,title,subtitle,notes,revised}=JSON.parse(await fs.readFile('input.json'))
const deck=Presentation.create({slideSize:{width:1333,height:749}})
const s=deck.slides.add(), font='Arial', ink='#2B3035', green='#35815A', gray='#7F7F7F'
const none={style:'solid',width:0,fill:'none'}, zero={left:0,right:0,top:0,bottom:0}
const pos=(left,top,width,height)=>({left,top,width,height})
const line=(fill,width=1)=>({style:'solid',fill,width})
const rect=(x,y,w,h,fill)=>s.shapes.add({name:'Rule',geometry:'rect',position:pos(x,y,w,h),fill,line:none})
function label(name,value,x,y,w,h,size,color=ink,bold=false,italic=false,alignment='left'){
  const t=s.shapes.add({name,geometry:'textbox',position:pos(x,y,w,h),fill:'none',line:none})
  t.text=value
  t.text.style={typeface:font,fontSize:size+'pt',color,bold,italic,alignment,verticalAlignment:'middle',
                wrap:'none',autoFit:'none',insets:zero}
  return t
}
rect(63,45,190,4,'#886444')
label('Classification','C O N F I D E N T I A L',1119,revised?37:36,150,16,6,ink,false,false,'right')
label('Title',title,63,revised?58:59,1100,42,revised?24.5:24)
label('Subtitle',subtitle,63,101,805,24,12,'#825F3B',false,true)
const tag=label('Scope','For reference only',1120,revised?99:98,159,18,7,'#991717',true,true,'center')
tag.line={style:'dashed',fill:'#991717',width:1}
const names=['Management estimates','Street consensus']
for(const [i,x] of [946,1143].entries()){
  rect(x,122,19,revised?9.5:10,i?gray:green)
  label('Series',names[i],x+(revised?31:30),revised?119:118,150,19,8,ink,false,true)
}
const titles=['REVENUE','EBITDA (POST-IFRS, PRE-SBC)','EBITDAAL (PRE-IFRS, PRE-SBC)',revised?'UNLEVERED FREE CASH FLOW':'UNLEVERED FREE CASH FLOW¹˒²']
for(const [i,p] of panels.entries()){
  const x=i%2?687:63,y=i<2?0:265
  label('Panel heading',titles[i],x,y+160+(revised?(i===3?2:1):0),revised&&i===3?228:580,22,revised?11:11.5,ink,true)
  if(revised&&i===3) label('Note references','1,2',x+228,y+163,22,12,7,ink,true)
  rect(x,y+182,583,1,'#B5B5B5')
  const style={typeface:font,fontSize:12,color:ink}
  const width = revised?518:566
  const chart=s.charts.add('bar',{position:pos(x+(revised?(i===0?64.5:62.5):10),y+185,width,revised?(i===3?151:150):149),
    categories:years,hasLegend:false,
    series:p.amounts.map((values,j)=>({name:names[j]+' ($bn)',categories:years,values,
      fill:j?gray:green,line:none})),
    barOptions:{direction:'column',grouping:'clustered',overlap:revised?-27:0,gapWidth:revised?150:80},
    chartLine:none,plotAreaLine:none,chartFill:'none',plotAreaFill:'none',
    xAxis:{textStyle:style,tickLabelPosition:'low',line:line('#101010',revised?2:1.5)},
    yAxis:{min:0,max:(revised?[2.63,1.58,1.47,.74]:[2.6,1.65,1.48,.74])[i],tickLabelPosition:'none',line:none,majorGridlines:null,minorGridlines:null},
    dataLabels:{showValue:true,position:'outEnd',numberFormatCode:'"$"0.0',numberFormatSourceLinked:false,textStyle:style}})
  const values=[[['% growth','% margin','% margin','% convers.'][i],...years.map(()=>revised?'\u00a0':'')],
    ...p.rates.map((v,j)=>[j?'Consensus':'Mgmt',...v.map(z=>z.toFixed(1)+'%')])]
  const table=s.tables.add({rows:3,columns:years.length+1,...pos(x,y+(revised?(i===3?337:335.5):336),583,51),
    columnWidths:[71,...years.map(()=>512/years.length)],values})
  table.styleOptions={headerRow:false,bandedRows:false,firstColumn:false}
  table.cells.block({row:0,column:0,rowCount:3,columnCount:years.length+1}).assign({margins:zero,anchor:'center',fill:'#FFFFFF'})
  for(let j=0;j<3;j++){
    table.rows[j].height=17
    for(let k=0;k<=years.length;k++){
      const c=table.getCell(j,k)
      c.borders={left:none,right:none,top:none,bottom:j===1?none:line('#BDBDBD',.8)}
      if(revised)c.margins={...zero,left:k?0:4}
      c.text.style={typeface:font,fontSize:revised?'8.5pt':'9pt',color:j===1?green:ink,bold:true,italic:true,
        alignment:k?'center':'left',verticalAlignment:'middle',wrap:'none',insets:zero}
    }
  }
}
rect(0,705,1333,44,'#F5F6F8')
s.images.add({blob:await fs.readFile('logo.png'),contentType:'image/png',alt:'J.P. Morgan',position:pos(62,717,75,18)})
label('Source',(revised?notes.join('\n').replace('; 1 ','; ¹ ').replace('; 2 ','; ² '):notes.join('\n')),142,705,1112,30,revised?7:7.5)
label('Printed page','3',revised?1264:1260,716,16,18,7)
s.speakerNotes.text=makeSpeakerNotesParagraphs({sources:[
  'J.P. Morgan, Project Mango, February 16, 2026, printed pages 3 and 6. https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3.htm',
  'Amounts use the rounded $bn labels on page 3. Rates are separate, as printed. The broker and management cash flow definitions differ.'
]})
await (await PresentationFile.exportPptx(deck)).save('raw.pptx')
const {execFileSync}=await import('node:child_process')
execFileSync(python,['-B',process.argv[4],'workbooks'])
const here=process.cwd()
await finalizePresentation({workspaceDir:here,candidatePath:here+'/draft.pptx',finalPath:here+'/delivery/chart.pptx',
  pythonExecutable:python,requestedSlideCount:1,fontPolicy:{basis:'design',families:[font]},
  requiredNativeChartOwnerSlides:[1],requiredNativeTableOwnerSlides:[1],
  integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',
  layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',
  layoutArgs:['--expected-slide-size-emu',[1333*9525,749*9525].join(','),'--require-native-table-slide','1'],
  verifyArtifactToolImport:true,receiptPath:here+'/validation.json'})
"""


def workbooks():
    import openpyxl
    from openpyxl.styles import Font
    with ZipFile('raw.pptx') as src, ZipFile('draft.pptx','w',ZIP_DEFLATED) as dst:
        for f in src.namelist():
            data = src.read(f)
            if f.endswith('.xlsx'):
                book = openpyxl.load_workbook(BytesIO(data))
                ws = book.active
                for col in range(1,ws.max_column+1,2):
                    ws.cell(1,col,'Fiscal year')
                ws['A10'] = 'Source: J.P. Morgan, Project Mango, February 16, 2026, p. 3 ($bn).'
                for row in ws.rows:
                    for cell in row:
                        cell.font = Font(name='Arial',size=11)
                        if cell.row == 1:
                            ws.column_dimensions[cell.column_letter].width = 35
                buf = BytesIO()
                book.save(buf)
                data = buf.getvalue()
            dst.writestr(f,data)


def build(name):
    from reportlab.pdfgen.canvas import Canvas
    from scripts.ihs_geometry import compare
    from scripts.native_consistency import inspect, Presentation
    data,cover,ref = source()
    if name == 'Earlier':
        canvas = Canvas(str(OUT/'Source.pdf'),pagesize=(1333*.75,749*.75))
        canvas.drawImage(str(ref),0,0,1333*.75,749*.75)
        canvas.save()
    if name == 'Short':
        data['years'] = data['years'][:3]
        for p in data['panels']:
            for key in p:
                p[key] = [row[:3] for row in p[key]]
        validate(data['years'],data['panels'])
    work = Path(tempfile.mkdtemp(dir=OUT))
    print(work,flush=True)
    (work/'node_modules').symlink_to(NODE/'node_modules')
    (work/'delivery').mkdir()
    (work/'input.json').write_text(json.dumps(dict(data,revised=name!='Earlier')))
    (work/'build.mjs').write_text(BUILD)
    subprocess.run(['sips','-c','37','152','--cropOffset','40','60','-s','format','png',cover,'--out',work/'logo.png'],check=True)
    node = NODE/'bin/node'
    subprocess.run([node,'--check','build.mjs'],cwd=work,check=True)
    subprocess.run([node,'build.mjs',SKILL,sys.executable,Path(__file__).resolve()],cwd=work,check=True)
    base = OUT/name
    shutil.copyfile(work/'delivery/chart.pptx',base.with_suffix('.pptx'))
    deck = Presentation(base.with_suffix('.pptx'))
    issues = inspect(deck)
    if issues:
        raise ValueError(issues)
    charts = [s.chart for s in deck.slides[0].shapes if s.has_chart]
    tables = [s.table for s in deck.slides[0].shapes if s.has_table]
    for chart,table,panel in zip(charts,tables,data['panels'],strict=True):
        if [list(s.values) for s in chart.series] != panel['amounts']:
            raise ValueError('Check embedded chart amounts')
        if [c.label for c in chart.plots[0].categories] != data['years']:
            raise ValueError('Check chart year order')
        for row,values in enumerate(panel['rates'],1):
            if [c.text for c in table.rows[row].cells][1:] != [f'{v:.1f}%' for v in values]:
                raise ValueError('Check table rates')
    env = os.environ.copy()
    if Path('/opt/homebrew/etc/fonts/fonts.conf').exists():
        env['FONTCONFIG_FILE'] = '/opt/homebrew/etc/fonts/fonts.conf'
    subprocess.run(['soffice','-env:UserInstallation='+work.as_uri()+'/office','--headless','--convert-to','pdf','--outdir',OUT,base.with_suffix('.pptx')],env=env,check=True)
    subprocess.run(['pdftoppm','-scale-to','1333','-singlefile','-png',base.with_suffix('.pdf'),base],check=True)
    if name != 'Short':
        result = compare(ref,base.with_suffix('.png'))
        base.with_suffix('.json').write_text(json.dumps(result,indent=2))
        print(name,result['bars'],result['mae'],flush=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['workbooks']:
        workbooks()
    else:
        for variant in sys.argv[1:] or ['Earlier','Revised','Short']:
            build(variant)
