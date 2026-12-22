// A process chronology and a bidder-by-round matrix from independently authored briefs.
import fs from 'node:fs/promises'
import path from 'node:path'
import assert from 'node:assert/strict'
import {Presentation} from '@oai/artifact-tool'
import {save} from './kestrel_export.mjs'
const tools=path.resolve(process.env.SKILL_DIR,'container_tools')
const {makeSpeakerNotesParagraphs,finalizePresentation}=await import(path.join(tools,'artifact_tool_utils.mjs'))
const height=Number(process.env.PAGE_HEIGHT||675)
const pres=Presentation.create({slideSize:{width:1200,height}})
const font='Arial',ink='#141414',blue='#004A86',navy='#192550',white='#FFFFFF'
const line=(fill,width=1)=>({fill,width,style:'solid'}),none=line('none',0)
const style=(pt,color=ink,bold=false,alignment='left')=>({typeface:font,fontSize:pt+'pt',color,bold,alignment,verticalAlignment:'middle',insets:{left:0,right:0,top:0,bottom:0},autoFit:'none'})
const tables=[]
for(const file of process.argv.slice(2)){
 const p=JSON.parse(await fs.readFile(file,'utf8')),s=pres.slides.add()
 const light=Boolean(p.background)
 const label=(name,t,x,y,width,height,...args)=>{
  const a=s.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width,height},fill:'none',line:none})
  a.text=t;a.text.style=style(...args);return a
 }
 if(p.proposals){
  assert.equal(height,900)
  assert.equal(p.proposals.length,4)
  assert.equal(p.notes.length,3)
  assert.equal(p.basis.length,5)
  label('Title',p.title,78,41,1050,58,28)
  s.shapes.add({name:'Title rule',geometry:'rect',position:{left:78,top:104,width:1060,height:1},fill:blue,line:none})
  label('Summary',p.intro,78,111,1060,75,18)
  const values=[p.headers,...p.proposals],widths=[168,218,205,218,251]
  const t=s.tables.add({rows:values.length,columns:5,left:78,top:207,width:1060,height:432,columnWidths:widths,values})
  tables.push(tables.length+1)
  t.styleOptions={headerRow:false,bandedRows:false,firstColumn:false}
  values.forEach((row,i)=>{
   assert.equal(row.length,5)
   t.rows[i].height=i?94:56
   row.forEach((value,j)=>{
    const c=t.getCell(i,j)
    c.margins={left:5,right:5,top:0,bottom:0}
    c.fill=white
    const edge=line('#3865B7',1.5)
    c.borders=i?{top:none,bottom:line('#BCC2CA',.85),left:none,right:none}:
     {top:edge,bottom:edge,left:edge,right:edge}
    if(!i)c.text=value+'\n'+p.basis[j]
    c.text.style=style(!i?15:j===0?16:13.5,j===0&&i?blue:ink,!i||j===0,'center')
    if(!i){
     const unit=c.text.get(p.basis[j])
     unit.bold=false;unit.fontSize='10pt'
    }else if(value.startsWith('$')){
     const price=c.text.get(value.split('\n')[0])
     price.bold=true;price.fontSize='15pt'
     const date=c.text.get(value.split('\n')[1])
     date.italic=true;date.fontSize='11.5pt'
     c.text.get(value.split('\n')[2]).bold=j===3
    }
   })
  })
  label('Basis comparison',p.conclusion,78,650,1060,75,15,navy)
  p.notes.forEach((text,i)=>label('Note '+(i+1),text,78,735+[0,46,84][i],1060,i?36:45,10,ink))
  s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[p.conclusion],sources:[process.env.EXHIBIT_SOURCE]})
  continue
 }
 assert.equal(height,675)
 const rows=p.rounds,matrix=Array.isArray(rows[0].bids)
 assert.equal(rows.length,4)
 if(light){
  assert(matrix&&p.background.length===4)
  label('Title',p.title,34,16,1132,46,18,ink,true)
  s.shapes.add({name:'Title rule',geometry:'rect',position:{left:34,top:62,width:75,height:3},fill:'#BDBDBD',line:none})
  label('Section heading',p.sections[0],42,75,1100,28,13,blue,true)
  p.background.forEach((v,i)=>{
   const y=105+i*28
   label('Bullet',i===3?'›':'▪',i===3?72:42,y,16,24,13,blue,true)
   label('Context',v,i===3?92:64,y,i===3?1066:1094,i===3?48:24,12)
  })
  label('Section heading',p.sections[1],42,246,1100,27,13,blue,true)
 }else{
 label('Title',p.title,34,3,1132,49,21,ink,true)
 s.shapes.add({name:'Title rule',geometry:'rect',position:{left:34,top:56,width:1132,height:1},fill:'#CACACA',line:none})
 label('Background',p.intro,34,63,1132,84,12.5,blue)
 }
 const widths=light?[184,136,150,150,512]:matrix?[195,135,143,143,516]:[175,220,737]
 const heights=light?[34,62,62,99,90]:matrix?[44,77,79,114,72]:[44,86,86,86,84]
 const values=[p.headers,...rows.map(r=>matrix?
  [r.date+'\n'+r.phase,...r.bids,r.detail]:[r.date,r.phase,r.detail])]
 assert(values.every(row=>row.length===widths.length))
 const t=s.tables.add({rows:5,columns:widths.length,left:34,top:light?277:158,width:1132,height:heights.reduce((a,b)=>a+b),columnWidths:widths,values})
 tables.push(tables.length+1)
 t.styleOptions={headerRow:false,bandedRows:false,firstColumn:false}
 values.forEach((row,i)=>{
  t.rows[i].height=heights[i]
  row.forEach((v,j)=>{
   assert(v?.length)
   const c=t.getCell(i,j),bid=matrix&&j>0&&j<4,amount=bid&&v.startsWith('$')
   c.margins={top:0,bottom:0,left:8,right:8}
   c.fill=light?(bid&&j===1&&i?'#EFF5FA':white):!i?navy:bid&&j===1?'#E6F0F8':white
   c.borders={left:none,right:none,top:none,bottom:line(i?'#A6B1BC':light?blue:navy,.8)}
   c.text.style=style(!i?11.5:matrix?bid&&!amount?10:11:12,!i?(light?blue:white):bid&&!amount?'#56636C':j===0?blue:ink,!i||(!light&&j===0)||amount&&j===1,bid?'center':'left')
  })
 })
 if(p.conclusion)label('Conclusion',p.conclusion,34,553,1132,65,12.5,blue,true)
 label('Basis',p.basis,36,627,1100,26,9)
 s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[p.conclusion||rows[3].detail],sources:[process.env.EXHIBIT_SOURCE]})
}
await save({pres,tools,finalizePresentation,font,sources:[],tables,charts:[],height})
