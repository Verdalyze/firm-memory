// Independent exhibit proposed from the same facts under two text-only planning conditions.
import {model,base} from './kestrel_model.mjs'
import assert from 'node:assert/strict'

export function staffing({s,label,rule,tab,head,style,none,line,pos}){
 const navy='#005BA4',red='#AA3028',dark='#141B21',mint='#DEF2EB',sand='#FBE8E0',white='#FFFFFF'
 const run=costs=>model(.05,.15,1.5,7,.08,costs)
 const permanent=k=>run(Array(5).fill(k/10))
 const cases=[base,run([.6]),permanent(6)]
 const [plan,ramp,full]=cases
 const limit=(plan.limit-63)/(plan.limit-permanent(1).limit)
 const contingent=1/1.18**2
 assert.equal(Math.floor(limit),4)
 assert(permanent(4).irr(63)>.18&&permanent(5).irr(63)<.18)
 assert(Math.abs(plan.eq-ramp.eq-.45*1.06**4)<1e-7)
 assert(Math.abs(plan.eq-full.eq-(4.2+.45*[0,1,2,3,4].reduce((a,i)=>a+1.06**i,0)))<1e-7)
 assert(full.limit>62&&full.limit<62+contingent&&ramp.limit>62+contingent)
 const labelAt=(t,x,y,w=100,c=dark,b=false,pt=11)=>label(t,x-w/2,y-13,w,26,pt,c,b,'center')
 const money=v=>'$'+v.toFixed(2)
 head('Additional Payroll by Year ($m)',66,207,452)
 head('Maximum EV at an 18% Return ($m)',557,207,380)
 head('Exit EBITDA and IRR',963,207,171)
 const px=v=>563+(v-61.75)*88
 const labels=['On plan','One year only','Through exit']
 const widths=[272,331,390,449,508]
 widths.forEach((x,i)=>labelAt(String(2027+i),x,276,55,navy,true,10))
 label('Staffing case',66,263,166,26,10,navy,true)
 labelAt('EBITDA ($m)',989,276,100,navy,true,10)
 labelAt('IRR at $63m',1090,276,97,navy,true,10)
 labelAt('$63m bid',px(63),260,92,dark,true,10.5)
 for(const v of [62,64,65])labelAt('$'+v+'m',px(v),276,60,dark,false,10)
 rule(66,293,1068,dark)
 for(const v of [62,63,64,65])rule(px(v),294,v===63?1.7:.8,v===63?dark:'#D3D8DB',214)
 cases.forEach((m,i)=>{
  const y=329+i*71,c=i===2?red:navy
  label(labels[i],66,y-16,173,32,11.5,dark,true)
  widths.forEach((x,j)=>{
   const on=i===2||i===1&&j===0
   const cell=labelAt(on?'0.60':'0.00',x,y,55,on?dark:'#747B80',on,10.5)
   cell.fill=on?(j===0?'#C7EEFF':sand):'#F4F6F7'
  })
  const p=px(m.limit)
  rule(Math.min(px(63),p),y-3,Math.abs(p-px(63)),c,6)
  s.shapes.add({name:'Maximum price '+labels[i],geometry:'ellipse',position:pos(p-6,y-6,12,12),fill:c,line:none})
  labelAt(money(m.limit),p,y-20,61,c,true,11).fill=white
  labelAt((m.limit<63?'Shortfall ':'Headroom ')+money(Math.abs(m.limit-63))+'m',i===2?px(63)+77:(p+px(63))/2,i===2?y:y+18,125,c,false,10).fill=white
  labelAt(money(m.e),989,y,80,dark,false,11)
  labelAt((m.irr(63)*100).toFixed(1)+'%',1090,y,84,c,true,11.5)
  rule(66,y+35,1068,'#B2B8BB',.7)
 })
 head('What Changes After the First Year?',66,534,503)
 label('Both staffing cases cost $450,000 after tax in 2027. If the six positions remain through exit, the buyer loses another $4.2 million of sale value at 7.0x and pays down less debt.',66,576,497,92,12)
 const t=tab(66,682,[226,135,139],35,['Permanent hires|4 people|5 people','Annual payroll|$400,000|$500,000','IRR at $63m|18.2%|17.9%'],[],11,[0],(i,j)=>i===2&&j?(j===1?mint:sand):null)
 t.getCell(2,1).text.style=style(11,dark,true,'right')
 head('Proposed Terms if Utilization Remains Uncertain',607,534,527)
 label('Pay $62 million at closing. Offer another $1 million at the end of 2028 only if Alder eliminates the extra labor cost for two consecutive quarters.',607,576,520,88,12,dark,true)
 label('Test billable hours against payroll, including overtime and contractors. Require at least 78% utilization and unchanged response times. If the condition fails, the payment expires.',607,673,517,102,12)
}
