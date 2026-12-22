// Original, fictional case. Inputs in USD millions, annual year-end cash flows.
import fs from 'node:fs/promises'
import path from 'node:path'
import assert from 'node:assert/strict'
import {Presentation,PresentationFile} from '@oai/artifact-tool'
const yrs=['2027','2028','2029','2030','2031']
function model(g=.05,m=.15,savings=1.5,exit=7,rate=.08){
 let sales=60,debt=27,rows=[]
 for(let i=0;i<5;i++){
  let rev=sales*(1+g),core=rev*m,syn=savings*[.3,.75,1,1,1][i],eb=core+syn,da=rev*.02,cap=rev*.025,wc=(rev-sales)*.1,cost=[1.6,.8,0,0,0][i],int=Math.max(debt,0)*rate,tax=.25*(eb-da-int),cash=eb-int-tax-cap-wc-cost,fcf=core-(core-da)*.25-cap-wc
  rows.push({rev,core,syn,eb,da,cap,wc,cost,int,tax,cash,fcf,start:debt,end:debt-cash})
  sales=rev;debt-=cash
 }
 const e=rows[4].eb,eq=e*exit-debt,limit=eq/1.18**5+27-1.5
 return {rows,e,eq,debt,limit,irr:p=>(eq/(p+1.5-27))**.2-1}
}
const base=model(),down=model(.02,.135,.75,6),up=model(.07,.155,1.8,8)
const dcf=(r,g)=>base.rows.reduce((s,v,i)=>s+v.fcf/(1+r)**(i+1),0)+base.rows[4].fcf*(1+g)/(r-g)/(1+r)**5
if(process.env.CALC){for(const v of [base,down,up,model(.05,.15,0)])console.log(v.e,v.debt,v.eq,v.limit,v.irr(72),v.irr(81));console.log(base.rows,dcf(.12,.025));process.exit()}
const tools=path.resolve(process.env.SKILL_DIR,'container_tools')
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(path.join(tools,'native_layout_slots.mjs'))
const {makeSpeakerNotesParagraphs,finalizePresentation}=await import(path.join(tools,'artifact_tool_utils.mjs'))
const pres=Presentation.create({slideSize:{width:1200,height:840}})
const font='Arial',blue='#006CA8',sky='#69B9DD',navy='#003D61',ink='#151B20',gray='#4F5E67',ice='#E0F2FA',white='#FFFFFF',gold='#FFF1C8'
const pos=(left,top,width,height)=>({left,top,width,height}),line=(fill,width=1)=>({fill,width,style:'solid'}),none=line('none',0)
const style=(pt,color=ink,bold=false,alignment='left')=>({typeface:font,fontSize:pt+'pt',color,bold,alignment,verticalAlignment:'middle',insets:{left:0,right:0,top:0,bottom:0},autoFit:'none'})
let s,n=1,charts=[],tables=[],sources=[]
function label(t,x,y,w,h,size=14,c=ink,b=false,align='left',name='Text',scope=s){
 const a=scope.shapes.add({name,geometry:'textbox',position:pos(x,y,w,h),fill:'none',line:none})
 a.text=t;a.text.style=style(size,c,b,align);return a
}
function rule(x,y,w,c=blue,h=1,scope=s){scope.shapes.add({geometry:'rect',name:'Rule',position:pos(x,y,w,h),fill:c,line:none})}
const master=pres.masters.add('Linden and Rowe'),layout=pres.layouts.add('Committee materials')
layout.setParentLayoutId(master.id)
label('Linden & Rowe',54,18,300,32,17,ink,false,'left','Firm',master)
label('P R O J E C T   K E S T R E L',54,788,266,26,9,gray,false,'left','Project',master)
addSlideNumber(master,{position:pos(1095,787,50,28),style:style(10,gray,false,'right')})
const slot=(name,type,index,position,st)=>defineLayoutSlot(layout,{name,type,index,position,style:st})
const title=slot('Title','title',0,pos(53,56,1095,57),style(29)),sub=slot('Subtitle','subtitle',1,pos(55,117,1090,53),style(15,blue)),foot=slot('Footnote','body',2,pos(305,773,777,51),{...style(9,gray),italic:true})
function notes(cue,src){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[cue],sources:[src]})}
function page(t,u,f,cue){
 s=pres.slides.add({layoutId:layout.id});n++
 for(const [k,v] of [[title,t],[sub,u],[foot,f]])fillLayoutSlot(s,k,v)
 notes(cue,'Project Kestrel illustrative case assumptions and calculations. '+f)
}
function head(t,x,y,w){label(t,x,y,w,33,14,navy,true,'left','Panel heading');rule(x,y+35,w,blue,1.5)}
function comments(x,y,w,items,step=126){
 items.forEach(([t,v],i)=>{let top=y+i*step
 label(t,x,top,w,29,14,blue,true);label(v,x,top+33,w,step-40,13.5).text.verticalAlignment='top'})
}
function tab(x,y,widths,height,data,hi=[],size=13,left=[0],heat=null){
 tables.push(n)
 let vals=data.map(r=>typeof r==='string'?r.split('|'):r.map(String))
 for(const r of vals)assert.equal(r.length,widths.length,r.join(' '))
 const a=s.tables.add({rows:vals.length,columns:widths.length,...pos(x,y,widths.reduce((a,b)=>a+b),height*vals.length),columnWidths:widths,values:vals})
 a.styleOptions={headerRow:false,bandedRows:false,firstColumn:false}
 vals.forEach((row,i)=>{a.rows[i].height=height;row.forEach((v,j)=>{
  let c=a.getCell(i,j),mark=hi.includes(i),fill=heat?.(i,j) || (i===0?'#E9EFF3':mark?ice:white)
  c.fill=fill;c.margins={left:8,right:8,top:0,bottom:0}
  c.borders={left:none,right:none,top:mark?line('#86B4CC'):none,bottom:line(!i?blue:'#D0DADF',!i?1.5:.7)}
  c.text.style=style(i?size:size-1,!i||mark?navy:ink,!i||mark,left.includes(j)?'left':'right')
 })})
}
function plot(x,y,w,h,cats,sets,max,fmt='0.0',type='bar',min=0){
 charts.push(n);sources.push('Project Kestrel illustrative assumptions, slide '+n+'. '+sets.map(r=>r[0]).join(', '))
 let ts={typeface:font,fontSize:16,color:ink},multi=sets.length>1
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
s=pres.slides.add()
label('Linden & Rowe',58,48,560,60,30,ink)
label('Project Kestrel',55,291,1090,98,54,ink,false,'left','Title')
label('Proposed Acquisition of Alder Mechanical',59,394,1080,53,24,blue,false,'left','Subtitle')
label('Discussion Materials for the Board of Westfield Climate Services',60,478,1080,39,16)
label('November 12, 2026',60,532,600,34,15,gray).text.italic=true
label('Illustrative transaction. All companies and financial data are fictional.',60,770,1060,36,11,gray)
notes('The board must decide how much to offer for Alder and what evidence it needs before signing.','Original fictional case. All operating figures, financing terms and valuation assumptions are hypothetical.')
page('Proposed Offer for Alder Mechanical','A $63 million opening bid leaves $2.3 million of room before Westfield reaches its 18% return hurdle','All amounts in US dollars. Enterprise value assumes a cash-free, debt-free purchase with normal working capital.','Seek authority for a nonbinding indication only. Reserve a higher offer for a second board vote.')
head('Recommendation',54,183,515)
comments(54,247,508,[['Offer $63 million for the business','That price equals 7.0x normalized EBITDA. The seller’s $72 million request would cut the five-year equity return to 14.4%.'],['Protect the service contracts','Confirm that the two largest accounts will stay. Losing both would cost an estimated $1.5 million in annual contribution.'],['Set a limit on negotiations','At a 7.0x exit multiple, Westfield can pay up to $65.3 million if it captures all planned savings. Return to the board before raising the bid.']],163)
head('Price comparison',614,183,532)
tab(614,249,[254,139,139],54,['$ in millions|Opening bid|Seller ask','Enterprise value|$63.0|$72.0','EV / 2026E EBITDA|7.0x|8.0x','New debt|27.0|27.0','Fees|1.5|1.5','Buyer equity|37.5|46.5',['Equity multiple',mult(base.eq/37.5),mult(base.eq/46.5)],['Five-year equity IRR',pct(base.irr(63)),pct(base.irr(72))]],[1,5,7])
label('Both offers assume the same operations and exit proceeds. Westfield funds the entire price difference with equity.',615,699,526,55,12,gray)
page('Operating Footprint','Alder adds 120 technicians, including 42 in a market where Westfield has no branch','2026 estimates. Service revenue includes planned maintenance and repairs. Each technician belongs to one branch.','Ask which routes can share dispatchers without extending response times.')
head('Technicians by service area',54,184,603)
plot(54,250,603,366,['Raleigh','Durham','Greensboro','Winston-Salem'],[['Westfield',[88,46,36,0],navy],['Alder',[34,26,18,42],sky]],108,'0')
head('Combined operations',697,184,449)
tab(697,249,[165,95,86,103],57,['2026E|Buyer|Alder|Combined','Sales ($m)|$90|$60|$150','Service ($m)|54|42|96','Service mix|60%|70%|64%','Branches|3|4|7','Technicians|170|120|290'],[3,5],12)
label('Westfield can combine dispatch in three markets. The Winston-Salem team needs its own supervisor and on-call coverage.',54,657,1085,74,16)
page('Alder Revenue and Gross Profit','Service work accounts for 70% of sales and 81% of gross profit','2026 estimates. Gross profit deducts field labor, parts and subcontractor costs. Overhead includes dispatch and administration.','Check whether the parts invoices include rebates before relying on the maintenance margin.')
head('Revenue by line of business ($m)',54,184,520)
charts.push(n);sources.push('Project Kestrel, slide 4. Revenue in millions of dollars.')
const pie=s.charts.add('doughnut',{position:pos(62,242,495,310),categories:['Maintenance','Repairs','Installation'],series:[{name:'Revenue ($m)',values:[24,18,18],categories:['Maintenance','Repairs','Installation']}],hasLegend:true,chartLine:none,plotAreaLine:none,chartFill:'none',dataLabels:{showValue:true,position:'center',numberFormatCode:'$0',numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:18,color:white}}})
pie.series.items[0].apply({name:'Revenue ($m)',points:[navy,blue,'#51798B'].map((fill,idx)=>({idx,fill}))})
pie.legend.position='right'
Object.assign(pie.legend.textStyle,{typeface:font,fontSize:16,color:ink})
head('Gross profit by activity',610,184,536)
tab(610,244,[192,108,120,116],54,['2026E|Margin|Profit ($m)|Share','Maintenance|40%|$9.6|46%','Repairs|40%|7.2|35%','Installation|22%|4.0|19%','Total|34.7%|$20.8|100%'],[4])
tab(54,601,[321,194,193,191,193],46,['2026E operating costs ($m)|Gross profit|Field support|Corporate costs|EBITDA','Normalized earnings|$20.8|($5.3)|($6.5)|$9.0'],[1],13)
page('Maintenance Contract Renewals','Alder needs 125 new sites to grow its maintenance book by 5% at a 92.5% renewal rate','A site represents a single annual agreement. The model assumes $24,000 per site and constant pricing.','Separate replacements for churn from true additions when evaluating the sales team.')
head('Contract activity',54,185,490)
tab(54,240,[196,98,98,98],52,['Sites|2025|2026E|2027E','Opening sites|900|960|1,000','Nonrenewals|(72)|(72)|(75)','Renewals|828|888|925','New sites|132|112|125','Closing sites|960|1,000|1,050','Renewal rate|92.0%|92.5%|92.5%','Net additions|60|40|50'],[5,7],12.5)
head('New contracts required for 1,050 sites',592,185,554)
plot(592,250,554,328,['87.5%','90.0%','92.5%','95.0%'],[['New contracts required',[175,150,125,100]]],210,'0')
label('2027 renewal rate',592,580,554,31,12,gray,false,'center')
label('At 90% retention, sales staff would need 38 more wins than in 2026 to reach the same target.',592,633,550,79,14)
page('Customer Concentration','The two largest accounts represent $5 million of annual revenue and renew within six months','Exposure uses annual sales at risk and avoidable direct costs. Contribution excludes fixed overhead and replacement work.','Arrange consented customer calls before exclusivity. Ask about rebids and service complaints.')
head('Largest relationships by annual sales',54,184,1092)
tab(54,240,[256,150,134,167,178,207],49,['Account|Sales ($m)|Share|Renewal|Contribution|Principal issue','Hospital network|$3.0|5.0%|March 2027|$0.9m|Consent to transfer','University system|2.0|3.3%|June 2027|0.6m|Competitive bid','Food distributor|1.8|3.0%|October 2027|0.6m|Response times','Property manager|1.5|2.5%|January 2028|0.5m|Price protection','Regional bank|1.3|2.2%|April 2028|0.4m|Branch closures','Top five|$9.6|16.0%| |$3.0m| '],[6],13,[0,3,5])
head('Effect of losing both near-term renewals',54,625,1092)
label('Annual EBITDA would fall from $9.0 million to $7.5 million before savings. At the opening bid, the purchase multiple would rise from 7.0x to 8.4x.',54,682,1080,65,15)
page('Field Capacity and Hiring Needs','Alder can absorb one year of planned growth with its current workforce at 78% utilization','Each technician has 1,800 available hours per year. Demand grows 5% annually at constant prices and job mix.','Check actual billable hours against payroll. Reduced travel is useful only if branches can book another job in the time saved.')
head('Billable hours required (thousands)',54,183,568)
plot(54,245,568,318,['2026E','2027E','2028E','2029E'],[['Hours (thousands)',[160,168,176.4,185.22],navy]],222,'0.0')
head('Staffing at 78% utilization',664,183,482)
tab(664,245,[203,93,93,93],55,['Year ending|2027|2028|2029','Hours per technician|1,404|1,404|1,404','Staff required|120|126|132','Existing staff|120|120|120','Net hires required|0|6|12','Sales ($m)|63.0|66.2|69.5'],[4],12)
head('2027 constraint',54,617,1092)
label('At the current 74.1% utilization rate, Alder would need six additional technicians next year. Test the dispatch plan against peak summer demand before relying on the annual average.',54,666,1090,73,14.5)
page('Review of Seller Adjustments','Westfield accepts $0.4 million of the seller’s $1.4 million in proposed EBITDA adjustments','2026 estimates in millions. Normalized earnings exclude buyer savings. Parentheses indicate a deduction.','Require payroll records and replacement quotes. A lower run rate should reduce price dollar for dollar at the agreed multiple.')
head('Reconciliation of 2026 EBITDA',54,181,1092)
tab(54,238,[264,136,142,550],57,['$ in millions|Seller|Westfield|Basis for Westfield estimate','Reported EBITDA|$8.6|$8.6|Starting point before proposed adjustments','Owner compensation|0.6|0.3|Allow $0.3 million for a replacement manager','Legal settlement|0.1|0.1|Exclude the cost after confirming final settlement','Temporary labor|0.4|0.0|Summer staffing recurs each year','Expected supplier rebates|0.3|0.0|Consider buyer purchasing terms separately','Adjusted EBITDA|$10.0|$9.0|Buyer margin of 15.0% on $60 million of revenue','Seller ask / EBITDA|7.2x|8.0x|Both multiples use the $72 million asking price'],[6,7],13,[0,3])
label('At 7.0x EBITDA, accepting the full seller adjustment would add $7 million to the bid.',54,712,1092,37,15,blue)
page('Historical Operating Performance','Maintenance revenue grew 41% from 2023 to 2026, ahead of 25% growth in total sales','2023–25 illustrative history and 2026 estimates. EBITDA excludes nonrecurring costs on a consistent basis.','Ask for the average contract size by year. Larger contracts can increase exposure to a small number of customers.')
const hist=['2023','2024','2025','2026E']
for(const [i,[t,v,max,fmt]] of [['Revenue ($m)',[48,52,56,60],72,'$0'],['Maintenance revenue ($m)',[17,19.8,22,24],30,'$0.0'],['Normalized EBITDA ($m)',[6,6.9,8,9],11,'$0.0'],['Normalized EBITDA margin',[.125,6.9/52,8/56,.15],.175,'0.0%']].entries()){
 let x=i%2?625:54,y=i<2?174:470
 head(t,x,y,521);plot(x,y+52,521,224,hist,[[t,v,i%2?blue:navy]],max,fmt,i===3?'line':'bar',i===3?.1:0)
}
page('Standalone Cash Flow Forecast','Alder generates $30.5 million of unlevered cash flow over five years before buyer savings','US$ in millions. Enterprise cash flow excludes financing and integration. Totals use unrounded amounts.','Check the need for capital spending above depreciation by checking the fleet replacement schedule.')
head('Alder standalone projections',54,177,1092)
tab(54,229,[302,158,158,158,158,158],40,[['Year ending December',...yrs],row('Revenue','rev'),'Annual growth|5.0%|5.0%|5.0%|5.0%|5.0%',row('EBITDA','core'),'EBITDA margin|15.0%|15.0%|15.0%|15.0%|15.0%',row('Depreciation','da',-1),['Operating income',...base.rows.map(v=>f(v.core-v.da,2))],['Tax on operating income',...base.rows.map(v=>f(-.25*(v.core-v.da),2))],row('Depreciation added back','da'),row('Capital spending','cap',-1),row('Working capital investment','wc',-1),row('Unlevered free cash flow','fcf')],[3,6,11])
label('Capital spending equals 2.5% of sales. Working capital absorbs 10% of incremental sales. The model uses a 25% tax rate.',54,720,1092,38,12,gray)
page('Cost Savings by Initiative','Purchasing and insurance account for $0.9 million of the $1.5 million annual target','Annual savings at full implementation. Cost reductions exclude additional revenue and travel time savings.','Ask procurement for written supplier terms. Keep the owner replacement salary in the normalized cost base.')
head('Annual savings at full implementation',54,180,1092)
tab(54,235,[211,375,151,355],65,['Initiative|Calculation|Savings ($m)|Evidence required','Parts purchasing|5% discount on $12m of spend|$0.60|Supplier quotes by part number','Fleet insurance|15% reduction on $2m of premiums|0.30|Combined policy quote','Back office|Avoid four planned hires at $100k each|0.40|Hiring plan and open positions','Software|Retire two licenses at $100k each|0.20|Contract termination dates','Annual savings| |$1.50|Full benefit from 2029'],[5],13,[0,1,3])
head('Minimum savings to earn 18%',54,658,1092)
label('Purchasing and insurance alone fall about $90,000 short. Westfield also needs to avoid one hire or cancel one software contract to reach the threshold.',54,705,1092,56,14)
page('Integration Spending and Payback','Cumulative savings after tax cover the $2.4 million integration budget in the first quarter of 2030','Cash savings assume a 25% tax rate. Integration costs receive no tax benefit. Payback assumes even monthly benefits in 2030.','The buyer must fund the first two years of costs before the savings repay the investment.')
head('Cumulative net benefit ($m)',54,185,575)
let cum=0
plot(54,271,575,338,yrs,[['Cumulative after-tax benefit ($m)',base.rows.map(v=>cum+=v.syn*.75-v.cost)]],2.7,'0.00;(0.00)','line',-1.9)
head('Integration budget',672,185,474)
tab(672,248,[231,81,81,81],51,['$ in millions|2027|2028|Total','Employee retention|0.6|0.3|0.9','Systems migration|0.5|0.3|0.8','Lease exits|0.3|0.2|0.5','Training|0.2|0.0|0.2','Cash cost|1.6|0.8|2.4'],[5],12.5)
tab(54,638,[282,162,162,162,162,162],38,[['Annual benefits',...yrs],'Share of target|30%|75%|100%|100%|100%',row('Pretax savings ($m)','syn')],[2],12.5)
page('Discounted Cash Flow Analysis','A 12% discount rate and 2.5% perpetual growth imply a standalone enterprise value of $62.9 million','Discount rates and perpetual growth rates are illustrative assumptions. Cash flows arrive at year-end. Valuation date is December 31, 2026.','The terminal value accounts for 65% of enterprise value. Validate fleet spending and recurring margin before increasing the bid.')
head('Present value of standalone cash flows',54,183,480)
tab(54,244,[324,156],50,['$ in millions|Base case','2027–31 free cash flow, PV|$21.78','2031 free cash flow|6.72','2032 free cash flow|6.89',['Terminal value in 2031',f(base.rows[4].fcf*1.025/.095,2)],'Terminal value, PV|41.13','Enterprise value|$62.91','EV / 2026E EBITDA|7.0x'],[6],13)
head('Enterprise value sensitivity ($m)',580,183,566)
label('Perpetual growth rate',744,240,401,30,13,gray,false,'center')
tab(580,286,[164,134,134,134],55,[['Discount rate','2.0%','2.5%','3.0%'],...[.11,.115,.12,.125,.13].map(r=>[pct(r),...[.02,.025,.03].map(g=>'$'+f(dcf(r,g)))])],[],13,[0],(i,j)=>i===3&&j===2?gold:i&&j&&dcf(.105+i*.005,.015+j*.005)>=63?ice:null)
label('Blue cells support at least $63 million. The seller’s price requires the most favorable combination shown.',580,649,565,80,13.5)
page('Sources and Uses of Funds','Westfield would invest $37.5 million of equity and borrow $27 million to fund the initial offer','The case assumes a December 31, 2026 closing. The new term loan charges 8% annual interest on opening debt.','Confirm whether the lender will advance the full $27 million before fixing the equity commitment.')
head('Funding sources',54,182,522);head('Uses of funds',624,182,522)
tab(54,242,[251,136,135],61,['Source|Amount ($m)|% of total','Term loan|$27.0|41.9%','Buyer equity|37.5|58.1%','Total funds|$64.5|100.0%'],[3])
tab(624,242,[251,136,135],61,['Use|Amount ($m)|% of total','Purchase price|$63.0|97.7%','Transaction fees|1.5|2.3%','Total uses|$64.5|100.0%'],[3])
head('Financing limits at closing',54,535,1092)
tab(54,593,[320,190,190,196,196],50,['EBITDA basis|EBITDA ($m)|Debt / EBITDA|Buyer limit|Debt capacity left','Normalized earnings|$9.0|3.0x|3.5x|$4.5m','Loss of both key accounts|7.5|3.6x|3.5x|($0.75m)'],[2],12.5)
page('Debt Repayment Schedule','The base case repays the loan in 2031 with $0.15 million of cash left over','Amounts in millions. Positive year-end balances represent debt. A negative balance represents cash. No dividends or interest income.','The cash sweep leaves no reserve for an unexpected fleet purchase. Discuss a separate seasonal credit line with the lender.')
head('Annual cash available for debt repayment',54,177,1092)
tab(54,232,[302,158,158,158,158,158],39,[['Year ending December',...yrs],row('Standalone EBITDA','core'),row('Annual cost savings','syn'),row('EBITDA after savings','eb'),row('Interest expense','int',-1),row('Cash taxes','tax',-1),row('Capital spending','cap',-1),row('Working capital investment','wc',-1),row('Integration costs','cost',-1),row('Cash after interest and tax','cash'),row('Opening debt','start'),row('Closing net debt','end'),['Net debt / EBITDA',...base.rows.map(v=>v.end<0?'Net cash':mult(v.end/v.eb))]],[3,9,11],13)
page('Five-Year Equity Returns','Westfield earns a 19.4% annual return without an increase in the EBITDA multiple','Entry and exit multiples both equal 7.0x. The model assumes no interim dividends, exit fees or taxes on sale.','Repayment of acquisition debt contributes more equity value than standalone EBITDA growth. Watch cash conversion closely.')
head('Sources of equity appreciation ($m)',54,180,561)
plot(54,241,561,350,['Core growth','Savings at exit','Debt reduction'],[['Equity contribution ($m)',[(base.rows[4].core-9)*7,10.5,27-base.debt],blue]],33,'$0.0')
head('Equity value reconciliation',653,180,493)
tab(653,242,[332,161],48,['$ in millions|Value','Initial equity|$37.50','Transaction fees|(1.50)','Standalone EBITDA growth|17.41','Value of annual savings|10.50','Reduction in net debt|27.15','Equity proceeds|$91.05','Multiple on invested capital|2.43x','Annualized return|19.4%'],[6,8],13)
label('The exit buyer pays $90.91 million for operations. Westfield also retains $0.15 million in cash. Displayed components may differ by $0.01 million due to rounding.',54,628,542,100,13,gray)
page('Purchase Price and Exit Multiple Sensitivity','At the $72 million asking price, even an 8.0x exit falls short of the 18% hurdle','Five-year annual equity returns. Debt stays at $27 million as entry price varies. Shading marks returns of 18% or more.','Use the 7.0x exit column to set the negotiating limit. A buyer paying the asking price would need an exit above 8.0x.')
head('Annual equity return by entry price and 2031 exit multiple',54,176,1092)
const prices=[57,60,63,65.3,66,69,72],exits=[6,6.5,7,7.5,8]
tab(54,235,[216,146,146,146,146,146,146],50,[['Purchase EV ($m)','Entry multiple',...exits.map(mult)],...prices.map(p=>['$'+f(p),mult(p/9),...exits.map(e=>pct(model(.05,.15,1.5,e).irr(p)))])],[],13,[0],(i,j)=>i&&j>1?(i===3&&j===4?gold:model(.05,.15,1.5,exits[j-2]).irr(prices[i-1])>=.18?ice:null):null)
label('The yellow cell marks the opening bid. At 6.0x exit EBITDA the same purchase earns 15.8%, even with all planned cost savings.',54,678,1080,66,15)
page('Downside and Upside Cases','Slower growth, lower margins and a 6.0x exit reduce the opening bid return to 5.9%','Assumptions apply across the five-year forecast. Each case includes the full integration budget and the same $27 million loan.','Discuss how much downside the board can accept if the largest contracts renew at lower prices.')
const cases=[down,base,up]
head('Operating assumptions and proceeds',54,183,625)
tab(54,241,[259,122,122,122],43,['At $63m purchase EV|Downside|Base|Upside','Annual sales growth|2.0%|5.0%|7.0%','Core EBITDA margin|13.5%|15.0%|15.5%','Annual savings ($m)|$0.75|$1.50|$1.80','Exit multiple|6.0x|7.0x|8.0x',['2031 EBITDA ($m)',...cases.map(c=>f(c.e,2))],['Net debt / (cash) ($m)',...cases.map(c=>f(c.debt,2))],['Equity proceeds ($m)',...cases.map(c=>f(c.eq,2))],['Equity multiple',...cases.map(c=>mult(c.eq/37.5))],['Annual return',...cases.map(c=>pct(c.irr(63)))],['EV at 18% return ($m)',...cases.map(c=>'$'+f(c.limit))]],[7,9,10],12.5)
head('Return by annual savings target',718,183,428)
plot(718,247,428,289,['$0m','$0.5m','$1m','$1.5m'],[['IRR',[0,.5,1,1.5].map(a=>model(.05,.15,a).irr(63)),navy]],.24,'0.0%','line',.12)
label('Holding all other base assumptions constant, the investment needs $0.99 million in annual savings to earn 18%. With no savings, the return falls to 15.0%.',718,567,427,141,14)
page('Confirmatory Diligence','Resolve the two major renewals and verify savings before entering exclusive negotiations','Proposed four-week review following access to the seller’s records. Recalculate returns for all changes together.','Set a weekly checkpoint. Do not offset a decline in recurring earnings with unverified purchasing benefits.')
head('Work plan and decision criteria',54,182,1092)
tab(54,238,[137,195,369,391],72,['Timing|Lead|Evidence to obtain|Decision if evidence falls short','Week 1|Finance|Reconcile monthly job margins to the ledger and test owner compensation.|Reduce the bid by $0.7m per $0.1m of unsupported EBITDA at 7.0x.','Week 1|Commercial|Confirm renewal terms for the hospital and university accounts.|Defer signing or tie consideration to retained gross profit.','Week 2|Operations|Review time sheets and peak summer call volumes by branch.|Include six additional hires if utilization stays near 74%.','Week 2|Procurement|Obtain written pricing on parts, insurance and software.|Reprice if recurring savings fall below $1m at the current bid.','Week 3|Treasury|Confirm lender terms and seasonal liquidity needs.|Recalculate the equity check if debt capacity falls below $27m.','Week 4|Deal team|Reconcile the revised forecast with the final purchase terms.|Return to the board if equity IRR falls below 18% or leverage exceeds 3.5x.'],[],12.5,[0,1,2,3])
page('Requested Board Authorization','Authorize a nonbinding $63 million indication and reserve final approval for the board','The return threshold applies to the entire purchase price including any contingent consideration at its expected payment date.','Ask the board to authorize the initial indication only. No purchase commitment or price increase follows from this vote.')
head('Terms to communicate to the seller',54,182,545)
comments(54,249,524,[['Price and form','Offer $63 million in cash for the operations of Alder Mechanical. Require the seller to settle existing debt and deliver normal working capital.'],['Closing accounts','Base the working capital target on twelve monthly balances. Adjust the closing price dollar for dollar for any variance.'],['Conditions','Require financing commitments and customer consents. Retain the right to withdraw if the seller cannot support normalized earnings.']],169)
head('Internal negotiating authority',638,182,508)
tab(638,245,[300,208],60,['Decision|Board instruction','Initial indication|$63.0m','Initial buyer equity|$37.5m','Maximum opening leverage|3.5x','Minimum equity IRR|18.0%','Base case price ceiling|$65.3m'],[1,5],13)
label('If the seller insists on $72 million, end negotiations. Reopen discussions only if new evidence changes the expected cash flows.',638,645,508,99,14,navy)
assert.equal(n,20)
await (await PresentationFile.exportPptx(pres)).save('draft.pptx')
await fs.writeFile('sources.json',JSON.stringify(sources))
if(process.env.FINAL){
 const {execFileSync}=await import('node:child_process')
 const python=process.env.RUNTIME_PYTHON
 execFileSync(python,['-c',`
from zipfile import ZipFile, ZIP_DEFLATED
import openpyxl,json,io
from openpyxl.styles import Font
sources=iter(json.load(open('sources.json')))
with ZipFile('draft.pptx') as src,ZipFile('candidate.pptx','w',ZIP_DEFLATED) as dest:
 for part in src.namelist():
  data=src.read(part)
  if part.endswith('chart2.xml'):
   data=data.replace(b'<c:doughnutChart><c:ser>',b'<c:doughnutChart><c:varyColors val="1"/><c:ser>')
  if part.endswith('.xlsx'):
   wb=openpyxl.load_workbook(io.BytesIO(data))
   ws=wb.active
   ws['A1']='Category'
   ws.cell(ws.max_row+2,1,'Source: '+next(sources))
   for cells in ws.rows:
    for cell in cells:
     cell.font=Font(name='Arial',size=11)
     ws.column_dimensions[cell.column_letter].width=32
   out=io.BytesIO()
   wb.save(out)
   data=out.getvalue()
  dest.writestr(part,data)
assert next(sources,None) is None
`])
 await finalizePresentation({workspaceDir:path.resolve('..'),candidatePath:path.resolve('candidate.pptx'),finalPath:path.resolve('../final',process.env.FINAL+'.pptx'),pythonExecutable:python,integrityValidatorPath:path.join(tools,'inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(tools,'inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','11430000,8001000','--validate-bullet-geometry',...[...new Set(tables)].flatMap(i=>['--require-native-table-slide',String(i)])],explicitTotalSlideCount:20,requiredNativeChartOwnerSlides:[...new Set(charts)],requiredNativeTableOwnerSlides:[...new Set(tables)],fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,receiptPath:path.resolve('receipt.json')})
}
