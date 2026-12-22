import fs from 'node:fs/promises'
import path from 'node:path'
import {PresentationFile} from '@oai/artifact-tool'
export async function save({pres,tools,finalizePresentation,font,sources,tables,charts,height}){
await (await PresentationFile.exportPptx(pres)).save('draft.pptx')
await fs.writeFile('sources.json',JSON.stringify(sources))
if(process.env.FINAL){
 const {execFileSync}=await import('node:child_process')
 const python=process.env.RUNTIME_PYTHON
 execFileSync(python,['-c',`
from zipfile import ZipFile, ZIP_DEFLATED
import openpyxl,json,io
from openpyxl.styles import Font
sources=iter(json.load(open('sources.json')))
with ZipFile('draft.pptx') as src,ZipFile('candidate.pptx','w',ZIP_DEFLATED) as dest:
 for part in src.namelist():
  data=src.read(part)
  if part.endswith('.xml') and b'<c:doughnutChart>' in data:
   data=data.replace(b'<c:doughnutChart><c:ser>',b'<c:doughnutChart><c:varyColors val="1"/><c:ser>')
  if part.endswith('.xlsx'):
   wb=openpyxl.load_workbook(io.BytesIO(data))
   ws=wb.active
   ws['A1']='Category'
   ws.cell(ws.max_row+2,1,'Source: '+next(sources))
   for cells in ws.rows:
    for cell in cells:
     cell.font=Font(name='Arial',size=11)
     ws.column_dimensions[cell.column_letter].width=32
   out=io.BytesIO()
   wb.save(out)
   data=out.getvalue()
  dest.writestr(part,data)
assert next(sources,None) is None
`])
 await finalizePresentation({workspaceDir:path.resolve('..'),candidatePath:path.resolve('candidate.pptx'),finalPath:path.resolve('../final',process.env.FINAL+'.pptx'),pythonExecutable:python,integrityValidatorPath:path.join(tools,'inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(tools,'inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu',`11430000,${height*9525}`,'--validate-bullet-geometry',...[...new Set(tables)].flatMap(i=>['--require-native-table-slide',String(i)])],explicitTotalSlideCount:pres.slides.items.length,requiredNativeChartOwnerSlides:[...new Set(charts)],requiredNativeTableOwnerSlides:[...new Set(tables)],fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,receiptPath:path.resolve(process.env.FINAL+'.receipt.json')})
}
}
