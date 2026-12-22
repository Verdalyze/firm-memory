// Project Bruce p. 7 and Project Cherry Tree pp. 17 and 7, adapted to Kestrel's time periods and units.
export function special(n,{label,tab,head,rail,base,dcf,model,style,none,line}){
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
  rail(['Valuation date of December 31, 2026. Cash flows arrive at year-end.',
        'Standalone cash flows exclude buyer savings and integration costs.',
        'Discount rates range from 11% to 13%. Perpetual growth ranges from 2% to 3%.',
        'At 12% and 2.5% growth, the terminal value accounts for 65% of enterprise value.',
        'Only the 11% discount rate and 3% growth case supports the seller’s $72 million price.'])
  head('Unlevered free cash flow forecast',342,210,792)
  const row=(name,key)=>[name,...base.rows.map(r=>['cap','wc'].includes(key)?'('+r[key].toFixed(2)+')':r[key].toFixed(2))]
  tab(342,249,[222,114,114,114,114,114],25,[
   '$ in millions|2027E|2028E|2029E|2030E|2031E',
   row('Standalone EBITDA','core'),['Operating taxes',...base.rows.map(r=>'('+((r.core-r.da)*.25).toFixed(2)+')')],row('Capital spending','cap'),row('Working capital investment','wc'),row('Unlevered free cash flow','fcf')
  ],[5],10.5)
  const terminal=base.rows[4].fcf*1.025/.095
  label('At 2.5% growth, 2032 cash flow of '+money(base.rows[4].fcf*1.025)+' million implies a terminal value of '+money(terminal)+' million at year-end 2031.',342,399,792,46,10.5)
  head('Standalone enterprise value by discount rate and perpetual growth rate',342,455,792)
  const rates=[.11,.115,.12,.125,.13],growth=[.02,.025,.03]
  const groups=['2.0% growth','2.5% growth','3.0% growth']
  const g=tab(342,496,[150,214,214,214],30,[['$ in millions',...groups]],[],10,[0])
  for(let i=1;i<=3;i++){
   const c=g.getCell(0,i)
   c.text.style=style(10,black,true,'center')
   c.fill=gray
   const edge=line(black,.8)
   c.borders={left:edge,right:edge,top:edge,bottom:edge}
  }
  const cols=['PV of TV','EV','EV / EBITDA']
  const vals=r=>growth.flatMap(g=>{
   const tv=base.rows[4].fcf*(1+g)/(r-g)/(1+r)**5,ev=dcf(r,g)
   return [tv.toFixed(2),ev.toFixed(2),(ev/9).toFixed(1)+'x']
  })
  const data=[['Discount rate',...growth.flatMap(()=>cols)],...rates.map(r=>[(r*100).toFixed(1)+'%',...vals(r)])]
  const t=tab(342,526,[150,...growth.flatMap(()=>[68,59,87])],34,data,[],10,[0],
   (i,j)=>i&&j%3===2?(i===3&&j===5?mint:ice):null)
  for(let j=1;j<=9;j++)t.getCell(0,j).margins={left:1,right:3,top:0,bottom:0}
  for(let i=1;i<=5;i++)for(let j=1;j<=9;j++){
   const c=t.getCell(i,j)
   if(j%3===2)c.text.style=style(10,black,true,'right')
   if(j===4||j===7)c.borders={left:line('#999999',.8),right:none,top:none,bottom:line('#737373',.55)}
  }
  label('PV of TV discounts the terminal value to December 2026. EV adds the present value of 2027–31 cash flows ($21.78 million at 12%). Multiples use 2026E EBITDA of $9.0 million.',342,741,792,60,10)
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
