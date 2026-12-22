// Project Bruce p. 7 and Project Cherry Tree pp. 17 and 7, adapted to Kestrel's time periods and units.
export function special(n,{label,rule,tab,head,rail,base,dcf,model,style,none,line}){
 const navy='#005BA4',ice='#C7EEFF',mint='#D9F2ED',gray='#F1F1F1',black='#111111',white='#FFFFFF'
 const money=x=>'$'+x.toFixed(2)
 if(n===11){
  const initiatives=[
   ['Parts purchasing','5% discount on $12 million of parts purchases','Supplier quotes by part number',.60],
   ['Fleet insurance','15% reduction on $2 million of premiums','Combined policy quote',.30],
   ['Back office','Avoid four planned hires at $100,000 each','Hiring plan and open positions',.40],
   ['Software','Retire two licenses at $100,000 each','Contract termination dates',.20]
  ]
  head('Annual savings at full implementation in 2029',66,210,610)
  head('Evidence required',715,210,250)
  head('Savings ($m)',1000,210,134)
  for(const [i,[initiative,calc,evidence,value]] of initiatives.entries()){
   const y=251+i*91
   const band=tab(66,y,[62,576,292,138],78,[[i+1,initiative+'\n'+calc,evidence,money(value)]],[],11,[1,2],()=>gray)
   for(let j=0;j<4;j++){
    const c=band.getCell(0,j)
    c.fill=j===0?navy:gray
    c.borders={left:none,right:none,top:none,bottom:none}
    c.text.style=style([17,12,11,14][j],j===0?white:black,j===0||j===3,['center','left','left','right'][j])
    if(j===1)c.text.get(initiative).bold=true
   }
  }
  const flows=[.9,1,1.5]
  const returns=flows.map(savings=>model(.05,.15,savings).irr(63))
  head('Savings required to earn an 18% equity return at the $63 million bid',66,619,1068)
  tab(66,658,[540,176,176,176],35,[
   ['Annual savings ($m)','Parts and fleet','One hire avoided¹','All initiatives'],
   ['Annual benefit',...flows.map(money)],
   ['Five-year equity IRR',...returns.map(x=>(x*100).toFixed(2)+'%')]
  ],[2],11)
  label('¹ Avoiding one planned hire or retiring one software license adds $100,000, enough to close a roughly $90,000 shortfall.',66,769,1068,30,10)
  return
 }
 if(n===13){
  head('Key Assumptions',66,210,234)
  const assumptions=[
   ['The forecast covers five years. Cash flows arrive each December from 2027 to 2031.',86],
   ['Revenue grows 5% a year. EBITDA margin stays at 15% before buyer savings and integration costs.',94],
   ['Cash taxes equal 25% of operating income after depreciation of 2% of sales.',88],
   ['Capital spending absorbs 2.5% of sales and working capital absorbs 10% of incremental sales.',92],
   ['Dividing 2032 cash flow of $6.89 million by the 9.5% spread between discount rate and growth gives a $72.49 million terminal value in 2031.',130],
   ['Only the 11% discount rate with 3% growth supports the $72 million asking price.',72]
  ]
  let y=246
  for(const [t,h] of assumptions){
   label('•',66,y,12,20,11,'#008DBF',true)
   label(t,82,y,215,h-1,11).text.verticalAlignment='top'
   y+=h
  }
  rule(310,212,1,'#ACAEAD',590)
  head('Unlevered Free Cash Flow Forecast',342,210,792)
  label('$ in millions, except percentages and multiples',342,239,792,20,9)
  const num=x=>x<0?'('+(-x).toFixed(2)+')':x.toFixed(2)
  const row=(title,fn)=>[title,...base.rows.map(r=>num(fn(r)))]
  const forecast=tab(342,271,[252,108,108,108,108,108],21,[
   'Year ending December 31|2027E|2028E|2029E|2030E|2031E',
   row('Revenue',r=>r.rev),row('Standalone EBITDA',r=>r.core),
   ['EBITDA margin',...base.rows.map(r=>(100*r.core/r.rev).toFixed(1)+'%')],
   row('Cash taxes',r=>-(r.core-r.da)*.25),row('Capital spending',r=>-r.cap),
   row('Investment in working capital',r=>-r.wc),row('Unlevered free cash flow',r=>r.fcf)
  ],[7],10,[0],i=>i===2?gray:null)
  const edge=line(black,.85)
  for(let i=0;i<8;i++)for(let j=0;j<6;j++){
   const c=forecast.getCell(i,j)
   c.text.style={...style(10,black,[0,2,7].includes(i),j?'right':'left'),italic:i===3}
   c.borders={left:none,right:none,top:i===7?edge:none,bottom:i===0||i===3?edge:none}
  }
  head('Implied Enterprise Value',342,463,792)
  const rates=[.11,.115,.12,.125,.13],growth=[.02,.025,.03]
  const cases=growth.flatMap(g=>rates.map(r=>{
   const terminal=base.rows[4].fcf*(1+g)/(r-g)
   const pv=terminal/(1+r)**5
   const interim=base.rows.reduce((total,row,i)=>total+row.fcf/(1+r)**(i+1),0)
   const ev=interim+pv
   if(Math.abs(ev-dcf(r,g))>1e-8)throw new Error('DCF reconciliation failed')
   return {r,terminal,pv,interim,ev}
  }))
  const pct=x=>(100*x).toFixed(1)+'%'
  const group=tab(342,504,[172,200,10,200,10,200],24,[
   ['Perpetual growth rate','2.0%',' ','2.5%',' ','3.0%']
  ],[],9)
  for(let j=0;j<6;j++){
   const c=group.getCell(0,j)
   c.text.style=style(9.5,black,true,j?'center':'left')
   c.margins={left:j?0:4,right:0,top:0,bottom:0}
   c.fill=j%2?gray:white
   c.borders=j%2?{left:edge,right:edge,top:edge,bottom:edge}:{left:none,right:none,top:none,bottom:none}
  }
  const series=(title,fn)=>[title,...cases.flatMap((v,i)=>i===5||i===10?[' ',fn(v)]:[fn(v)])]
  const data=[
   series('Discount rate',v=>pct(v.r)),
   series('Terminal value in 2031',v=>num(v.terminal)),
   series('PV of forecast cash flows',v=>num(v.interim)),
   series('PV of terminal value',v=>num(v.pv)),
   series('Enterprise value',v=>num(v.ev)),
   series('PV of terminal value / EV',v=>pct(v.pv/v.ev)),
   series('EV / 2026E EBITDA',v=>(v.ev/9).toFixed(1)+'x'),
   series('EV less $63m opening bid',v=>num(v.ev-63)),
   series('EV less $72m seller ask',v=>num(v.ev-72))
  ]
  const widths=[172,...growth.flatMap((_,i)=>[...(i?[10]:[]),40,40,40,40,40])]
  const t=tab(342,530,widths,25,data,[],9)
  for(let i=0;i<data.length;i++)for(let j=0;j<widths.length;j++){
   const c=t.getCell(i,j),selected=i===4&&[5,9,13].includes(j)
   c.margins={left:j?0:4,right:j?1:0,top:0,bottom:0}
   c.fill=i===4?(j===9?mint:ice):i===7?gray:white
   c.text.style={...style(j?8.5:9,black,i===0||i===4,j?'center':'left'),italic:i===5||i===6}
   const mark=line(j===9?navy:'#A42424',1.25)
   c.borders=selected?{left:mark,right:mark,top:mark,bottom:mark}:
    {left:none,right:none,top:i===4||i===7?edge:none,bottom:i===0?edge:none}
  }
  label('Multiples use $9.0 million of 2026E EBITDA. Calculations use unrounded cash flows.',342,763,792,28,9)
  return
 }
 if(n===19){
  const calendar=[
   ['Proposed meetings','Week 1','Week 2','Week 3','Week 4'],
   ['Monday','Finance kickoff','Dispatch review','Lender call','Model review'],
   ['Wednesday','Review key accounts','Parts pricing','Facility terms','Seller negotiations'],
   ['Friday','Earnings review','Staffing plan','Liquidity review','Board decision']
  ]
  const colors=[navy,'#117861','#6464A1','#475863']
  const cal=tab(66,212,[180,222,222,222,222],39,calendar,[],11,[0])
  for(let i=0;i<4;i++)for(let j=0;j<5;j++){
   const c=cal.getCell(i,j)
   c.fill=i===0?'#003E6B':j===0?'#F0F2F3':colors[j-1]
   c.text.style=style(i?11:11.5,i&&!j?black:white,!i||!j,j?'center':'left')
   const edge=line(white,2)
   c.borders={left:edge,right:edge,top:edge,bottom:edge}
  }
  label('Weekly decision',66,378,177,32,11,black,true)
  for(const [i,t] of ['Confirm earnings','Verify cost savings','Confirm financing','Authorize final terms'].entries())
    label(t,246+222*i,378,222,32,11,colors[i],true,'center')
  head('Evidence required before signing',66,425,1068)
  tab(66,469,[155,413,500],47,[
   'Lead|Evidence to obtain|Decision if evidence falls short',
   'Finance|Reconcile monthly job margins to the ledger and test owner compensation.|Reduce the bid by $0.7m per $0.1m of unsupported EBITDA at 7.0x.',
   'Commercial|Confirm renewal terms for the hospital and university accounts.|Defer signing or tie consideration to retained gross profit.',
   'Operations|Review time sheets and peak summer call volumes by branch.|Include six additional hires if utilization stays near 74%.',
   'Procurement|Obtain written pricing on parts, insurance and software.|Reprice if recurring savings fall below $1m at the current bid.',
   'Treasury|Confirm lender terms and seasonal liquidity needs.|Recalculate the equity check if debt capacity falls below $27m.',
   'Deal team|Reconcile the revised forecast with the final purchase terms.|Return to the board if equity IRR falls below 18% or leverage exceeds 3.5x.'
  ],[],11,[0,1,2],(i,j)=>i&&j===0?ice:null)
 }
}
