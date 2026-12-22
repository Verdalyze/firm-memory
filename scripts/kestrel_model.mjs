const yrs=['2027','2028','2029','2030','2031']
function model(g=.05,m=.15,savings=1.5,exit=7,rate=.08,payroll=[]){
 let sales=60,debt=27,rows=[]
 for(let i=0;i<5;i++){
  let rev=sales*(1+g),core=rev*m-(payroll[i]??0),syn=savings*[.3,.75,1,1,1][i],eb=core+syn,da=rev*.02,cap=rev*.025,wc=(rev-sales)*.1,cost=[1.6,.8,0,0,0][i],int=Math.max(debt,0)*rate,tax=.25*(eb-da-int),cash=eb-int-tax-cap-wc-cost,fcf=core-(core-da)*.25-cap-wc
  rows.push({rev,core,syn,eb,da,cap,wc,cost,int,tax,cash,fcf,start:debt,end:debt-cash})
  sales=rev;debt-=cash
 }
 const e=rows[4].eb,eq=e*exit-debt,limit=eq/1.18**5+27-1.5
 return {rows,e,eq,debt,limit,irr:p=>(eq/(p+1.5-27))**.2-1}
}
const base=model(),down=model(.02,.135,.75,6),up=model(.07,.155,1.8,8)
const dcf=(r,g)=>base.rows.reduce((s,v,i)=>s+v.fcf/(1+r)**(i+1),0)+base.rows[4].fcf*(1+g)/(r-g)/(1+r)**5
export {yrs,model,base,down,up,dcf}
