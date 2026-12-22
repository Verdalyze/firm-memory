import {ranges} from './kestrel_ranges.mjs'
import {special} from './kestrel_special.mjs'
// Original, fictional case. Inputs in USD millions, annual year-end cash flows.
import fs from 'node:fs/promises'
import path from 'node:path'
import assert from 'node:assert/strict'
import {Presentation} from '@oai/artifact-tool'
import {yrs,model,base,down,up,dcf} from './kestrel_model.mjs'
if(process.env.CALC){for(const v of [base,down,up,model(.05,.15,0)])console.log(v.e,v.debt,v.eq,v.limit,v.irr(72),v.irr(81));console.log(base.rows,dcf(.12,.025));process.exit()}
const tools=path.resolve(process.env.SKILL_DIR,'container_tools')
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(path.join(tools,'native_layout_slots.mjs'))
const {makeSpeakerNotesParagraphs,finalizePresentation}=await import(path.join(tools,'artifact_tool_utils.mjs'))
const pres=Presentation.create({slideSize:{width:1200,height:927}})
const font='Arial',blue='#005BA4',sky='#3CC3A3',navy='#005BA4',ink='#000000',gray='#4F5E67',ice='#C7EEFF',white='#FFFFFF',gold='#FFF1C8'
const pos=(left,top,width,height)=>({left,top,width,height}),line=(fill,width=1)=>({fill,width,style:'solid'}),none=line('none',0)
const style=(pt,color=ink,bold=false,alignment='left')=>({typeface:font,fontSize:pt+'pt',color,bold,alignment,verticalAlignment:'middle',insets:{left:0,right:0,top:0,bottom:0},autoFit:'none'})
let s,n=1,charts=[],tables=[],sources=[]
function label(t,x,y,w,h,size=11,c=ink,b=false,align='left',name='Text',scope=s){
 const a=scope.shapes.add({name,geometry:'textbox',position:pos(x,y,w,h),fill:'none',line:none})
 a.text=t;a.text.style=style(size,c,b,align);return a
}
function rule(x,y,w,c=blue,h=1,scope=s){scope.shapes.add({geometry:'rect',name:'Rule',position:pos(x,y,w,h),fill:c,line:none})}
function tab(x,y,widths,height,data,hi=[],size=11,left=[0],heat=null){
 tables.push(n)
 let vals=data.map(r=>typeof r==='string'?r.split('|'):r.map(String))
 for(const r of vals)assert.equal(r.length,widths.length,r.join(' '))
 const a=s.tables.add({rows:vals.length,columns:widths.length,...pos(x,y,widths.reduce((a,b)=>a+b),height*vals.length),columnWidths:widths,values:vals})
 a.styleOptions={headerRow:false,bandedRows:false,firstColumn:false}
 vals.forEach((row,i)=>{a.rows[i].height=height;row.forEach((v,j)=>{
  let c=a.getCell(i,j),mark=hi.includes(i),fill=heat?.(i,j) || (mark?[ice,mint,lilac,sand][hi.indexOf(i)%4]:white)
  c.fill=fill;c.margins={left:8,right:8,top:0,bottom:0}
  c.borders={left:none,right:none,top:mark?line(ink,.8):none,bottom:line(!i||mark?ink:'#737373',!i||mark?1:.55)}
  c.text.style={...style(i?size:size-.5,!i?cyan:ink,!i||mark,left.includes(j)?'left':'right'),italic:i>0&&/^%/.test(row[0])}
 })})
 return a
}
function plot(x,y,w,h,cats,sets,max,fmt='0.0',type='bar',min=0){
 charts.push(n);sources.push('Project Kestrel illustrative assumptions, slide '+n+'. '+sets.map(r=>r[0]).join(', '))
 let ts={typeface:font,fontSize:14,color:ink},multi=sets.length>1
 const cfg={position:pos(x,y,w,h),categories:cats,series:sets.map(([name,values,c=blue])=>({name,values:values.map(x=>+x.toFixed(8)),categories:cats,fill:c,line:type==='line'?line(c,3):none,valuesFormatCode:fmt})),hasLegend:multi,
 chartFill:'none',plotAreaFill:'none',chartLine:none,plotAreaLine:none,
 xAxis:{textStyle:ts,tickLabelPosition:'low',line:line(gray)},yAxis:{min,max,tickLabelPosition:'none',line:none,majorGridlines:null,minorGridlines:null},
 dataLabels:{showValue:true,position:type==='line'?'top':'outEnd',textStyle:ts,numberFormatCode:fmt,numberFormatSourceLinked:false}}
 if(type==='line')cfg.lineOptions={smooth:false}
 if(type==='bar')cfg.barOptions={direction:'column',grouping:'clustered',gapWidth:multi?70:90}
 const chart=s.charts.add(type,cfg)
 if(multi){chart.legend.position='top';Object.assign(chart.legend.textStyle,ts)}
 if(type==='line')for(const ser of chart.series.items)ser.marker={symbol:'circle',size:6}
}
const f=(v,p=1)=>v<-.00001?'('+(-v).toFixed(p)+')':v.toFixed(p),pct=v=>f(100*v)+'%',mult=v=>f(v)+'x',row=(name,k,sign=1)=>[name,...base.rows.map(r=>f(r[k]*sign,2))]
const price=63,ask=72
assert(Math.abs(base.limit-65.30)<.01)
const cyan='#008DBF',mint='#D8F3EC',lilac='#E0DFF1',sand='#F8EFD9',violet='#6969AF',red='#A42424',hair='#ACAEAD'
const master=pres.masters.add('Linden & Rowe'),layout=pres.layouts.add('Board discussion')
layout.setParentLayoutId(master.id)
label('Linden & Rowe',65,52,320,39,16,ink,false,'left','Firm',master)
for(const y of [101,859])rule(65,y,1070,hair,1,master)
label('PROJECT KESTREL',65,862,300,25,9,ink,false,'left','Project',master)
addSlideNumber(master,{position:pos(1080,862,55,25),style:style(9,ink,false,'right')})
const slot=(name,type,index,position,st)=>defineLayoutSlot(layout,{name,type,index,position,style:st})
const title=slot('Title','title',0,pos(65,104,1070,49),style(25,ink,true)),sub=slot('Subtitle','subtitle',1,pos(66,156,1068,47),style(15,cyan,true)),foot=slot('Footnote','body',2,pos(66,816,1066,39),style(8))
function notes(cue,src){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[cue],sources:[src]})}
function disc(t,x,y,d,fill=blue){
 const b=s.shapes.add({name:'Reference '+t,geometry:'ellipse',position:pos(x,y,d,d),line:none,fill})
 b.text=t;b.text.style=style(d>50?18:12,white,true,'center')
}
function page(t,u,f,cue,badge=''){
 s=pres.slides.add({layoutId:layout.id});n++
 for(const [k,v] of [[title,t],[sub,u],[foot,f]])fillLayoutSlot(s,k,v)
 if(badge)disc(badge,10,106,44)
 notes(cue,'Illustrative Alder Mechanical acquisition. '+f)
}
function head(t,x,y,w){return label(t,x,y,w,28,12,cyan,true,'left','Panel heading')}
function small(t,x,y,w){return label(t,x,y,w,24,10)}
function rail(items){
 rule(310,212,1,hair,590)
 let y=208
 for(let item of items){
  if(typeof item==='string')item=[item,Math.max(2,Math.ceil(item.length/28))*21+22]
  const [t,h]=item
  label('•',66,y-1,15,22,12,cyan,true)
  const a=label(t,82,y,210,h-2,11.5)
  a.text.verticalAlignment='top';y+=h
 }
}
function commentary(items){
 rule(310,212,1,hair,590)
 let y=208
 for(const [text,lines,key='',inset=false] of items){
  const x=inset?100:82,h=lines*17+3
  label(inset?'–':'•',x-16,y-1,15,20,11,cyan,true)
  const a=label(text,x,y,293-x,h,10.5)
  a.text.verticalAlignment='top'
  if(key)a.text.get(key).bold=true
  y+=h+(inset?6:0)
 }
}
function env(){return {s,label,rule,tab,head,rail,base,dcf,model,style,none,line,pos}}
function ring(x,y,w,h){s.shapes.add({name:'Selected case',geometry:'ellipse',position:pos(x,y,w,h),fill:'none',line:line(red,1.5)})}
const dollars='Amounts in $ millions, except multiples and percentages.'
if(process.env.STAFFING){
 n=0
 page('Purchase Price Sensitivity to Technician Hiring', 'A Return to 2026 Utilization Would Put Even the $62 Million Closing Payment Above the Limit', 'Illustrative case. Each technician above the 78% staffing plan costs $100,000 a year. The last case assumes 74.07% utilization from 2029.\n¹ Buyer equity funds the 2028 payment. The last two cases assume the tests pass in Q3 and Q4 of 2028. Annual payroll alone cannot establish compliance.', 'The $63 million figure is our opening bid. Obtain payroll and dispatch logs before agreeing on the conditional payment.')
 const {staffing}=await import('./kestrel_staffing.mjs')
 staffing(env())
}else{
s=pres.slides.add()
label('Linden & Rowe',65,63,540,65,26)
s.images.add({blob:await fs.readFile('facade.jpg'),contentType:'image/jpeg',fit:'cover',alt:'Blue glass office façade',position:pos(20,206,1160,126)})
label('Proposed Acquisition of Alder Mechanical',318,476,836,59,26,ink,true,'left','Title')
label('Discussion with the Board of Westfield Climate Services',319,542,804,43,18,ink,false,'left','Subtitle')
label('Project Kestrel',319,606,560,45,19,gray,true)
label('November 12, 2026',319,652,560,36,14,gray)
label('Illustrative transaction. All parties and financial figures are fictional.',66,861,1020,24,9,gray)
notes('Seek authorization for a nonbinding offer. The board retains final approval.','Original case. Cover photograph by Chris Hunter, Unsplash. https://unsplash.com/photos/p4rXu0MnPT4')
page('Summary of the Proposal','A $63 Million Offer Implies 7.0x EBITDA and a 19.4% Five-Year Equity Return','Assumes a cash-free, debt-free purchase with normal working capital. Equity IRR uses a December 2026 closing and a December 2031 exit.\nThe buyer pays $1.5 million of fees at closing. The model assumes no dividends, exit fees or taxes on sale.','The board can authorize an indication without committing to a purchase.')
commentary([
 ['Westfield would acquire all of Alder Mechanical for cash and enter Winston-Salem.',3],
 ['Maintenance and repairs account for 70% of sales and 81% of gross profit (p. 4).',3,'81% of gross profit'],
 ['Two contracts renew in the first half of 2027. Losing both would reduce EBITDA by $1.5 million (p. 6).',4,'',true],
 ['The asking price implies 8.0x buyer EBITDA, compared with the seller’s 7.2x (p. 8).',3,'8.0x'],
 ['The buyer must fund the extra $9 million entirely with equity.',2,'',true],
 ['The 18% return limit assumes $1.5 million of annual savings and a 7.0x exit.',3,'18% return limit'],
 ['At a 6.5x exit the opening bid falls short of the hurdle (p. 17).',3,'',true]
])
head('Purchase Price and Implied Returns',342,206,792)
small(dollars,342,235,792)
label('Westfield',691,264,298,21,9.5,cyan,true,'center')
label('Alder',996,264,138,21,9.5,cyan,true,'center')
rule(691,286,298,cyan);rule(996,286,138,cyan)
tab(342,289,[349,144,154,145],31,['Transaction terms|Opening bid|Price ceiling|Seller ask','Enterprise value|$63.00|$65.30|$72.00','EV / reported EBITDA|7.3x|7.6x|8.4x','EV / normalized EBITDA|7.0x|7.3x|8.0x','EV / seller EBITDA|6.3x|6.5x|7.2x','Transaction fees|1.50|1.50|1.50','Less new debt|(27.00)|(27.00)|(27.00)','Buyer equity at closing|$37.50|$39.80|$46.50','2031 EBITDA after savings|12.99|12.99|12.99','Exit multiple|7.0x|7.0x|7.0x','Exit enterprise value|90.91|90.91|90.91','Cash at exit|0.15|0.15|0.15','Equity proceeds|$91.05|$91.05|$91.05',['Multiple on invested capital',...[63,65.3,72].map(p=>f(base.eq/(p-25.5),2)+'x')],['Five-year IRR',...[63,65.3,72].map(p=>pct(base.irr(p)))]],[1,7,12,14],10)
ring(767,725,76,27)
small('The $65.3 million ceiling assumes full savings. See page 16 for the range without savings.',342,765,790)
page('Combined Operating Footprint','Westfield Gains 42 Technicians in Winston-Salem and Adds 78 Across Its Existing Markets','2026 estimates. Service revenue includes maintenance and repairs. Each technician belongs to one branch.\nThe combined business retains all seven branches at closing. Staffing figures exclude office personnel.','Review summer dispatch coverage before consolidating routes.')
head('Field Technicians by Market',66,211,654);head('Combined Operations',757,211,377)
plot(66,261,639,315,['Raleigh','Durham','Greensboro','Winston-Salem'],[['Westfield',[88,46,36,0],blue],['Alder',[34,26,18,42],sky]],110,'0')
tab(758,260,[141,78,72,85],39,['2026E|Buyer|Alder|Combined','Revenue ($m)|90|60|150','Service ($m)|54|42|96','% Service|60%|70%|64%','Branches|3|4|7','Technicians|170|120|290','Sales / tech ($k)|529|500|517'],[1,5],10)
head('Local Staffing and Dispatch Coverage',66,608,1068)
tab(66,651,[252,156,147,157,202,154],35,['Technicians|Raleigh|Durham|Greensboro|Winston-Salem|Total','Combined staff|122|72|54|42|290','% From Alder|28%|36%|33%|100%|41%','Coverage|Shared|Shared|Shared|Alder only|4 markets'],[1])
page('Revenue and Gross Profit by Activity','Maintenance and Repairs Generate 81% of Gross Profit on 70% of Sales','Gross profit deducts technician labor, parts and subcontractors. After $5.3 million of field support and $6.5 million of corporate costs, normalized EBITDA is $9 million.','Review maintenance rebates and the allocation of labor to installation jobs.')
for(const [i,[title,values]] of [['Revenue  ($60.0 million)',[24,18,18]],['Gross Profit  ($20.8 million)',[9.6,7.2,4]]].entries()){
 const x=66+544*i
 head(title,x,206,508)
 charts.push(n);sources.push('Kestrel, page 4. '+title)
 const cats=['Maintenance','Repairs','Installation']
 const pie=s.charts.add('doughnut',{position:pos(x,254,500,259),categories:cats,series:[{name:title,values,categories:cats}],hasLegend:true,chartLine:none,plotAreaLine:none,chartFill:'none',dataLabels:{showValue:true,numberFormatCode:'$0.0',numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:14,color:white}}})
 pie.series.items[0].apply({name:title,points:[blue,'#258A76',violet].map((fill,idx)=>({idx,fill}))})
 pie.legend.position='right';Object.assign(pie.legend.textStyle,{typeface:font,fontSize:16,color:ink})
}
head('Contribution by Business Line',66,548,1068)
tab(66,589,[269,206,198,201,194],34,['2026E ($m)|Maintenance|Repairs|Installation|Total','Revenue|$24.0|$18.0|$18.0|$60.0','% Revenue|40.0%|30.0%|30.0%|100.0%','Direct costs|(14.4)|(10.8)|(14.0)|(39.2)','Gross profit|$9.6|$7.2|$4.0|$20.8','% Gross margin|40.0%|40.0%|22.2%|34.7%'],[1,4])
page('Maintenance Contracts and Renewal Requirements','At 92.5% Retention, Alder Needs 125 New Contracts to Grow Its Site Count by 5%','One annual agreement per site. Annualized contract value assumes $24,000 per site and constant prices. Actual revenue depends on start dates.','Separate the number of expiring sites replaced from genuine expansion.')
rail([['Alder starts 2027 with 1,000 maintenance sites. At the current renewal rate, 75 will leave during the year.',128],['The sales team would need 13 more new contracts than in 2026 to finish with 1,050 sites.',114],['A drop to 90% retention raises the requirement to 150 new sites, 34% above the 2026 sales pace.',142],['Ask branch managers to reconcile new contracts with technician availability before approving the forecast.',143]])
head('Annual Maintenance Agreements',342,209,792)
tab(342,253,[309,161,161,161],30,['Active sites|2025|2026E|2027E','Beginning balance|900|960|1,000','Nonrenewals|(72)|(72)|(75)','Renewed contracts|828|888|925','% Renewed|92.0%|92.5%|92.5%','New agreements|132|112|125','Ending balance|960|1,000|1,050','Net additions|60|40|50'],[3,6])
head('New Agreements Required to Reach 1,050 Sites in 2027',342,536,792)
plot(342,575,792,207,['87.5%','90.0%','92.5%','95.0%','97.5%'],[['New agreements',[175,150,125,100,75]]],210,'0')
label('Renewal rate',342,782,792,22,10,ink,false,'center')
page('Major Customer Renewals','The Two Largest Accounts Generate $1.5 Million of Contribution and Renew by June 2027','Contribution reflects sales less avoidable costs. The stress test assumes full-year losses with no replacement work and no offsetting reductions in overhead.','Ask for customer consent to speak with the hospital and university. Show the lender the combined loss case.')
head('Five Largest Accounts by 2026 Revenue',66,207,1068)
tab(66,246,[229,127,119,148,160,285],34,['Customer|Sales ($m)|% Sales|Renewal|Contribution ($m)|Commercial issue','Hospital network|$3.0|5.0%|Mar 2027|$0.9|Consent to transfer','University system|2.0|3.3%|Jun 2027|0.6|Competitive bid','Food distributor|1.8|3.0%|Oct 2027|0.6|Response times','Property manager|1.5|2.5%|Jan 2028|0.5|Price protection','Regional bank|1.3|2.2%|Apr 2028|0.4|Branch closures','Five largest|$9.6|16.0%| |$3.0| '],[6],11,[0,3,5],(i,j)=>i&&i<=2&&j===3?sand:null)
head('EBITDA After Lost Accounts  ($m)',66,525,486)
plot(66,565,480,231,['No losses','Hospital','University','Both'],[['EBITDA ($m)',[9,8.1,8.4,7.5]]],11,'$0.0')
head('Impact on Purchase Price and Leverage',596,525,538)
tab(596,570,[177,120,120,121],37,['Account lost|EV / EBITDA|Debt ratio|EV at 7.0x','None|7.0x|3.0x|$63.0','Hospital|7.8x|3.3x|56.7','University|7.5x|3.2x|58.8','Both|8.4x|3.6x|52.5'],[4],10.5)
small('Debt ratio uses the initial $27 million loan and EBITDA after lost accounts.',596,769,538)
page('Field Capacity at the Existing Branches','Alder Needs 78% Billable Utilization to Defer Six Hires in 2027','Assumes 1,800 available hours per technician, constant prices and job mix, and 5% annual growth in billable hours. Headcount rounds up to whole employees.','Check peak-month volumes, not just annual hours. A single branch can run short before the company does.')
const {operations}=await import('./kestrel_operations.mjs')
operations(env())
page('Reconciliation of Adjusted EBITDA','Westfield Accepts $0.4 Million of the Seller’s $1.4 Million in Adjustments','2026 estimates. All multiples use the indicated earnings basis. No buyer savings enter the normalized figure.','Confirm that the owner replacement allowance covers the full cost of a new general manager.','A')
rail([['The seller values Alder at 7.2x its own $10 million EBITDA figure. The same asking price represents 8.0x buyer earnings.',155],['Westfield needs a replacement manager. Only half of the owner’s compensation qualifies as an adjustment.',135],['Temporary staffing recurs each summer. Retain this cost until dispatch records show otherwise.',127],['Keep supplier rebates in the buyer savings analysis to avoid paying twice for the same discount.',125]])
head('Seller and Buyer Adjustments',342,210,792)
tab(342,252,[224,98,97,373],46,['2026E ($m)|Seller|Buyer|Buyer rationale','Reported EBITDA|$8.6|$8.6|Starting point','Owner compensation|0.6|0.3|Reserve $0.3m for replacement','Legal settlement|0.1|0.1|Confirm final release','Temporary labor|0.4|0.0|Recurring peak demand','Supplier rebates|0.3|0.0|Depends on buyer purchasing terms','Adjusted EBITDA|$10.0|$9.0|15% buyer margin'],[1,6],11,[0,3])
head('Implied Valuation by Earnings Basis',342,612,792)
tab(342,652,[264,176,176,176],34,['2026E ($m)|Reported|Buyer|Seller','EBITDA|$8.6|$9.0|$10.0','Multiple at $72m ask|8.4x|8.0x|7.2x','Enterprise value at 7.0x|$60.2|$63.0|$70.0'],[3])
page('Historical Financial Performance','Maintenance Revenue Grew 41% from 2023 to 2026, Compared with 25% for Total Sales','Illustrative historical figures through 2025 and estimates for 2026. EBITDA excludes nonrecurring costs on a consistent basis. Growth rates compound over three years.','Reconcile pricing and volume before assuming that maintenance can continue to outgrow installation.')
const hist=['2023','2024','2025','2026E']
for(const [i,[t,v,max,fmt,delta]] of [['Revenue ($m)',[48,52,56,60],72,'$0','7.7% CAGR'],['Maintenance Revenue ($m)',[17,19.8,22,24],30,'$0.0','12.2% CAGR'],['Normalized EBITDA ($m)',[6,6.9,8,9],11,'$0.0','14.5% CAGR'],['Normalized EBITDA Margin',[.125,6.9/52,8/56,.15],.175,'0.0%','250 bps increase']].entries()){
 let x=i%2?621:66,y=i<2?210:523
 head(t,x,y,340);label(delta,x+333,y,180,28,11,red,true,'right')
 rule(x,y+34,513,hair)
 plot(x,y+55,513,211,hist,[[t,v,i===1?'#288C79':i===3?violet:blue]],max,fmt,i===3?'line':'bar',i===3?.1:0)
}
page('Projected Operating Results and Free Cash Flow','The Standalone Business Generates $30.5 Million of Unlevered Free Cash Flow Through 2031','Year-end cash flows in $ millions. The model uses unrounded values. Tax applies to operating income at 25%.\nCapital spending equals 2.5% of sales and depreciation equals 2%. Working capital absorbs 10% of incremental revenue.','Higher fleet spending would reduce free cash flow even if EBITDA met the forecast.')
commentary([
 ['Revenue growth slows from 7.1% in 2026 to 5.0% in the forecast.',2,'5.0%'],
 ['That implies $3.0 million of new sales in 2027 and $3.6 million in 2031.',3,'',true],
 ['The forecast holds the EBITDA margin at 15.0% as Alder hires technicians from 2028.',3,'15.0%'],
 ['At 78% utilization, the 2027 schedule leaves just 480 hours of spare capacity (p. 7).',3,'',true],
 ['Capital spending exceeds depreciation by $1.7 million over five years.',3,'$1.7 million'],
 ['Check the age of the fleet against the replacement budget.',3,'',true],
 ['The DCF on page 13 uses cash flow before financing, integration and savings.',3,'',false]
])
head('Historical Results and Standalone Projections',342,209,792)
small(dollars,342,235,792)
for(const [name,x,w] of [['Historical',534,196],['Estimate',736,63],['Projections',805,329]]){
 label(name,x,263,w,21,9,cyan,true,'center');rule(x,285,w,cyan)
}
const series=(name,prior,fn)=>[name,...prior,...base.rows.map(fn)]
const blank=['','','','']
tab(342,289,[192,...Array(9).fill(600/9)],29,[
 ['December year-end',...hist,...yrs],
 series('Revenue',['48.00','52.00','56.00','60.00'],r=>f(r.rev,2)),
 series('% Growth',['','8.3%','7.7%','7.1%'],()=>'5.0%'),
 series('Normalized EBITDA',['6.00','6.90','8.00','9.00'],r=>f(r.core,2)),
 series('% Growth',['','15.0%','15.9%','12.5%'],()=>'5.0%'),
 series('% Margin',['12.5%','13.3%','14.3%','15.0%'],()=>'15.0%'),
 series('Depreciation',blank,r=>f(-r.da,2)),series('Operating income',blank,r=>f(r.core-r.da,2)),
 series('Cash taxes',blank,r=>f(-.25*(r.core-r.da),2)),series('Add depreciation',blank,r=>f(r.da,2)),
 series('Capital spending',blank,r=>f(-r.cap,2)),series('Working capital increase',blank,r=>f(-r.wc,2)),
 series('Unlevered free cash flow',blank,r=>f(r.fcf,2)),series('% FCF / EBITDA',blank,r=>pct(r.fcf/r.core)),
 series('Cumulative cash flow',blank,(_,i)=>f(base.rows.slice(0,i+1).reduce((a,r)=>a+r.fcf,0),2))
],[1,3,12,14],9)
rule(342+192+600*4/9,289,1,ink,435)
small('Historical figures and the 2026 estimate follow page 9. Cash flow projections begin after closing.',342,741,792)
small('Cumulative cash flow excludes the proceeds from a sale of Alder in 2031.',342,768,792)

page('Potential Operating Savings','Parts and Fleet Savings Alone Fall $90,000 Short of the Annual Benefit Required for an 18% Return','Returns include $2.4 million of integration spending and assume a 7.0x exit. Benefits reach 30% in 2027, 75% in 2028 and 100% in 2029.','Confirm which vacancies would have been filled without the acquisition.','1')
special(n,env())
page('Integration Spending and Payback','After-Tax Savings Cover the $2.4 Million Integration Budget in Early 2030','The model assumes a 25% tax rate, no tax relief for integration costs and even monthly savings in 2030. Payback excludes financing costs.','Cash savings barely cover the transition costs by year three. Discuss how the business will fund a delayed migration.')
head('Cumulative Net Benefit  ($m)',66,212,591)
let cum=0
plot(66,266,578,278,yrs,[['Cumulative benefit',base.rows.map(v=>cum+=v.syn*.75-v.cost)]],2.9,'0.00;(0.00)','line',-1.95)
head('Implementation Budget',681,212,453)
tab(681,263,[195,86,86,86],43,['$ in millions|2027|2028|Total','Employee retention|0.6|0.3|0.9','Systems migration|0.5|0.3|0.8','Lease exits|0.3|0.2|0.5','Training|0.2|0.0|0.2','Cash cost|1.6|0.8|2.4'],[5])
head('Annual Cash Impact',66,578,1068)
tab(66,622,[288,156,156,156,156,156],30,[['$ in millions',...yrs],'% Of savings target|30%|75%|100%|100%|100%',row('Pretax savings','syn'),['Savings after tax',...base.rows.map(r=>f(r.syn*.75,2))],row('Integration cost','cost',-1),['Annual net benefit',...base.rows.map(r=>f(r.syn*.75-r.cost,2))]],[2,5])
page('Standalone Discounted Cash Flow Analysis','A 12% Discount Rate and 2.5% Perpetual Growth Imply $62.9 Million of Enterprise Value','Valuation date of December 31, 2026. The discount rate and perpetual growth rate are assumptions for this case. Terminal value uses next year’s cash flow divided by the discount rate less growth.','A terminal value accounting for 65% of value makes capital spending and sustainable margins key diligence items.','B')
special(n,env())
page('Acquisition Financing','At $27 Million of Debt, Losing Both Key Accounts Would Breach the Buyer’s Leverage Limit','Opening debt excludes future savings. Capacity equals 3.5x EBITDA less the proposed $27 million loan. Parentheses indicate a shortfall.','Negotiate a seasonal facility separately. The commitment shown funds only the purchase and fees.')
for(const [i,rows] of [['Sources|Amount ($m)|Share','Term loan|$27.0|41.9%','Buyer equity|37.5|58.1%','Total sources|$64.5|100.0%'],['Uses|Amount ($m)|Share','Purchase price|$63.0|97.7%','Transaction fees|1.5|2.3%','Total uses|$64.5|100.0%']].entries()){
 let x=66+i*552
 head(i?'Uses of Funds':'Sources of Funds',x,209,510)
 tab(x,255,[243,144,129],40,rows,[3])
}
head('Initial Borrowing Capacity',66,467,603)
tab(66,511,[219,117,117,150],47,['Accounts retained|EBITDA|Debt ratio|Capacity ($m)','Both|$9.0m|3.0x|$4.50','Hospital only|8.4m|3.2x|2.40','University only|8.1m|3.3x|1.35','Neither|7.5m|3.6x|(0.75)'],[4])
head('Implications for Funding',713,467,420)
label('Westfield would need approximately $7.71 million of annual EBITDA to borrow the full $27 million at 3.5x.',713,524,416,85,13)
label('If both customers leave and the price stays fixed, Westfield must replace $750,000 of borrowing with equity. It should first seek a lower price.',713,627,416,135,13)
page('Debt Repayment and Equity Proceeds','Operating Cash Flow Retires the Term Loan During 2031','Figures in $ millions. Interest accrues at 8% on opening debt. The borrower applies all available cash to the loan and holds any surplus without interest.\nThe cash tax calculation deducts depreciation and interest. Displayed amounts may differ from totals due to rounding.','The cash sweep leaves little room for unplanned capital expenditure. Review maintenance needs before finalizing leverage.')
head('Debt Repayment Schedule',66,205,672)
tab(66,252,[182,98,98,98,98,98],32,[['$ in millions',...yrs],row('Core EBITDA','core'),row('Savings','syn'),row('EBITDA','eb'),row('Cash interest','int',-1),row('Taxes','tax',-1),row('Capital spending','cap',-1),row('Working capital','wc',-1),row('Integration','cost',-1),row('Cash available','cash'),row('Opening debt','start'),row('Closing net debt','end'),['Net leverage',...base.rows.map(v=>v.end<0?'Cash':mult(v.end/v.eb))]],[3,9,11],10.5)
head('Equity Value at Exit',776,205,358)
tab(776,252,[243,115],32,['2031|Value','EBITDA ($m)|$12.99','Exit multiple|7.0x','Enterprise value ($m)|90.91','Add cash ($m)|0.15','Equity proceeds ($m)|$91.05','Buyer investment ($m)|37.50','Equity multiple|2.43x','Five-year return|19.4%'],[5,8],10.5)
head('Increase in Equity Value',776,570,358)
tab(776,604,[243,115],32,['Source|$m','Standalone growth|17.41','Savings at exit|10.50','Debt reduction and cash|27.15','Less initial fees|(1.50)','Increase in value|$53.55'],[5],10.5)
label('Debt repayment and retained cash contribute $27.15 million, just over half of the $53.55 million gain in equity value.',66,708,656,78,13,ink,true)

page('Summary of Valuation Analyses','The $63 Million Bid Is $2.3 Million Below the Base Case Limit','Enterprise value in $ millions. Five-year returns assume $27 million of opening debt and $1.5 million of fees. A and B show reference values.\nRows 1 through 3 show maximum prices for an 18% return. Markers indicate the base case under each method.','The high end of the combined cases requires several favorable assumptions at once.')
ranges(env())
page('Sensitivity to Purchase Price and Exit Multiple','Even an 8.0x Exit Leaves the $72 Million Asking Price Below the 18% Return Hurdle','Annualized equity returns over five years. The model holds financing and operating assumptions constant and varies enterprise value at entry and exit.','The same 7.0x at entry and exit assumes no multiple expansion. Discuss whether a 6.5x exit would be more prudent.','2')
commentary([
 ['At a 7.0x exit, the $63 million bid earns 19.4%, about 140 basis points above the hurdle.',3,'19.4%'],
 ['Westfield can pay another $2.30 million at closing and still earn 18%.',3,'',true],
 ['At 6.5x, the same bid earns 17.7%. Westfield would need to reduce the offer to $62.46 million.',3,'17.7%'],
 ['At the $72 million asking price, an 18% return requires an 8.18x exit.',3,'8.18x'],
 ['Even at 8.0x the sale proceeds fall short of the required amount.',3,'',true]
])
const prices=[57,60,63,65.3,66,69,72],exits=[6,6.5,7,7.5,8]
const exitCases=exits.map(e=>model(.05,.15,1.5,e))
head('Five-Year Equity Return and Purchase Price Headroom',342,209,792)
label('Equity IRR',342,242,115,21,10,navy,true)
label('Additional price / (required reduction) in $ millions at 18% IRR',463,242,660,21,10)
label('Entry valuation',342,277,213,32,10,ink,true,'center').fill=ice
label('2031 Enterprise Value / EBITDA',560,277,574,32,10,ink,true,'center').fill=ice
const grid=tab(342,310,[109,109,...exits.map(()=>114.8)],27,[
 ['EV ($m)','EV / EBITDA',...exits.map(mult)],
 ...prices.flatMap(p=>[['$'+f(p)+(p===63?' bid':p===72?' ask':''),mult(p/9),...exitCases.map(m=>pct(m.irr(p)))],['','',...exitCases.map(m=>f(m.limit-p,2))]]),
 ['EV at 18%','($m)',...exitCases.map(m=>'$'+f(m.limit,2))]
],[15],10,[0])
for(let i=0;i<16;i++)for(let j=0;j<7;j++){
 const c=grid.getCell(i,j),delta=i>0&&i%2===0
 const color=j<2?ink:delta?(exitCases[j-2].limit<prices[i/2-1]?red:gray):navy
 c.text.style=style(!i||i===15?10:delta?10.5:11.5,i?color:cyan,!i||i===15||i===5||(!delta&&j===4),'center')
 c.borders={top:i===15?line(ink):none,bottom:i%2&&i<15?none:line(hair,.65),left:j===4?line(navy,1.3):none,right:j===4?line(navy,1.3):none}
 if(i===5||i===6)c.fill='#EDF6FA'
}
ring(812,446,71,25)

label('Base exit',790,755,115,23,10,navy,true,'center')

page('Downside and Upside Cases','At the Opening Bid, Equity Returns Range from 5.9% to 26.8% Across Operating Cases','The downside combines slower growth, weaker margins, lower savings and a lower exit multiple. The savings sensitivity varies only the annual benefit.\nAll cases retain $2.4 million of integration costs. A negative net debt figure represents cash.','Do not treat the downside as a floor. Losing both large customers could impair the ability to borrow.','3')
const cases=[down,base,up]
head('Operating Assumptions and Proceeds',66,209,582)
tab(66,251,[222,120,120,120],39,['At $63m purchase EV|Downside|Base|Upside','Annual revenue growth|2.0%|5.0%|7.0%','Core EBITDA margin|13.5%|15.0%|15.5%','Annual savings ($m)|$0.75|$1.50|$1.80','Exit multiple|6.0x|7.0x|8.0x',['2031 revenue ($m)',...cases.map(c=>f(c.rows[4].rev,2))],['2031 EBITDA ($m)',...cases.map(c=>f(c.e,2))],['Exit EV ($m)',...cases.map(c=>f(c.eq+c.debt,2))],['Net debt / (cash) ($m)',...cases.map(c=>f(c.debt,2))],['Equity proceeds ($m)',...cases.map(c=>f(c.eq,2))],['Equity multiple',...cases.map(c=>mult(c.eq/37.5))],['Annual return',...cases.map(c=>pct(c.irr(63)))],['EV at 18% IRR ($m)',...cases.map(c=>'$'+f(c.limit))]],[6,9,11,12],11)
head('Equity Return by Annual Savings Level',687,209,447)
plot(687,254,447,243,['$0m','$0.5m','$1m','$1.5m'],[['IRR',[0,.5,1,1.5].map(a=>model(.05,.15,a).irr(63)),navy]],.24,'0.0%','line',.12)
head('Return at the Seller’s Asking Price',687,540,447)
tab(687,591,[161,143,143],41,['Case|IRR at $63m|IRR at $72m',...cases.map((c,i)=>[['Downside','Base','Upside'][i],pct(c.irr(63)),pct(c.irr(72))])],[2],11)
page('Proposed Diligence Schedule','Resolve the Two Major Renewals and Validate Savings Before Exclusivity','Illustrative meeting schedule following access to seller records. No meetings have been booked. The deal team should combine all revisions in one updated model before submitting a binding offer.','Confirm who will contact customers and whether the seller has authorized those discussions.')
special(n,env())
page('Matters for Board Approval','Authorize a Nonbinding $63 Million Indication and Reserve Final Approval for the Board','The $65.3 million limit reflects the base case only. Any increase in price requires a new board vote. Include contingent consideration at its expected payment date.','Ask for explicit authority to submit the indication, request access to records and withdraw if the seller holds at $72 million.')
const actions=[
 ['Initial indication','Offer $63 million for Alder’s operations, subject to financing and diligence. Require the seller to repay existing debt at closing.'],
 ['Closing accounts','Use the average of twelve monthly balances to set normal working capital. Adjust the price dollar for dollar for any shortfall or surplus.'],
 ['Customer consents','Obtain consent from the hospital network and confirm the university’s rebid terms. If either remains unresolved, defer signing or link payment to retained profit.'],
 ['Financing approval','Confirm $27 million of new debt and $37.5 million of buyer equity. Limit opening debt to 3.5x verified earnings before savings.'],
 ['Price authority','Return to the board before any increase. At $65.3 million the base case earns exactly 18%, leaving no room for weaker performance.'],
 ['Withdrawal','End negotiations if the seller insists on $72 million. Reopen discussions only if new evidence improves the projected cash flows.']]
for(const [i,[t,v]] of actions.entries()){
 let y=205+i*101
 const b=label(t+'     '+v,104,y,1030,89,12)
 b.fill='#F0F0F0';b.text.style={...style(12),insets:{left:56,right:24,top:0,bottom:0},italic:true}
 b.text.get(t).bold=true
 disc(String(i+1),66,y+11,67)
}
assert.equal(n,20)
}
import {save} from './kestrel_export.mjs'
await save({pres,tools,finalizePresentation,font,sources,tables,charts,height:927})
