// Project Bruce p. 9. Every tick, endpoint and strip column uses the same purchase EV scale.
export function ranges({s,label,rule,base,dcf,model,style,none,line,pos,tab}) {
  const blue='#005BA4', mint='#3CC3A3', cyan='#009FD9', black='#000000', white='#FFFFFF'
  const bid=63, ask=72, reported=8.6, normalized=9, seller=10, fees=1.5
  const grid=Array.from({length:9},(_,i)=>45+4.5*i)
  const width=84, left=1134-grid.length*width, x=v=>left+width*(.5+(v-grid[0])/4.5)
  const money=v=>'$'+v.toFixed(1)
  const multiple=v=>v.toFixed(1)+'x'
  const pct=v=>(100*v).toFixed(1)+'%'
  const full=model(.05,.15,1.5,8), low=model(.05,.15,1.5,6)
  const noSavings=[6,8].map(exit=>model(.05,.15,0,exit).limit)
  const violet='#825486'
  const rows=[
    ['A','7.0x 2026 EBITDA (p. 8)','Reported EBITDA of $8.6m','Seller-adjusted EBITDA of $10m',reported*7,seller*7,normalized*7],
    ['B','Standalone DCF (p. 13)','11% to 13% discount rate','2% to 3% perpetual growth',dcf(.13,.02),dcf(.11,.03),dcf(.12,.025)],
    ['1','Annual savings (p. 11)','$0 to $1.5m at full run rate','7.0x exit EBITDA',model(.05,.15,0).limit,base.limit,base.limit],
    ['2','Exit multiple (p. 17)','6.0x to 8.0x with $1.5m savings','Same exits without savings',low.limit,full.limit,base.limit],
    ['3','Combined cases (p. 18)','Growth 2–7%, margin 13.5–15.5%','Savings $0.75–1.8m, exit 6–8x',model(.02,.135,.75,6).limit,model(.07,.155,1.8,8).limit,base.limit]
  ]
  const shape=(name,geometry,position,fill,edge=none)=>s.shapes.add({name,geometry,position,fill,line:edge})
  const center=(t,cx,cy,w,size,c,b,name)=>label(t,cx-w/2,cy-10,w,20,size,c,b,'center',name)
  const mid=i=>[273,345,420,485,567][i]
  function group(text,top,bottom,color){
    const w=bottom-top
    const band=shape(text,'rect',{...pos(78-w/2,(top+bottom)/2-12,w,24),rotation:270},color)
    band.text=text
    band.text.style=style(9.5,white,true,'center')
  }
  group('Reference values',241,379,blue)
  group('Price at 18% equity IRR',384,602,'#19896F')
  const refs=[[bid,'Opening bid',blue],[ask,'Asking price','#AD211D']]
  label('Enterprise value ($m)',66,202,232,24,12,cyan,true,'left','Value basis')
  shape('Base case key','diamond',pos(351,210,14,14),'#F7C36D',line(black,.8))
  label('Base case',371,205,128,24,10,black,false,'left','Marker legend')
  const dash={...line(violet,1.5),style:'dashed'}
  shape('Savings comparison key','rect',pos(479,210,27,14),'none',dash)
  label('No savings, full integration cost',513,205,181,24,9.5,violet,false,'left','Sensitivity key')
  for(const v of grid){
    const ref=refs.find(([p])=>p===v)
    if(ref){
      center(ref[1],x(v),210,132,10,ref[2],true,'Price basis')
      center(money(v),x(v),229,108,11,ref[2],true,'Price')
    }else rule(x(v)-.4,245,.8,'#C8CBCE',358)
  }
  for(const [i,[badge,title,first,second,lo,hi,point]] of rows.entries()){
    if(!(lo<=point && point<=hi && lo>=grid[0] && hi<=grid.at(-1)))throw Error(title+' outside EV scale')
    const color=i<2?blue:mint, y=mid(i)
    shape(title+' badge','ellipse',pos(95,y-15,30,30),color)
    center(badge,110,y,30,10,white,true,'Row '+badge)
    const method=label(title,135,y-29,204,20,10,black,true,'left','Method '+badge)
    method.text.underline='sng'
    label(first,135,y-8,206,18,9.5,black,false,'left','Assumption '+badge)
    label(second,135,y+10,206,18,9.5,i===3?violet:black,false,'left','Basis '+badge)
    const height=i===3?30:38
    shape(title+' interval','rect',pos(x(lo),y-height/2,x(hi)-x(lo),height),color)
    for(const [v,dx,align] of [[lo,-57,'right'],[hi,point===hi?15:7,'left']]){
      const amount=label(money(v),x(v)+dx,y-10,50,20,10,black,false,align,title+' '+align)
      amount.fill=white
    }
  }
  // Match exit multiples to isolate savings while retaining all integration spending.
  const altY=mid(3)+34
  shape('Exit range without savings','rect',pos(x(noSavings[0]),altY-10,x(noSavings[1])-x(noSavings[0]),20),'none',dash)
  for(const [j,v] of noSavings.entries()){
    const value=label(money(v),x(v)+(j?6:-56),altY-10,50,20,9.5,violet,true,j?'left':'right','No savings endpoint')
    value.fill=white
  }
  const dcfValue=rows[1][6]
  const dcfLabel=label('12% discount rate, 2.5% growth   '+money(dcfValue),x(dcfValue)-226,mid(1)-45,219,18,9,'#765311',false,'right','DCF midpoint')
  dcfLabel.fill=white
  // Break each comparison line around endpoint text if its label crosses the price.
  for(const [v,name,color] of refs){
    let start=242
    function segment(end){
      if(end>start)shape(name+' guide','line',pos(x(v),start,0,end-start),'none',{...line(color,1.4),style:'dashed'})
    }
    for(const [i,row] of rows.entries()){
      const lo=x(row[4]),hi=x(row[5]),p=x(v)
      if((p<lo && lo-p<59)||(p>hi && p-hi<59)){
        segment(mid(i)-13)
        start=mid(i)+13
      }
    }
    segment(605)
  }
  for(const [i,row] of rows.entries()){
    shape(row[1]+' base case','diamond',pos(x(row[6])-8,mid(i)-8,16,16),'#F7C36D',line(white,1.6))
  }
  const data=[
    ['Purchase EV ($m)',...grid.map(money)],
    ['EV / normalized EBITDA',...grid.map(v=>multiple(v/normalized))],
    ['EV / seller EBITDA',...grid.map(v=>(v/seller).toFixed(2)+'x')],
    ['Buyer equity ($m)',...grid.map(v=>money(v+fees-base.rows[0].start))],
    ['Five-year equity multiple',...grid.map(v=>(base.eq/(v+fees-base.rows[0].start)).toFixed(2)+'x')],
    ['Five-year equity IRR',...grid.map(v=>pct(base.irr(v)))]
  ]
  const strip=tab(66,610,[left-66,...grid.map(()=>width)],32,data,[],10,[0])
  for(let i=0;i<data.length;i++)for(let j=0;j<data[i].length;j++){
    const cell=strip.getCell(i,j), ref=refs.find(([p])=>p===grid[j-1])
    cell.fill=i===3?'#C7EEFF':i===5?'#D8F3EC':white
    cell.borders={left:none,right:none,top:none,bottom:line(i===0||i===5?black:'#8B8B8B',i===0||i===5?1:.6)}
    cell.text.style=style(10,ref?.[2]||black,!i||!!ref||i===5,j?'center':'left')
  }
}
