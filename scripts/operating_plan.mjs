// The cash-flow page uses the acquisition-inclusive case. Compare p.6 separately.
import assert from 'node:assert/strict'

export function projections({packet,s,label,rule,line,none,font}){
  assert.equal(packet.pages[5].sha256,'1d8022850434e8b816f8b6333d26aff525cf8bec1f9223e2a44fae82687ea503')
  assert.equal(packet.pages[6].sha256,'e07b4757c252b922b1462701a213b726a0c59ac08c9532abed0a445a7183206f')
  const sites=[584,629,677,729,783], additions=[40,45,48,52,54]
  const rev=[1124,1221,1337,1472,1620],ebitda=[364,403,448,506,572]
  const mRev=[9,22,42,61,81],mEbitda=[4,9,17,26,34]
  const base=[1057,1084,1113,1153,1197],green=[58,115,183,258,342]
  const organic=[360,394,431,480,537]
  const years=['’26E','’27E','’28E','’29E','’30E']
  assert.equal(packet.pages[16].text.includes('$364 $403 $448 $506 $572'),true)
  for(let i=0;i<5;i++){
    assert.equal(sites[i]-additions[i],i?sites[i-1]:544)
    assert.equal(base[i]+green[i]+mRev[i]-rev[i],i===2?1:0)
    assert.equal(ebitda[i]-organic[i]-mEbitda[i],i===4?1:0)
    assert(packet.pages[16].text.includes('$'+rev[i].toLocaleString('en-US')))
    if(i<2){
      assert.equal(rev[i]-mRev[i],[1115,1199][i])
      assert.equal(additions[i]-10,[30,35][i])
    }
  }
  label('Title',87,58,1140,56,'Management’s Projections',29,false,'left')
  rule(87,119,1148)
  const style={typeface:font,fontSize:44/3,color:'#111111'}
  for(const [n,title,sets,max,totals,growth] of [
    [0,'Car Wash Sites',[['Sites before current acquisitions',sites.map(x=>x-10)],['Acquisitions',years.map(()=>10)]],960,sites,'7.6%'],
    [1,'Net Revenue ($mm)',[['Base revenue',base],['Greenfield revenue',green],['M&A revenue',mRev]],2000,rev,'9.6%'],
    [2,'Adj. EBITDA ($mm)',[['EBITDA excluding M&A',organic],['M&A EBITDA',mEbitda]],700,ebitda,'12.0%']
  ]){
    const x=88+n*387
    label('Panel heading',x,146,373,42,title,17.5,true)
    rule(x,191,373)
    const colors=['#d6e1ff','#cff0df','#ededed'],edges=['#6488e7','#48916f','#999999']
    const index=i=>i===sets.length-1?2:i
    s.charts.add('bar',{position:{left:x-3,top:275,width:379,height:438},categories:years,hasLegend:false,
      series:sets.map(([name,values],i)=>({name,values,categories:years,fill:colors[index(i)],line:line(edges[index(i)])})),
      barOptions:{direction:'column',grouping:'stacked',overlap:100,gapWidth:80},chartLine:none,plotAreaLine:none,
      xAxis:{textStyle:style,tickLabelPosition:'low',line:line('#313131')},
      yAxis:{min:0,max,tickLabelPosition:'none',line:none,majorGridlines:null,minorGridlines:null},
      dataLabels:{showValue:true,position:'center',numberFormatCode:'[>=100]#,##0;[<100]"";0',numberFormatSourceLinked:false,textStyle:style}})
    for(const [j,[name]] of sets.slice(1).entries()){
      const a=x+8+j*198
      rule(a,209,15,15,colors[index(j+1)])
      label('Series',a+21,201,175,30,name,11,false,'left')
    }
    const y0=269
    s.shapes.add({name:'Growth interval',geometry:'connector',kind:'straight',position:{left:x+39,top:y0,width:276,height:0},line:line('#8f969f',1.6),tail:{type:'triangle'}})
    const rate=s.shapes.add({name:'Growth',geometry:'ellipse',position:{left:x+70,top:y0-(n===1?31:20),width:217,height:n===1?62:40},
      fill:'#f7f7f7',line:line('#9a9a9a')})
    rate.text=(n===1?'Organic CAGR   8.4%\n':'')+'Total CAGR   '+growth
    rate.text.style={typeface:font,fontSize:'11pt',bold:true,alignment:'center',verticalAlignment:'middle',
      insets:{left:0,top:0,right:0,bottom:0},color:'#121212'}
    for(const [i,total] of totals.entries()){
      const left=x+5+i*72.6
      const y=680-404*total/max
      if(n===1) label('M&A revenue',left,y-46,72,18,'incl. '+mRev[i],10.5,false,'center','none','#535860')
      label('Total',left,y-28,72,22,(n?'$':'')+total.toLocaleString('en-US'),12,true)
    }
    function row(y,title,values){
      label('Row',x+6,y,362,24,title,11.5,false,'left')
      rule(x+5,y+24,363,30,'#f4f4f4')
      rule(x+5,y+24,363,1,'#444444')
      rule(x+5,y+54,363,1,'#444444')
      values.forEach((v,i)=>label('Annual value',x+5+i*72.6,y+25,72,28,String(v),12))
    }
    if(n===0){
      row(715,'Net new sites opened',additions)
      row(777,'Acquisitions included in net additions',sets[1][1])
    }else if(n===1){
      row(715,'Net revenue growth',['6.4%','8.7%','9.5%','10.0%','10.1%'])
      row(777,'Same store sales growth',['2.4%','4.5%','4.7%','5.6%','5.8%'])
    }else{
      row(715,'Adjusted EBITDA margin',['32.4%','33.0%','33.5%','34.4%','35.3%'])
      row(777,'M&A EBITDA ($mm)',mEbitda)
    }
  }
  label('Bridge',88,842,1148,30,'The plan implies 544 sites at year-end 2025. Management’s preliminary count was 548, so the 584-site target requires 36 net additions.',13,false,'left','none','#1d4785')
  label('Source',88,898,900,67,'Source: Management’s August 2025 long-range plan and Centerview Partners, January 16, 2026, pp. 4–6 and 16. Figures in $ millions.\nRounded components exceed 2028E revenue by $1m and fall $1m short of 2030E EBITDA.\nCAGRs cover 2026E to 2030E. Greenfield revenue starts at $58m in 2026E.',10,false,'left')
}
