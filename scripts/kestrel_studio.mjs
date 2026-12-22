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
function env(){return {s,label,rule,tab,head,rail,base,dcf,model,style,none,line,pos}}
function ring(x,y,w,h){s.shapes.add({name:'Selected case',geometry:'ellipse',position:pos(x,y,w,h),fill:'none',line:line(red,1.5)})}
const dollars='Amounts in $ millions, except multiples and percentages.'
if(process.env.STAFFING){
 n=0
 page('Purchase Price Sensitivity to Technician Hiring', 'At a $63 Million Purchase Price, a Fifth Permanent Hire Brings the Equity Return Below 18%', 'Illustrative case. Six extra technicians cost $100,000 each per year. Incremental payroll is tax deductible. Financing, growth and savings follow the base case.\nAt an 18% discount rate the contingent $1 million has a present value of $0.72 million. Maximum EV assumes the entire price is payable at closing.', 'The $63 million figure is our opening bid. Obtain payroll and dispatch logs before agreeing on the conditional payment.')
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
rail([['Westfield would acquire all of Alder Mechanical for cash and add a branch in Winston-Salem.',117],['Alder derives 70% of revenue from maintenance and repairs. Its two largest accounts renew in the first half of 2027.',151],['The seller quotes 7.2x EBITDA. Westfield calculates 8.0x after revising compensation, seasonal labor and rebate assumptions.',123],['Westfield can pay up to $65.3 million at its 18% hurdle if it realizes $1.5 million of annual savings.',135]])
head('Purchase Price and Implied Returns',342,206,792)
small(dollars,342,235,792)
tab(342,272,[349,144,154,145],32,['Transaction terms|Opening bid|Price ceiling|Seller ask','Enterprise value|$63.00|$65.30|$72.00','EV / reported EBITDA|7.3x|7.6x|8.4x','EV / normalized EBITDA|7.0x|7.3x|8.0x','EV / seller EBITDA|6.3x|6.5x|7.2x','Transaction fees|1.50|1.50|1.50','Less new debt|(27.00)|(27.00)|(27.00)','Buyer equity at closing|$37.50|$39.80|$46.50','2031 EBITDA after savings|12.99|12.99|12.99','Exit multiple|7.0x|7.0x|7.0x','Exit enterprise value|90.91|90.91|90.91','Cash at exit|0.15|0.15|0.15','Equity proceeds|$91.05|$91.05|$91.05',['Multiple on invested capital',...[63,65.3,72].map(p=>f(base.eq/(p-25.5),2)+'x')],['Five-year IRR',...[63,65.3,72].map(p=>pct(base.irr(p)))]],[1,7,12,14])
ring(767,722,76,27)
small('At the asking price, the buyer contributes $9 million more equity for the same exit proceeds.',342,765,790)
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
head('Technicians Required by Year',66,208,508)
head('Billable Hours per Technician',617,208,515)
plot(66,268,513,265,['2026E','2027E','2028E','2029E'],[['At current utilization',[120,126,133,139],blue],['At 78% from 2027',[120,120,126,132],violet]],165,'0')
plot(616,268,510,265,['2026E','2027E','2028E','2029E'],[['Hours at 120 staff',[1333,1400,1470,1544],blue],['78% capacity',[1404,1404,1404,1404],sky]],1850,'#,##0')
head('Annual Staffing Plan at 78% Utilization',66,575,1068)
tab(66,617,[310,189,189,190,190],31,['Operating assumptions|2026E|2027E|2028E|2029E','Revenue ($m)|60.0|63.0|66.2|69.5','Billable hours (thousands)|160.0|168.0|176.4|185.2','Existing staff|120|120|120|120','Cumulative hires from 2027|0|0|6|12','Total technicians|120|120|126|132'],[5])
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
rail([['Alder adds about $3 million of annual revenue in 2027. The forecast assumes 5% growth in each subsequent year.',148],['The forecast assumes enough new hires from 2028 to meet demand while maintaining a 15% EBITDA margin.',156],['Capital spending exceeds depreciation by $1.7 million over five years. Verify replacement costs against vehicle age.',149],['Standalone cash flow excludes acquisition debt, integration costs and purchasing benefits.',119]])
head('Financial Projections',342,209,792)
small(dollars,342,239,792)
tab(342,276,[222,114,114,114,114,114],33,[['December year-end',...yrs],row('Revenue','rev'),'% Growth|5.0%|5.0%|5.0%|5.0%|5.0%',row('EBITDA','core'),'% EBITDA margin|15.0%|15.0%|15.0%|15.0%|15.0%',row('Depreciation','da',-1),['Operating income',...base.rows.map(v=>f(v.core-v.da,2))],['Cash taxes',...base.rows.map(v=>f(-.25*(v.core-v.da),2))],row('Add depreciation','da'),row('Capital spending','cap',-1),row('Working capital','wc',-1),row('Free cash flow','fcf'),['% FCF / EBITDA',...base.rows.map(v=>pct(v.fcf/v.core))],['Cumulative cash flow',...base.rows.map((_,i)=>f(base.rows.slice(0,i+1).reduce((a,r)=>a+r.fcf,0),2))]],[1,3,11,13],10.5)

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

page('Summary of Valuation Analyses','The $63 Million Bid Falls Within All Five Ranges','Enterprise value in $ millions. Five-year returns assume $27 million of opening debt and $1.5 million of fees. A and B show reference values.\nRows 1 through 3 show maximum prices for an 18% return. Markers indicate the base case under each method.','The high end of the combined cases requires several favorable assumptions at once.')
ranges(env())
page('Sensitivity to Purchase Price and Exit Multiple','Even an 8.0x Exit Leaves the $72 Million Asking Price Below the 18% Return Hurdle','Annualized equity returns over five years. The model holds financing and operating assumptions constant and varies enterprise value at entry and exit.','The same 7.0x at entry and exit assumes no multiple expansion. Discuss whether a 6.5x exit would be more prudent.','2')
rail([['The opening bid earns 19.4% at a 7.0x exit, or 140 basis points above the required return.',124],['A half-turn reduction in the exit multiple leaves Westfield with a 17.7% return at that bid.',132],['At the seller’s price, the buyer needs an 8.18x exit to earn 18%, above every multiple shown.',157],['The green area marks returns at or above 18%. The red oval identifies the opening bid at the base exit multiple.',144]])
const prices=[57,60,63,65.3,66,69,72],exits=[6,6.5,7,7.5,8]
head('Five-Year Equity IRR by Purchase Price',342,211,792)
label('2031 EV / EBITDA',582,260,552,36,11,ink,true,'center').fill=ice
tab(342,303,[130,110,...exits.map(()=>110.4)],44,[['Entry EV ($m)','Entry EV / EBITDA',...exits.map(mult)],...prices.map(p=>['$'+f(p),mult(p/9),...exits.map(e=>pct(model(.05,.15,1.5,e).irr(p)))])],[],11,[0],(i,j)=>i&&j>1?(model(.05,.15,1.5,exits[j-2]).irr(prices[i-1])>=.18?mint:null):null)
ring(842,444,71,26)
head('Maximum Purchase Price at an 18% Return',342,681,792)
tab(342,720,[240,...exits.map(()=>110.4)],36,[['Exit multiple',...exits.map(mult)],['Maximum EV ($m)',...exits.map(e=>'$'+f(model(.05,.15,1.5,e).limit))]],[1])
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
