// Kestrel pp. 7 and 10. Apply the same annual demand to each staffing assumption.
export function operations({s,label,rule,tab,head,base,style,none,pos}) {
  const blue='#005BA4',green='#18856D',red='#A63326',dark='#111111',mint='#D8F3EC'
  const starting=120, available=1800, hours=160000, target=.78, capacity=available*target
  const current=hours/(starting*available), sales=[60,...base.rows.slice(0,3).map(r=>r.rev)]
  const number=v=>Math.round(v).toLocaleString('en-US')
  const signed=v=>v<0?'('+number(-v)+')':number(v)
  const pct=v=>(100*v).toFixed(2)+'%'
  // Round forecast demand to hours before ceiling. 168,000 at the exact 2026 rate needs 126 staff.
  const staff=(demand,rate)=>Math.ceil(demand/(available*rate)-1e-9)
  const years=sales.map((v,i)=>{
    const demand=Math.round(hours*v/sales[0]), fixed=demand/starting, prior=staff(demand,current)
    const count=i?staff(demand,target):starting
    return {year:(2026+i)+'E',v,demand,fixed,prior,count,spare:count*capacity-demand}
  })
  const cases=[current,.75,.76,.77,target].map(rate=>({
    rate,perTech:available*rate,delta:starting*available*rate-years[1].demand,
    hires:staff(years[1].demand,rate)-starting
  }))
  if(cases[0].hires!==6 || cases.at(-1).hires!==0 || years[1].spare!==480)throw Error('Update capacity assumptions')
  const center=(t,x,y,w,c=dark,b=false,size=10)=>label(t,x-w/2,y-11,w,22,size,c,b,'center')
  head('Billable Hours per Technician with 120 Staff',66,205,535)
  head('2027 Hiring Needs by Utilization Rate',644,205,490)
  const scale=v=>154+(v-1300)*1.21
  center('78% target',scale(capacity),250,135,green,true,10.5)
  center(number(capacity),scale(capacity),269,87,green,true,10.5)
  center('Hours to spare',557,250,116,dark,true,10)
  center('or (shortfall)',557,269,116,dark,false,10)
  for(const v of [1300,1350,1450,1500]){
    center(number(v),scale(v),269,53)
    rule(scale(v),282,.8,'#D1D5D7',164)
  }
  rule(66,281,539,dark)
  rule(scale(capacity)-.75,282,1.5,green,164)
  for(const [i,r] of years.entries()){
    const y=302+i*41, p=scale(r.fixed),gap=capacity-r.fixed,c=gap>=0?blue:red
    label(r.year,66,y-11,64,22,10.5,dark,true)
    rule(Math.min(p,scale(capacity)),y-2.5,Math.abs(scale(capacity)-p),c,5)
    s.shapes.add({geometry:'ellipse',name:r.year+' billable hours',position:pos(p-5,y-5,10,10),fill:c,line:none})
    center(number(r.fixed),p+(gap>=0?-30:30),y,48,c,true).fill='#FFFFFF'
    center(signed(gap),557,y,78,c,true,11)
    rule(66,y+20,539,'#A9B1B6',.65)
  }
  const sensitivity=tab(644,248,[128,122,147,93],33,[
    ['Utilization','Hours / tech','Spare hours¹','New hires'],
    ...cases.map(r=>[pct(r.rate),number(r.perTech),signed(r.delta),number(r.hires)])
  ],[5],10.5,[])
  for(let i=1;i<=cases.length;i++){
    sensitivity.getCell(i,2).text.style=style(10.5,i===cases.length?green:red,true,'right')
  }
  const minimum=pct(years[1].fixed/available)
  label(`Alder needs ${minimum} in 2027. At 78%, each technician has four hours to spare.`,66,448,535,38,10.5,dark,true)
  label('¹ Based on 120 technicians and unrounded utilization. Parentheses indicate a shortfall.',644,448,490,38,10)
  head('Annual Staffing Plan at 78% Utilization from 2027',66,488,1068)
  const row=(name,fn)=>[name,...years.map(fn)]
  const plan=tab(66,523,[355,178,178,178,179],31,[
    row('Operating assumptions',r=>r.year),
    row('Revenue ($m)',r=>r.v.toFixed(1)),
    row('Billable hours required',r=>number(r.demand)),
    row('Technicians at 2026 utilization',r=>number(r.prior)),
    row('Existing technicians',()=>number(starting)),
    row('Cumulative hires since 2026',r=>number(r.count-starting)),
    row('Planned technicians',r=>number(r.count)),
    row('Fewer hires than at 2026 utilization',r=>number(r.prior-r.count)),
    row('Spare hours with planned staff at 78%',(r,i)=>i?number(r.spare):'n.a.')
  ],[6],11,[0],(i,j)=>i===8&&j>1?mint:null)
  for(let i=1;i<=4;i++)plan.getCell(8,i).text.style=style(11,dark,true,'right')
}
