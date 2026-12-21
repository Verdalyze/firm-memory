// Open-reference reconstruction of Centerview's operating history, printed p.4.
import fs from 'node:fs/promises'
import assert from 'node:assert/strict'
import {Presentation, PresentationFile} from '@oai/artifact-tool'
const packet=JSON.parse(await fs.readFile('../packet.json'))
const page=packet.pages[4]
assert.equal(page.sha256,'bad299636733928e600a62323e6ee0672614b858f16719831db29ff84e3ee858')
const font='Arial'
const fontPolicy={basis:'design',families:[font]}
const pres=Presentation.create({slideSize:{width:1300,height:975}})
const s=pres.slides.add()
const none={style:'solid',fill:'none',width:0}
const line=(fill,width=1.5)=>({style:'solid',fill,width})
function label(name,left,top,width,height,value,size=12,bold=false,alignment='center',fill='none',color='#101010'){
  const t=s.shapes.add({name,geometry:'textbox',position:{left,top,width,height},fill,line:none})
  t.text=value
  t.text.style={typeface:font,fontSize:size+'pt',bold,alignment,verticalAlignment:'middle',
    insets:{left:0,top:0,right:0,bottom:0},color,wrap:'none'}
}
function rule(x,y,width,h=2,fill='#4786cf'){
  s.shapes.add({name:'Rule',geometry:'rect',position:{left:x,top:y,width,height:h},fill,line:none})
}
const plan=process.env.PLAN==='1'
if(plan){
  const {projections}=await import('./operating_plan.mjs')
  projections({packet,s,label,rule,line,none,font})
}else{
label('Title',87,58,1140,56,'Mister Car Wash Historical Performance',29,false,'left')
rule(87,119,1148)
for (const [i,v] of ['Car Wash Sites','Same Store Sales Growth¹','Net Revenue','Adj. EBITDA'].entries()){
  const x=i%2?672:88,y=i<2?128:537
  label('Panel heading',x,y,563,40,v,18,true)
  rule(x,y+42,563)
}
const years=Array.from({length:10},(_,i)=>'’'+(16+i)+(i===9?'E':'A'))
const acquired=[202,251,283,315,322,359,371,376,375,380]
const green=[0,0,4,8,20,37,65,100,139,168]
const sites=acquired.map((n,i)=>n+green[i])
assert.deepEqual(sites,[202,251,287,323,342,396,436,476,514,548])
const sales=[.089,.055,.100,.095,-.105,.317,.050,.003,.030,.029]
const revenue=[364,453,524,630,575,758,877,927,995,1052]
const earnings=[79,105,127,163,161,254,282,268,321,346]
const style={typeface:font,fontSize:16,color:'#111111'}
function plot(left,top,height,sets,min,max,format){
  const stacked=sets.length>1
  return s.charts.add('bar',{position:{left,top,width:570,height},categories:years,
    series:sets.map(([name,values],i)=>({name,values,categories:years,fill:i?'#fff5cb':'#d6e1ff',line:line(i?'#facb31':'#6488e7')})),
    hasLegend:false,barOptions:{direction:'column',grouping:stacked?'stacked':'clustered',overlap:100,gapWidth:80},
    chartLine:none,plotAreaLine:none,chartFill:'none',plotAreaFill:'none',
    xAxis:{textStyle:style,tickLabelPosition:'low',line:line('#313131')},
    yAxis:{min,max,tickLabelPosition:'none',line:none,majorGridlines:null,minorGridlines:null},
    dataLabels:{showValue:true,position:stacked?'center':'outEnd',numberFormatCode:format,numberFormatSourceLinked:false,textStyle:style}})
}
plot(84,192,293,[['Cumulative acquisitions',acquired],['Greenfields',green]],0,600,'[>=30]0;[<30]"";0')
plot(668,180,305,[['Same store sales growth',sales]],-.16,.37,'0.0%;(0.0%)')
plot(84,625,211,[['Net revenue ($m)',revenue]],0,1270,'$#,##0')
plot(668,625,211,[['Adjusted EBITDA ($m)',earnings]],0,418,'$#,##0')
for(const [i,title] of ['Cumulative acquisitions','Greenfields'].entries()){
  rule(94,187+i*23,15,15,i?'#ffe696':'#c1d3ff')
  label('Series',118,182+i*23,220,23,title,11.5,false,'left')
}
sites.forEach((total,i)=>label('Total sites',99+i*54.7,421-total*.425-(i>=2&&i<=4?18:0),46,22,String(total),11,true))
for(const i of [2,3,4]) label('Small greenfield count',99+i*54.7,434-sites[i]*.425,46,17,String(green[i]),10.5,false,'center','none','#906300')
function strip(x,y,name,values){
  label('Row',x,y,564,23,name,12,false,'left')
  rule(x,y+24,564,30,'#f4f4f4')
  rule(x,y+24,564,1,'#444444')
  rule(x,y+54,564,1,'#444444')
  values.forEach((v,i)=>label('Annual value',x+4+i*55.5,y+25,55,28,v))
}
strip(88,479,'YoY site growth',['','+24%','+14%','+13%','+6%','+16%','+10%','+9%','+8%','+7%'])
strip(88,841,'YoY revenue growth',['','+24%','+16%','+20%','(9%)','+32%','+16%','+6%','+7%','+6%'])
strip(672,841,'Adjusted EBITDA margin',['22%','23%','24%','26%','28%','34%','32%','29%','32%','33%'])
for(const [i,series] of [revenue,earnings].entries()){
  const x=i?672:88
  const cagr=i?'7.1':'6.2'
  assert(Math.abs(100*((series[9]/series[6])**(1/3)-1)-Number(cagr))<.1)
  label('Units',x,586,180,25,'$ in millions',12,false,'left')
  label('Growth period',x+353,582,164,22,'2022–25E CAGR',11)
  s.shapes.add({name:'Growth interval',geometry:'connector',kind:'straight',
    position:{left:x+353,top:618,width:164,height:0},line:line('#252525',1.6),tail:{type:'triangle'}})
  const rate=s.shapes.add({name:'Growth',geometry:'ellipse',position:{left:x+401,top:605,width:68,height:26},
    fill:'#d6e1ff',line:line('#6488e7')})
  rate.text='+'+cagr+'%'
  rate.text.style={typeface:font,fontSize:'11pt',alignment:'center',verticalAlignment:'middle',
    insets:{left:0,top:0,right:0,bottom:0},color:'#121212'}
}
const added=sites[9]-sites[6],newGreen=green[9]-green[6]
label('Site mix',674,482,562,25,`Greenfields made up ${newGreen} of the ${added} net site additions from 2022 to 2025E.`,11.5,false,'left','none','#1d4785')
label('Comparison',674,508,562,25,`Their share of sites rose from ${Math.round(100*green[6]/sites[6])}% to ${Math.round(100*green[9]/sites[9])}% over the same period.`,11.5,false,'left')
label('Source',88,904,886,60,'Source: Management, Centerview Partners, January 16, 2026. Management provided preliminary, unaudited 2025 estimates.\n¹ Same store sales include greenfields after 12 calendar months of operation and acquired sites 12 calendar months after acquisition.\nCenterview reports revenue CAGR of 6.2%. Rounded revenue figures imply 6.3%.',10,false,'left')
}
s.images.add({blob:await fs.readFile('logo.jpg'),contentType:'image/jpeg',alt:'Centerview Partners',position:{left:990,top:918,width:205,height:36}})
label('Page',1220,918,50,36,plan?'5':'4',10)
s.speakerNotes.text='Sources\n'+packet.source+(plan?' Project Boson, pp. 4–6 and 16.':' Project Boson, image 5, p. 4.')+' Research reconstruction.'
await (await PresentationFile.exportPptx(pres)).save('raw.pptx')
const {execFileSync}=await import('node:child_process')
execFileSync(process.env.RUNTIME_PYTHON,['-c','from scripts.operating import workbooks; workbooks()'],{cwd:'../../../../..'})
if(process.env.FINAL_NAME){
  const path=(await import('node:path')).default
  const dir=path.resolve(process.env.SKILL_DIR,'container_tools')
  const {finalizePresentation}=await import(path.join(dir,'artifact_tool_utils.mjs'))
  await finalizePresentation({
    workspaceDir:path.resolve('..'),candidatePath:path.resolve('candidate.pptx'),
    finalPath:path.resolve('../final',process.env.FINAL_NAME+'.pptx'),
    pythonExecutable:process.env.RUNTIME_PYTHON,
    integrityValidatorPath:path.join(dir,'inspect_presentation_package_integrity.py'),
    layoutValidatorPath:path.join(dir,'inspect_presentation_layout_geometry.py'),
    layoutArgs:['--expected-slide-size-emu','12382500,9286875','--validate-bullet-geometry'],
    requestedSlideCount:1,requiredNativeChartOwnerSlides:[1],requiredNativeTableOwnerSlides:[],
    fontPolicy,verifyArtifactToolImport:true,receiptPath:path.resolve(process.env.FINAL_NAME+'.json'),
  })
}
