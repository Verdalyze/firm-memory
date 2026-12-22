// Independent exhibit proposed from the same facts under two text-only planning conditions.
import {model,base} from './kestrel_model.mjs'
import assert from 'node:assert/strict'

export function staffing({s,label,rule,tab,head,style,none,line,pos}){
 const navy='#005BA4',red='#AA3028',dark='#141B21',mint='#DEF2EB',sand='#FBE8E0',white='#FFFFFF'
 const run=costs=>model(.05,.15,1.5,7,.08,costs)
 const permanent=k=>run(Array(5).fill(k/10))
 const extra=base.rows.map(({rev},i)=>{
  if(i<2)return [.6,0][i]
  const demand=160000*rev/60
  return (Math.ceil(demand/(160000/120))-Math.ceil(demand/(1800*.78)))/10
 })
 assert.deepEqual(extra,[.6,0,.7,.7,.8])
 const costs=[[],[.6],Array(5).fill(.6),[.6,0,.6,.6,.6],extra]
 const cases=costs.map(run)
 const [plan,ramp,full,relapse]=cases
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
 const px=v=>563+(v-61.5)*86
 const labels=['On plan','2027 only','Through exit','Six return in 2029','2026 rate from 2029']
 const widths=[272,331,390,449,508]
 widths.forEach((x,i)=>labelAt(String(2027+i),x,276,55,navy,true,10))
 label('Staffing case',66,263,166,26,10,navy,true)
 labelAt('EBITDA ($m)',989,276,100,navy,true,10)
 labelAt('IRR at $63m',1090,276,97,navy,true,10)
 labelAt('$63m bid',px(63),260,92,dark,true,10.5)
 for(const v of [62,64,65])labelAt('$'+v+'m',px(v),276,60,dark,false,10)
 rule(66,293,1068,dark)
 for(const v of [62,63,64,65])rule(px(v),294,v===63?1.7:.8,v===63?dark:'#D3D8DB',240)
 cases.forEach((m,i)=>{
  const y=322+i*48,c=i>=2?red:navy
  label(labels[i],66,y-16,174,32,10.5,dark,i>=3)
  widths.forEach((x,j)=>{
   const on=costs[i][j]>0
   const cell=labelAt(on?costs[i][j].toFixed(2):'0.00',x,y,55,on?dark:'#747B80',false,10.5)
   cell.fill=on?(j===0?'#C7EEFF':sand):'#F4F6F7'
  })
  const p=px(m.limit)
  rule(Math.min(px(63),p),y-3,Math.abs(p-px(63)),c,6)
  s.shapes.add({name:'Maximum price '+labels[i],geometry:'ellipse',position:pos(p-6,y-6,12,12),fill:c,line:none})
  label(money(m.limit),p-31,y-26,62,18,10.5,c,true,'center').fill=white
  labelAt((m.limit<63?'Shortfall ':'Headroom ')+money(Math.abs(m.limit-63))+'m',i>=2?px(63)+77:(p+px(63))/2,i>=2?y:y+14,125,c,false,10)
  labelAt(money(m.e),989,y,80,dark,false,11)
  labelAt((m.irr(63)*100).toFixed(1)+'%',1090,y,84,c,true,11.5)
  rule(66,y+24,1068,'#B2B8BB',.7)
 })
 const pv=costs.map(c=>62+(c[1]?0:contingent))
 assert(cases[4].limit<62&&relapse.limit<pv[3]&&full.limit>pv[2])
 const cap=(relapse.limit-62)*1.18**2
 head('Value of the Proposed Offer at Closing ($m)',66,557,551)
 const row=(name,fn)=>[name,...cases.map((m,i)=>fn(m,i).toFixed(2))]
 tab(66,600,[152,65,81,82,76,80],31,[
  'Extra staff|None|2027 only|All years|Six back|74.07%',
  row('Closing payment',()=>62),row('PV of 2028 payment',(_,i)=>pv[i]-62),
  row('PV of price¹',(_,i)=>pv[i]),row('Maximum EV',m=>m.limit),
  ['Surplus / (shortfall)',...cases.map((m,i)=>m.limit>=pv[i]?(m.limit-pv[i]).toFixed(2):'('+(pv[i]-m.limit).toFixed(2)+')')]
 ],[3],9.5,[0],(i,j)=>i===5&&j?(j>=4?sand:mint):null)
 head('How Much Can Westfield Pay in 2028?',633,557,507)
 label('Pay $62 million at closing and $1 million at year-end 2028 if Q3 and Q4 show no extra payroll, at least 78% utilization and unchanged response times.',633,600,495,67,11)
 label('If six extra technicians return in 2029, the offer exceeds the limit by $128,000 in present value. Cap the 2028 payment at $'+Math.floor(cap*1000)+',000 in this case.',633,674,495,65,11)
 label('At 74.07% utilization, cut the closing price by at least $160,000 even if the seller waives the later payment.',633,746,500,52,10.5,navy,true)
}
